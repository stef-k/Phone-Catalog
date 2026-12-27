"""Generate disposable Jet inputs with a 32-bit Windows Python. No Office required."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROWS = [
    (-1, "Νύχτα", "001-2", None, "", "A\r\nB"),
    (0, "Άγγελος", "+30 210", "", " ", None),
    (23, None, None, None, None, None),
]


def create(folder):
    import pyodbc

    driver = "Microsoft Access Driver (*.mdb)"
    pyodbc.pooling = False
    if driver not in pyodbc.drivers():
        raise SystemExit(f"Required 32-bit Jet driver missing: {driver}")
    powershell = Path(os.environ["SystemRoot"]) / "SysWOW64/WindowsPowerShell/v1.0/powershell.exe"
    empty = folder / "empty.mdb"
    subprocess.run([powershell, "-NoProfile", "-File", Path(__file__).with_name("create_jet.ps1"),
                    "-Path", empty], check=True, timeout=30)
    for name, rows in (("ready", ROWS), ("duplicate", [ROWS[0], ROWS[0]]), ("missing", [(None,) * 6])):
        target = shutil.copyfile(empty, folder / f"{name}.mdb")
        with closing(pyodbc.connect(f"DRIVER={{{driver}}};DBQ={target};")) as db:
            cursor = db.cursor()
            for row in rows:
                cursor.execute("INSERT INTO katalogos VALUES (?, ?, ?, ?, ?, ?)", row)
            db.commit()
            actual = cursor.execute("SELECT * FROM katalogos ORDER BY ID").fetchall()
            assert [tuple(row) for row in actual] == rows, f"Unexpected Jet fixture values: {name}"


if __name__ == "__main__":
    create(Path(sys.argv[1]).resolve())
