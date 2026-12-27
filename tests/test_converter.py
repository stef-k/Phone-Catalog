"""Controlled Jet failures that must never publish a partial conversion."""
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

import pytest

from migration import convert


class Jet:
    def __init__(self):
        self.kinds = ["TABLE"]
        self.rows = [(-1, "Ιδιωτικό", "007", None, "", " ")]
        self.converted = self.rows
        self.reads = 0

    def tables(self):
        return [SimpleNamespace(table_name="Katalogos", table_type=kind) for kind in self.kinds]

    def execute(self, sql):
        self.reads += 1
        return iter(self.rows)

    def fetchall(self):
        return self.converted


@pytest.fixture
def jet(tmp_path, monkeypatch):
    (tmp_path / "katalogos.mdb").write_bytes(b"untouched")
    cursor = Jet()
    connection = SimpleNamespace(cursor=lambda: cursor, close=lambda: None)
    driver = SimpleNamespace(drivers=lambda: [convert.DRIVER], connect=lambda _: connection, Error=RuntimeError)
    monkeypatch.setitem(sys.modules, "pyodbc", driver)
    # Exercise the script and pre-publication path without allowing a POSIX replace.
    monkeypatch.setattr(convert, "sys", SimpleNamespace(platform="win32"))
    return cursor


@pytest.mark.parametrize("case", ["missing", "ambiguous", "SYNONYM", "VIEW", "driver", "nontext", "noninteger"])
def test_refuse_before_script(jet, tmp_path, case, capsys):
    if case == "driver":
        sys.modules["pyodbc"].drivers = lambda: []
    elif case in {"nontext", "noninteger"}:
        jet.rows = [(1 if case == "nontext" else 1.0, "Ιδιωτικό", 7 if case == "nontext" else None, "", "", "")]
    else:
        jet.kinds = {"missing": [], "ambiguous": ["TABLE", "TABLE"]}.get(case, [case])
    assert convert.main(tmp_path) == 2
    assert jet.reads == int(case in {"nontext", "noninteger"})
    assert [p.name for p in tmp_path.iterdir()] == ["katalogos.mdb"]
    message = capsys.readouterr().out
    assert "Ιδιωτικό" not in message
    if case == "driver":
        assert convert.DRIVER in message


def test_comparison_and_cleanup_failure(jet, tmp_path, monkeypatch, capsys):
    jet.converted = [(-1, "Ιδιωτικό", "007", None, None, " ")]  # empty text became NULL
    def busy(path):
        raise PermissionError
    monkeypatch.setattr(shutil, "rmtree", busy)
    assert convert.main(tmp_path) == 2
    message = capsys.readouterr().out
    assert "Διαφορά" in message and "υπολείμματα" in message
    assert "Ιδιωτικό" not in message and "completed" not in message
    assert jet.reads == 2
    assert not (tmp_path / convert.OUTPUT).exists()
    assert (tmp_path / convert.INPUT).read_bytes() == b"untouched"


def test_interrupted_conversion(jet, tmp_path, monkeypatch, capsys):
    def interrupted():
        raise KeyboardInterrupt
    monkeypatch.setattr(jet, "fetchall", interrupted)
    assert convert.main(tmp_path) == 2
    assert [p.name for p in tmp_path.iterdir()] == [convert.INPUT]
    assert "διακόπηκε" in capsys.readouterr().out


@pytest.mark.parametrize("suffix", ["", "-journal", "-wal", "-shm"])
def test_preexisting_files(jet, tmp_path, suffix):
    path = tmp_path / (convert.OUTPUT + suffix)
    path.write_bytes(b"keep")
    assert convert.main(tmp_path) == 2
    assert path.read_bytes() == b"keep" and jet.reads == 0


def test_sidecar_appearing_after_conversion(jet, tmp_path, monkeypatch):
    original = convert.run_original
    def sidecar():
        original()
        (tmp_path / "katalogos.sqlite-wal").write_bytes(b"keep")
    monkeypatch.setattr(convert, "run_original", sidecar)
    assert convert.main(tmp_path) == 2
    assert not (tmp_path / convert.OUTPUT).exists()
    assert (tmp_path / "katalogos.sqlite-wal").read_bytes() == b"keep"


def test_competing_publication(jet, tmp_path, monkeypatch):
    rename = Path.rename
    def race(source, destination):
        destination.write_bytes(b"winner")
        if sys.platform == "win32":
            return rename(source, destination)
        raise FileExistsError
    monkeypatch.setattr(Path, "rename", race)
    assert convert.main(tmp_path) == 2
    assert (tmp_path / convert.OUTPUT).read_bytes() == b"winner"
    assert (tmp_path / convert.INPUT).read_bytes() == b"untouched"
