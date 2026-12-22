import io
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import first_run


class FirstRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.schema = Path(__file__).resolve().parents[1] / "schema.sql"
        (self.root / "schema.sql").write_bytes(self.schema.read_bytes())
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_first_run_prompts_with_legacy_windows_encoding(self):
        buffer = io.BytesIO()
        with io.TextIOWrapper(buffer, encoding="cp1252") as stream:
            with patch("first_run.sys.stdout", stream), patch("first_run.sys.stderr", stream):
                self.assertEqual(first_run.localized("First launch", "Πρώτη εκκίνηση"), "First launch")
                self.assertTrue(first_run.initialize(self.root, read_password=lambda _: "test-password-123", confirm=lambda _: "y"))
            stream.flush()
            self.assertIn(b"First launch", buffer.getvalue())

    def test_create_and_preserve_catalog(self):
        passwords = iter(["short", "not-the-same-123", "different-456", "test-password-123", "test-password-123"])
        self.assertTrue(first_run.initialize(self.root, read_password=lambda _: next(passwords), confirm=lambda _: "y"))
        self.assertEqual((self.root / "server.txt").read_text(), "HOST=127.0.0.1\nPORT=5003\n")
        self.assertEqual((self.root / "password.txt").read_text().strip(), "test-password-123")
        with closing(sqlite3.connect(self.root / "katalogos.sqlite")) as db, db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM katalogos").fetchone(), (0,))
            db.execute("INSERT INTO katalogos (antapokritis,arithmos) VALUES (?,?)", ("Test", "0123"))
        prior = {p.name: p.read_bytes() for p in self.root.iterdir()}
        with patch("first_run.initialize") as setup:
            first_run.before_start(self.root, scheduled=True)
            setup.assert_not_called()
        self.assertFalse(first_run.initialize(self.root))
        self.assertEqual(prior, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_missing_database_with_config_is_not_fresh(self):
        (self.root / "password.txt").write_text("existing", encoding="utf-8")
        self.assertFalse(first_run.fresh_install(self.root))
        with patch("first_run.initialize") as setup:
            first_run.before_start(self.root)
            setup.assert_not_called()
        self.assertFalse((self.root / "katalogos.sqlite").exists())

    def test_explicit_config_and_sqlite_sidecar_prevent_initialization(self):
        with patch.dict(os.environ, {"KATALOGOS_DB_PATH": "external.sqlite"}):
            self.assertFalse(first_run.initialize(self.root))
        sidecar = self.root / "katalogos.sqlite-wal"
        sidecar.write_bytes(b"synthetic")
        self.assertFalse(first_run.initialize(self.root))
        self.assertEqual(sidecar.read_bytes(), b"synthetic")

    def test_cancel_and_invalid_schema_leave_no_files(self):
        with self.assertRaises(RuntimeError):
            first_run.initialize(self.root, confirm=lambda _: "")
        self.assertEqual(list(self.root.iterdir()), [self.root / "schema.sql"])
        (self.root / "schema.sql").write_text("INVALID SQL;", encoding="utf-8")
        with self.assertRaises(sqlite3.Error):
            first_run.initialize(self.root, read_password=lambda _: "test-password-123", confirm=lambda _: "y")
        self.assertEqual(list(self.root.iterdir()), [self.root / "schema.sql"])

    def test_noninteractive_and_concurrent_launch_are_rejected(self):
        with self.assertRaises(RuntimeError):
            first_run.before_start(self.root, scheduled=True)
        self.assertFalse((self.root / "password.txt").exists())
        (self.root / ".catalog-setup.lock").mkdir()
        with self.assertRaises(RuntimeError):
            first_run.before_start(self.root)
        self.assertFalse((self.root / "katalogos.sqlite").exists())

    def test_exclusive_create_failure_rolls_back_only_owned_files(self):
        original_open = os.open
        def fail(name, *args, **kwargs):
            if Path(name).name == "password.txt":
                raise PermissionError("test failure")
            return original_open(name, *args, **kwargs)
        with patch("first_run.os.open", side_effect=fail):
            with self.assertRaises(PermissionError):
                first_run.initialize(self.root, read_password=lambda _: "test-password-123", confirm=lambda _: "y")
        self.assertEqual(list(self.root.iterdir()), [self.root / "schema.sql"])


if __name__ == "__main__":
    unittest.main()
