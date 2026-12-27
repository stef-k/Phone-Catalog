"""Run with the CI-built x86 converter and x64 server Python on Windows."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import pytest

from core.config import load_settings
from core.database import Database
from core.security import set_password
from jet_fixture import ROWS

ROOT = Path(__file__).resolve().parents[1]


def convert(folder, source, code):
    folder.mkdir()
    exe = shutil.copyfile(ROOT / "dist/migration/AccessMigration.exe", folder / "AccessMigration.exe")
    (folder / "access_to_sqlite.py").write_text("raise RuntimeError('wrong script')")
    original = shutil.copyfile(source, folder / "katalogos.mdb")
    result = subprocess.run([exe], cwd=folder.parent, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=60, encoding="utf-8")
    assert result.returncode == code, (result.stdout, result.stderr)
    assert "Πατήστε Enter" not in result.stdout
    if source.stem in ("missing", "duplicate"):
        assert "μοναδικός ακέραιος χωρίς NULL" in result.stdout, result.stdout
    if source.stem == "invalid":
        assert "Αποτυχία Jet" in result.stdout, result.stdout
    assert original.read_bytes() == source.read_bytes()
    assert "Conversion from Access" not in result.stdout and not result.stderr
    output = folder / "katalogos.sqlite"
    assert output.exists() == (code == 0)
    assert not list(folder.glob("migration-*"))
    return output


@pytest.mark.skipif("JET_PYTHON" not in os.environ, reason="Set JET_PYTHON to the x86 build interpreter")
def test_native_conversion_and_import(tmp_path):
    subprocess.run([os.environ["JET_PYTHON"], Path(__file__).with_name("jet_fixture.py"), tmp_path],
                   check=True, timeout=60)
    (tmp_path / "invalid.mdb").write_bytes(b"Invalid Jet file")
    for case in ("invalid", "duplicate", "missing"):
        convert(tmp_path / f"Άκυρη βάση {case}", tmp_path / f"{case}.mdb", 2)
    for case, rows in (("empty", []), ("ready", ROWS)):
        source = convert(tmp_path / f"Παλιά βάση {case}", tmp_path / f"{case}.mdb", 0)
        with closing(sqlite3.connect(source)) as conn:
            assert conn.execute("SELECT * FROM katalogos ORDER BY ID").fetchall() == rows
        settings = load_settings(data_dir=tmp_path / f"Νέα βάση {case}")
        set_password(settings, "Disposable password")
        db = Database(settings)
        db.prepare(create=True)
        subprocess.run([sys.executable, ROOT / "main.py", "--import-sqlite", source,
                        "--data-dir", settings.data_dir], cwd=tmp_path, check=True, timeout=20)
        with db.read() as conn:
            assert list(map(tuple, conn.execute("SELECT * FROM katalogos ORDER BY ID"))) == rows
