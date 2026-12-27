"""Reject broken archives before handing a package to operators or publication."""
from zipfile import BadZipFile, ZipFile

import pytest

from scripts.package import REQUIRED, ROOT, SCRIPTS, validate_package


def package_members():
    members = {name: b"content" for name in REQUIRED}
    for name in (*SCRIPTS, "settings.example.toml"):
        members[name] = (ROOT / name).read_bytes()
    members["_internal/app/defaults.toml"] = (ROOT / "app/defaults.toml").read_bytes()
    pe = b"MZ".ljust(60, b"\0") + (64).to_bytes(4, "little") + b"PE\0\0"
    members["Katalogos.exe"] = members["_internal/python312.dll"] = pe + b"\x64\x86"
    members["migration/AccessMigration.exe"] = pe + b"\x4c\x01"

    return members


def test_archive_rejects_bad_layout_identity_and_installation_state(tmp_path):
    path = tmp_path / "Katalogos.zip"
    members = package_members()

    def archive(changes):
        with ZipFile(path, "w") as bundle:
            for name, value in (members | changes).items():
                if value is not None:
                    bundle.writestr("Katalogos/" + name, value)
        return validate_package(path)

    archive({})
    for changes in (
        {"Help.html": None}, {"docs/guide.el.md": b""},
        {"migration/AccessMigration.exe": members["Katalogos.exe"]},
        {"_internal/core/ui/dialogs.js": b""}, {"_internal/core/templates/components/feedback.html": None},
        {"settings.example.toml": b'# Settings\n[app]\nid = "other"'},
        {"access_to_sqlite.py": b"modified"}, {"schema.sql": b"legacy"},
        {"_internal/nested/test.sqlite-wal": b""}, {"_internal/lib/data/file": b"data"},
        {"_internal/lib/settings.toml": b"settings"}, {"_internal/lib/auth.json": b"credentials"},
        {"_internal/lib/.initialized": b"marker"}, {"_internal/lib/application.log.1": b"log"},
    ):
        with pytest.raises(ValueError):
            archive(changes)
    path.write_bytes(path.read_bytes()[:-32])
    with pytest.raises(BadZipFile):
        validate_package(path)
