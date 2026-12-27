"""Windows catalog archive contract shared by the build and offline promotion checks."""
from hashlib import sha256
from pathlib import Path
import re
import stat
import tomllib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
APP_ID = "app-e0b86649bc47"
SCRIPTS = {
    "access_to_sqlite.py": "1199f577eb36c0272556d770a27d116c75d9be75311ef310963e624c9b48ab79",
    "sqlite_to_access.py": "fb235d7e3eae410e55c426873343036c7c6096a3028c6cbebd74c2561966cb45",
}
GUIDES = ("LICENSE", "README.md", "README.el.md", "UPGRADE.md", "run.cmd", "run-scheduled.cmd",
          "docs/guide.el.md", "docs/guide.md", "settings.example.toml", *SCRIPTS)
MIGRATION = ("AccessMigration.exe", "README.md", "NOTICES.txt")

# A new asset has to be intentionally added here. Never copy a checkout or installation tree.
RESOURCES = (
    "app/defaults.toml", "app/locales/el.toml", "app/migrations/0001_catalog.sql", "app/static/search.js",
    "core/defaults.toml", "core/english.toml",
    *("app/templates/" + name + ".html" for name in (
        "directory", "contact", "contact_recovery", "error_summary", "export_error", "starter_login",
    )),
    *("core/templates/" + name + ".html" for name in (
        "base", "starter_account_menu", "starter_error", "starter_form", "starter_login",
        "starter_password_fields", "starter_user_delete", "starter_user_form", "starter_user_password",
        "starter_user_reset", "starter_users", "components/confirm", "components/feedback",
        "components/dialogs", "components/pagination",
    )),
    *("core/ui/" + name for name in (
        "bootstrap.bundle.min.js", "bootstrap.min.css", "LICENSE", "starter.css", "theme.js",
        "confirm.js", "dialogs.js", "feedback.js", "submit-once.js", "table-search.js",
        "editor-images.js", "editor-loader.js", "editor.js", "tiptap-LICENSES.txt", "tiptap.min.js",
    )),
)
REQUIRED = {
    *GUIDES, "Help.html", "Katalogos.exe", "_internal/python312.dll", "_internal/base_library.zip",
    "_internal/WebApp-Starter-LICENSE.txt", "_internal/NOTICES.txt",
    *("_internal/" + asset for asset in RESOURCES),
    *("migration/" + name for name in MIGRATION),
}


def _member(info):
    """Match the Windows extraction layout, including nested installation state."""
    root, _, name = info.filename.partition("/")
    parts = name.lower().split("/")
    if (root != "Katalogos" or info.is_dir() or stat.S_ISLNK(info.external_attr >> 16)
            or any(not part or part.endswith((".", " ")) or "\\" in part or ":" in part for part in parts)):
        raise ValueError(f"Unexpected archive path: {info.filename}")
    if name in REQUIRED:
        if not info.file_size:
            raise ValueError(f"Empty required file: {name}")
        return name

    # PyInstaller supplies the runtime. Only the listed app and starter assets may accompany it.
    if not name.startswith("_internal/") or parts[1] in ("core", "app"):
        raise ValueError(f"Unexpected package entry: {name}")
    if set(parts) & {"data", "tests", "fixtures", "logs", "backups", "uploads", "credentials", "migration"}:
        raise ValueError(f"Installation directory: {name}")
    if (parts[-1].startswith(".") or parts[-1] in {"password.txt", "server.txt", "diadromi_basis_dedomenon.txt",
                                                   "settings.toml", "auth.json", "schema.sql"}
            or re.search(r"\.(sqlite3?|db|mdb|accdb|ldb|log|bak|csv|xlsx|py|cmd|exe)(?:$|[-.])", parts[-1])):
        raise ValueError(f"Unexpected deployment file: {name}")
    return name


def _check_machine(archive, name, machine):
    with archive.open("Katalogos/" + name) as stream:
        header = stream.read(64)
        if len(header) != 64 or not header.startswith(b"MZ"):
            raise ValueError(f"Invalid PE header: {name}")
        stream.seek(int.from_bytes(header[60:], "little"))
        if stream.read(6) != b"PE\0\0" + machine:
            raise ValueError(f"Unexpected architecture: {name}")


def validate_package(path: Path) -> str:
    """Check the final ZIP without extracting it and return its lowercase SHA-256."""
    with ZipFile(path) as archive:
        files = [_member(item) for item in archive.infolist()]
        if len(set(name.casefold() for name in files)) != len(files):
            raise ValueError("Duplicate archive entry")
        if missing := REQUIRED.difference(files):
            raise ValueError(f"Missing package entries: {sorted(missing)}")
        if damaged := archive.testzip():
            raise ValueError(f"Corrupt entry: {damaged}")
        _check_machine(archive, "Katalogos.exe", b"\x64\x86")
        _check_machine(archive, "_internal/python312.dll", b"\x64\x86")
        _check_machine(archive, "migration/AccessMigration.exe", b"\x4c\x01")
        for script, expected in SCRIPTS.items():
            raw = archive.read("Katalogos/" + script)
            if sha256(raw.replace(b"\r\n", b"\n")).hexdigest() != expected:
                raise ValueError(f"Expected original 1.0.1 {script}")
        for config in ("settings.example.toml", "_internal/app/defaults.toml"):
            text = archive.read("Katalogos/" + config).decode()
            if not text.startswith("#") or tomllib.loads(text).get("app", {}).get("id") != APP_ID:
                raise ValueError(f"Expected commented {config} for {APP_ID}")
    return sha256(path.read_bytes()).hexdigest()
