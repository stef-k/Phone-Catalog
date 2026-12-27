"""Freeze the x64 catalog and combine it with the separately built x86 converter."""
from importlib.metadata import distribution
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from core.config import example_text, load_settings
from core.locales import read_overrides
from .help import write_help
from .package import ROOT, GUIDES, MIGRATION, RESOURCES, validate_package


def notices():
    """Collect license texts from the Windows interpreter and installed wheels."""
    python = Path(sys.base_prefix) / "LICENSE.txt"
    parts = [f"Python {sys.version}", python.read_text(encoding="utf-8")]
    for package in ("pyinstaller", "setuptools", "packaging", "flask", "werkzeug", "blinker", "itsdangerous", "click", "colorama",
                    "jinja2", "markupsafe", "waitress", "tomli-w", "openpyxl", "et-xmlfile", "lxml",
                    "nh3", "pillow", "typing-extensions"):
        dist = distribution(package)
        licenses = [file for file in dist.files if file.name.upper().startswith(("LICEN", "COPYING", "NOTICE"))]
        if not licenses:
            raise ValueError(f"Missing license for {package}")
        parts.append(f"{package} {dist.version}")
        parts.extend(file.read_text(encoding="utf-8") for file in licenses)
    return "\n\n".join(parts)


def freeze(stage):
    command = [
        sys.executable, "-m", "PyInstaller", "--clean", "--onedir", "--name", "Katalogos",
        "--paths", str(ROOT), "--exclude-module", "PIL.AvifImagePlugin",
        "--distpath", str(stage), "--workpath", str(stage / "work"), "--specpath", str(stage),
    ]
    for name in RESOURCES:
        command += ["--add-data", f"{ROOT / name}:{Path(name).parent.as_posix()}"]
    subprocess.run([*command, str(ROOT / "main.py")], cwd=ROOT, check=True)
    package = stage / "Katalogos"
    (package / "docs").mkdir()
    for name in GUIDES:
        shutil.copyfile(ROOT / name, package / name)
    (package / "migration").mkdir()
    for name in MIGRATION:
        shutil.copyfile(ROOT / "dist/migration" / name, package / "migration" / name)
    write_help(package)
    internal = package / "_internal"
    shutil.copyfile(ROOT / "docs/WebApp-Starter-LICENSE.txt", internal / "WebApp-Starter-LICENSE.txt")
    (internal / "NOTICES.txt").write_text(notices(), encoding="utf-8")
    return package


def main():
    if sys.platform != "win32" or struct.calcsize("P") != 8 or sys.version_info[:2] != (3, 12):
        raise SystemExit("Use 64-bit Python 3.12 on Windows.")
    release = ROOT / "release"
    if release.exists():
        raise SystemExit("Preserve the previous release directory elsewhere before building.")
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        stage = Path(work)
        settings = load_settings(root=ROOT, data_dir=stage)
        read_overrides(ROOT / "app/locales/el.toml")
        if example_text(settings.defaults, root=ROOT) != (ROOT / "settings.example.toml").read_text(encoding="utf-8"):
            raise ValueError("Refresh the settings reference before building")
        package = freeze(stage)
        output = stage / "release"
        output.mkdir()
        archive = output / "Katalogos.zip"
        with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
            for file in sorted(package.rglob("*")):
                if file.is_file():
                    bundle.write(file, file.relative_to(stage).as_posix())
        digest = validate_package(archive)
        (output / "SHA256SUMS").write_bytes(f"{digest}  Katalogos.zip\n".encode("ascii"))
        size = archive.stat().st_size / 2**20
        print(f"Built Katalogos.zip ({size:.2f} MiB) SHA-256 {digest}")
        if size > 40:
            print("::warning::Review package size above 40 MiB")
        output.rename(release)


if __name__ == "__main__":
    main()
