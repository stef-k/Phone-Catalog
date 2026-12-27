"""Offline handoff from a stopped legacy copy to a newly initialized catalog."""
import sqlite3
from contextlib import closing, contextmanager

import pytest

import main
from app import legacy_import
from core.config import SETUP_LOCK, load_settings
from core.database import Database
from core.security import set_password

RECORDS = [
    (-(2**63), "", None, "@", "A", "B"),
    (-1, "Νύχτα", "001-2", None, "", "A\r\nB"),
    (0, "Άγγελος", "+30 210", "", " ", None),
    (23, None, None, None, None, None),
    (2**63 - 1, "Τέλος", "", None, None, None),
]
INSERT = "INSERT INTO katalogos VALUES (?, ?, ?, ?, ?, ?)"


@pytest.fixture
def handoff(tmp_path, monkeypatch):
    folder = tmp_path / "νέα εγκατάσταση"
    settings = load_settings(data_dir=folder)
    set_password(settings, "Disposable password")
    db = Database(settings)
    db.prepare(create=True)
    source = tmp_path / "παλιά βάση.sqlite"
    with closing(sqlite3.connect(source)) as conn:
        conn.execute(db.migrations[0][1].read_text())
    monkeypatch.setattr(main, "run", lambda *a, **k: pytest.fail("unexpected server"))
    return source, db, ["--import-sqlite", str(source), "--data-dir", str(folder)]


def read_records(db):
    with db.read() as conn:
        return list(map(tuple, conn.execute("SELECT * FROM katalogos ORDER BY ID")))


def test_empty_then_wal_copy_and_repeat(handoff, capsys):
    source, db, args = handoff
    folder = db.settings.data_dir
    before = {p: p.read_bytes() for p in folder.iterdir() if p != db.path}
    assert main.main(args[2:] + args[:2]) == 0
    assert "0" in capsys.readouterr().out
    assert read_records(db) == []
    with closing(sqlite3.connect(source)) as conn:
        # Keep committed data exclusively in WAL while reading. Match converter indentation.
        conn.execute("DROP TABLE katalogos")
        sql = db.migrations[0][1].read_text().strip().rstrip(";")
        conn.execute(sql.replace("\n", "\n    "))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executemany(INSERT, reversed(RECORDS))
        conn.commit()
        assert main.main(args) == 0
    message = capsys.readouterr().out
    assert str(len(RECORDS)) in message and str(db.path) in message
    assert read_records(db) == RECORDS
    assert main.main(args) == 2
    assert read_records(db) == RECORDS
    assert {p: p.read_bytes() for p in folder.iterdir() if p != db.path} == before


def test_strict_cli_and_missing_destination(handoff):
    source, db, args = handoff
    for invalid in [args[:2], args + args[:2], args + args[2:], args + ["--no-browser"],
                    args + ["--help"], args + ["--non-interactive"], args + ["--set-password"],
                    ["--import", *args[1:]], ["--import-sqlite", source.name, *args[2:]],
                    args[:-1] + ["relative"]]:
        with pytest.raises(SystemExit) as failure:
            main.main(invalid)
        assert failure.value.code == 2
    absent = source.parent / "missing"
    assert main.main(args[:-1] + [str(absent)]) == 2
    assert not absent.exists()
    assert read_records(db) == []


@pytest.mark.parametrize("sql", [
    "PRAGMA application_id=42",
    "PRAGMA user_version=1",
    "CREATE VIEW extra AS SELECT * FROM katalogos",
    "INSERT INTO katalogos (ID, arithmos) VALUES (10, x'20')",
    """DROP TABLE katalogos;
       CREATE TABLE katalogos (ID INTEGER, antapokritis TEXT, arithmos TEXT,
                              pliris_titlos TEXT, stratopedo TEXT, paratirisis TEXT);
       INSERT INTO katalogos (ID) VALUES (1),(1),(NULL);""",
])
def test_bad_staging_copy(handoff, sql):
    source, db, args = handoff
    with closing(sqlite3.connect(source)) as conn:
        conn.executescript(sql)
    assert main.main(args) == 2
    assert read_records(db) == []


def test_lock_and_alias_before_open(handoff, monkeypatch):
    source, db, args = handoff
    lock = db.path.parent / SETUP_LOCK
    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", lambda *a, **k: pytest.fail("unexpected database open"))
        lock.touch()
        assert main.main(args) == 2
        lock.unlink()
        source.unlink()
        assert main.main(args) == 2
        assert not source.exists()
        source.hardlink_to(db.path)
        assert main.main(args) == 2
    assert read_records(db) == []


def test_busy_target(handoff):
    source, db, args = handoff
    with db.write():
        assert main.main(args) == 2
    assert read_records(db) == []


def test_duplicate_after_insert_and_uncertain_commit(handoff, monkeypatch, capsys):
    source, db, args = handoff
    with closing(sqlite3.connect(source)) as conn:
        conn.executemany(INSERT, RECORDS)
        conn.commit()
    write = Database.write

    with monkeypatch.context() as patch:
        patch.setattr(legacy_import, "_records", lambda snapshot: [RECORDS[0], RECORDS[0]])
        assert main.main(args) == 2
    assert "SQLITE_CONSTRAINT" in capsys.readouterr().err
    assert read_records(db) == []

    @contextmanager
    def lost_confirmation(self):
        with write(self) as target:
            yield target
        raise sqlite3.OperationalError("Νύχτα")

    monkeypatch.setattr(Database, "write", lost_confirmation)
    assert main.main(args) == 2
    message = capsys.readouterr().err
    assert "Ελέγξτε τις εγγραφές" in message and "Νύχτα" not in message
    assert read_records(db) == RECORDS


def test_invalid_destination(handoff):
    source, db, args = handoff
    for sql in ("PRAGMA user_version=0", "CREATE INDEX extra ON katalogos(arithmos)", "PRAGMA application_id=0"):
        with closing(sqlite3.connect(db.path)) as conn:
            conn.execute(sql)
        before = db.path.read_bytes()
        assert main.main(args) == 2
        assert db.path.read_bytes() == before
        with closing(sqlite3.connect(db.path)) as conn:
            conn.executescript(f"PRAGMA user_version=1; DROP INDEX IF EXISTS extra; PRAGMA application_id={db.identity}")
    for path in (db.marker, db.path, db.path.parent / ".initialized", db.path.parent / "settings.toml"):
        original = path.read_bytes()
        path.unlink()
        assert main.main(args) == 2
        assert not path.exists()
        path.write_bytes(original)


def test_linked_source_or_lock(handoff):
    source, db, args = handoff
    linked = source.with_suffix(".db")
    try:
        linked.symlink_to(source)
    except OSError:
        pytest.skip("This account cannot create symlinks")
    assert main.main([args[0], str(linked), *args[2:]]) == 2
    (db.path.parent / SETUP_LOCK).symlink_to(db.path.parent / "missing")
    assert main.main(args) == 2
    assert read_records(db) == []
