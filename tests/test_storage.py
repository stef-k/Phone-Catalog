"""Start the real setup path with disposable folders, stopping at the serving boundary."""
import socket

import pytest
from waitress.server import BaseWSGIServer

import main
from core import database, security, server
from core.config import SETUP_LOCK, load_settings
from core.database import Database


@pytest.fixture
def launch(tmp_path, monkeypatch):
    directory = tmp_path / "data"
    directory.mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    (directory / "settings.toml").write_text(f"[server]\nport = {port}\n", encoding="utf-8")
    monkeypatch.setattr(main, "__file__", str(tmp_path / "main.py"))
    monkeypatch.chdir(tmp_path.parent)
    monkeypatch.setattr(security, "interactive_console", lambda: True)
    monkeypatch.setattr(security.getpass, "getpass", lambda prompt: "Disposable password")
    monkeypatch.setattr("builtins.input", lambda: " YES ")
    monkeypatch.setattr(server, "_launch_browser", lambda url: pytest.fail("Unexpected browser"))

    def serve(instance):
        assert not (directory / SETUP_LOCK).exists()
        assert (directory / ".database-initialized").read_text().strip() == "katalogos.sqlite"

    monkeypatch.setattr(BaseWSGIServer, "run", serve)
    return directory, Database(load_settings(data_dir=directory))


def test_create_and_restart(launch):
    directory, db = launch
    assert main.main([]) == 0
    records = [(-1, "Νύχτα", "001-2", None, "", "A\r\nB"),
               (0, "Άγγελος", "+30 210", "", " ", None),
               (23, None, None, None, None, None)]
    with db.write() as conn:
        assert conn.execute("SELECT COUNT(*) FROM katalogos").fetchone()[0] == 0
        conn.executemany("INSERT INTO katalogos VALUES (?, ?, ?, ?, ?, ?)", records)
        conn.execute("ANALYZE")
    assert main.main(["--non-interactive"]) == 0
    with db.read() as conn:
        assert list(map(tuple, conn.execute("SELECT * FROM katalogos ORDER BY ID"))) == records
    (directory / "auth.json").unlink()
    assert main.main([]) == 2
    assert main.main(["--set-password"]) == 0
    assert main.main(["--non-interactive"]) == 0


def test_prepared_password_and_declines(launch, monkeypatch, capsys):
    directory, db = launch
    assert main.main(["--set-password"]) == 0
    auth = (directory / "auth.json").read_bytes()
    assert main.main(["--non-interactive"]) == 2
    assert "setup may be incomplete" in capsys.readouterr().err
    for answer in ("", "ναι", "ν", EOFError, KeyboardInterrupt):
        def respond():
            if isinstance(answer, str):
                return answer
            raise answer
        monkeypatch.setattr("builtins.input", respond)
        assert main.main(["--open-browser"]) == 2
        assert not db.path.exists() and not (directory / SETUP_LOCK).exists()
    assert str(db.path) in capsys.readouterr().err
    monkeypatch.setattr("builtins.input", lambda: "y")
    assert main.main([]) == 0
    assert (directory / "auth.json").read_bytes() == auth


def test_port_and_concurrent_setup(launch, monkeypatch):
    directory, db = launch
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", db.settings.values["server"]["port"]))
        sock.listen()
        monkeypatch.setattr("builtins.input", lambda: pytest.fail("prompt before bind"))
        assert main.main(["--open-browser"]) == 2

    def prepare_elsewhere():
        assert main.main(["--set-password"]) == 0
        return "y"

    monkeypatch.setattr("builtins.input", prepare_elsewhere)
    assert main.main(["--open-browser"]) == 2
    assert not db.path.exists()
    assert (directory / "auth.json").exists()


def test_legacy_and_abandoned_lock(launch):
    directory, db = launch
    (directory.parent / "katalogos.sqlite-wal").touch()
    assert main.main([]) == 2
    assert main.main(["--set-password"]) == 2
    args = ["--data-dir", str(directory)]
    assert main.main(args) == 0
    lock = directory / SETUP_LOCK
    lock.mkdir()
    for mode in ([], ["--set-password"], ["--check-config"], ["--backup"]):
        assert main.main(args + mode) == 2
        assert lock.is_dir()


def test_interrupted_publication(launch, monkeypatch):
    directory, db = launch

    def interrupt(*args):
        raise OSError("publication interrupted")

    monkeypatch.setattr(database, "_write_once", interrupt)
    assert main.main(["--open-browser"]) == 2
    assert not db.marker.exists() and not (directory / SETUP_LOCK).exists()
    original = db.path.read_bytes()
    for mode in ([], ["--set-password"]):
        assert main.main(mode) == 2
        assert db.path.read_bytes() == original and not db.marker.exists()


