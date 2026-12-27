"""Build and verify the standalone converter in a dedicated Windows x86 environment."""
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist/migration"
SCRIPT = "access_to_sqlite.py"
SCHEMA = "app/migrations/0001_catalog.sql"
PIN = "1199f577eb36c0272556d770a27d116c75d9be75311ef310963e624c9b48ab79"


def notices():
    """Distribute the notices from this exact interpreter and bundled packages."""
    python = Path(sys.base_prefix) / "LICENSE.txt"
    parts = [f"Python {sys.version}", python.read_text(encoding="utf-8")]
    for package in ("pyodbc", "pyinstaller"):
        dist = distribution(package)
        license_file = next(file for file in dist.files if file.name.upper().startswith(("LICENSE", "COPYING")))
        parts.extend([f"{package} {dist.version}", license_file.read_text(encoding="utf-8")])
    return "\n\n".join(parts)


def verify(folder):
    """Check the built PE and its actual embedded migration inputs."""
    exe = folder / "AccessMigration.exe"
    with exe.open("rb") as stream:
        stream.seek(60)
        stream.seek(int.from_bytes(stream.read(4), "little"))
        if stream.read(6) != b"PE\0\0\x4c\x01":
            raise ValueError("AccessMigration.exe must be an x86 PE")
    archive = CArchiveReader(str(exe))
    embedded = archive.extract(SCRIPT).replace(b"\r\n", b"\n")
    if sha256(embedded).hexdigest() != PIN:
        raise ValueError("Embedded conversion script differs from 1.0.1")
    if archive.extract(str(Path(SCHEMA))) != (ROOT / SCHEMA).read_bytes():
        raise ValueError("Unexpected embedded migration")
    if (folder / "NOTICES.txt").read_text(encoding="utf-8") != notices():
        raise ValueError("Mismatched converter notices")


if __name__ == "__main__":
    if sys.platform != "win32" or struct.calcsize("P") != 4 or sys.version_info[:2] != (3, 12):
        raise SystemExit("Use 32-bit Python 3.12 on Windows.")
    DIST.mkdir(parents=True, exist_ok=False)
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--clean", "--onefile", "--name", "AccessMigration",
        "--specpath", "build", "--distpath", str(DIST), "--add-data", f"{ROOT / SCRIPT}:.",
        "--add-data", f"{ROOT / SCHEMA}:app/migrations", "migration/convert.py",
    ], cwd=ROOT, check=True)
    shutil.copyfile(ROOT / "migration/README.md", DIST / "README.md")
    (DIST / "NOTICES.txt").write_text(notices(), encoding="utf-8")
    verify(DIST)