@pytest.mark.parametrize("filename", [".initialized", ".auth-initialized", "katalogos.sqlite"])
def test_missing_installation_file(launch, filename):
    directory, db = launch
    assert main.main([]) == 0
    missing = directory / filename
    missing.unlink()
    for mode in ([], ["--set-password"]):
        assert main.main(mode) == 2
        assert not missing.exists()


@pytest.mark.parametrize("statement", ["PRAGMA application_id=0", "PRAGMA user_version=2",
                                       "CREATE INDEX extra ON katalogos(arithmos)",
                                       "ALTER TABLE katalogos ADD COLUMN extra TEXT"])
def test_wrong_storage_is_never_repaired(launch, statement):
    directory, db = launch
    assert main.main([]) == 0
    with db.write() as connection:
        connection.execute(statement)
    before = db.path.read_bytes()
    auth = (directory / "auth.json").read_bytes()
    assert main.main(["--check-config"]) == 0
    assert main.main(["--open-browser"]) == 2
    assert main.main(["--set-password"]) == 2
    assert db.path.read_bytes() == before and (directory / "auth.json").read_bytes() == auth


def test_sidecar_and_wrong_filename(launch):
    directory, db = launch
    orphan = directory / "katalogos.sqlite-journal"
    orphan.touch()
    assert main.main(["--set-password"]) == 2
    assert main.main([]) == 2
    assert orphan.exists() and not db.path.exists()
    orphan.unlink()
    assert main.main([]) == 0
    with (directory / "settings.toml").open("a", encoding="utf-8") as settings:
        settings.write('[database]\nfilename = "other.db"\n')
    assert main.main([]) == 2
    assert db.path.exists() and not (directory / "other.db").exists()


def test_cancelled_or_invalid_password_reset_preserves_credentials(launch, monkeypatch):
    directory, db = launch
    assert main.main(["--set-password"]) == 0
    original = (directory / "auth.json").read_bytes()
    password = "Another disposable password"
    for pair in [(None,), (password, None), (password, "mismatch"), ("short",) * 2, ("x" * 1025,) * 2]:
        inputs = iter(pair)

        def read(prompt):
            answer = next(inputs)
            if answer is None:
                raise KeyboardInterrupt
            return answer

        monkeypatch.setattr(security.getpass, "getpass", read)
        assert main.main(["--set-password"]) == 2
        assert (directory / "auth.json").read_bytes() == original
        assert not db.path.exists() and not (directory / SETUP_LOCK).exists()


def test_scheduled_startup_and_browser_policy(launch, monkeypatch, capsys):
    directory, db = launch
    active = directory / "settings.toml"
    original = active.read_bytes() + b'open_browser = true\n'
    active.write_bytes(original)
    for conflict in ("--set-password", "--backup", "--check-config", "--open-browser"):
        with pytest.raises(SystemExit) as failure:
            main.main(["--scheduled", conflict])
        assert failure.value.code == 2
    assert main.main(["--scheduled"]) == 2
    assert list(directory.iterdir()) == [active]
    assert main.main(["--no-browser"]) == 0
    assert main.main(["--scheduled"]) == main.main(["--non-interactive"]) == 0

    opened = []

    def unavailable(url):
        assert db.path.exists() and not (directory / SETUP_LOCK).exists()
        opened.append(url)
        raise OSError("No browser")

    monkeypatch.setattr(server.webbrowser, "open", unavailable)
    monkeypatch.setattr(server, "_launch_browser", server._open_browser)
    assert main.main([]) == 0
    assert opened == [f"http://127.0.0.1:{db.settings.values['server']['port']}/"]
    assert "Open the printed URL manually" in capsys.readouterr().out
    assert active.read_bytes() == original


def test_backup_failure_preserves_previous_snapshot(launch, monkeypatch):
    directory, db = launch
    assert main.main([]) == 0
    args = ["--backup", "--non-interactive"]
    assert main.main(args) == 0
    previous, = (directory / "backups").iterdir()
    original = previous.read_bytes()

    def fail_publication(*args):
        raise OSError("Disk full")

    monkeypatch.setattr(database.os, "link", fail_publication)
    assert main.main(args) == 2
    assert list(previous.parent.iterdir()) == [previous]
    assert previous.read_bytes() == original
