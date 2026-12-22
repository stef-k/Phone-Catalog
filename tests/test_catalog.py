import io
from contextlib import closing
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
import app as catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "catalog.sqlite"
        self.env = patch.dict(os.environ, {
            "KATALOGOS_DB_PATH": str(self.database),
            "KATALOGOS_ADMIN_PASSWORD": "test-only",
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        with closing(sqlite3.connect(self.database)) as conn, conn:
            conn.execute("CREATE TABLE katalogos (ID INTEGER PRIMARY KEY, antapokritis TEXT, arithmos TEXT, pliris_titlos TEXT, stratopedo TEXT, paratirisis TEXT)")
        catalog.app.config.update(TESTING=True)
        self.client = catalog.app.test_client()
        self.record = {
            "antapokritis": "Δοκιμή", "arithmos": "0123",
            "pliris_titlos": "Test", "stratopedo": "Location",
            "paratirisis": "",
        }

    def csrf(self):
        with self.client.session_transaction() as sess:
            return sess["csrf_token"]

    def login(self):
        self.client.get("/login")
        r = self.client.post("/login", data={"password": "test-only", "csrf_token": self.csrf()})
        self.assertEqual(r.status_code, 303)
        self.client.get("/")

    def post(self, url, data=None):
        return self.client.post(url, data={**(data or {}), "csrf_token": self.csrf()})

    def rows(self):
        with closing(sqlite3.connect(self.database)) as conn, conn:
            return conn.execute("SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos ORDER BY ID").fetchall()

    def create(self):
        self.assertEqual(self.post("/add", self.record).status_code, 303)
        return self.rows()[0][0]

    def test_guest_read_and_admin_mutations(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertIn("/login", self.client.get("/add").location)
        self.assertIn("/login", self.client.get("/edit/1").location)
        self.client.get("/login")
        self.assertIn("/login", self.post("/delete/1").location)
        self.assertEqual(self.rows(), [])

    def test_login_feedback_and_logout(self):
        self.client.get("/login")
        r = self.post("/login", {"password": "wrong"})
        self.assertEqual(r.status_code, 401)
        self.assertIn("Λανθασμένος", r.text)
        self.login()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.post("/logout").status_code, 303)
        self.assertIn("/login", self.client.get("/add").location)

    def test_full_crud_and_blank_fields(self):
        self.login()
        r = self.client.get("/add")
        self.assertNotRegex(r.text, r'name="paratirisis"[^>]*required')
        rowid = self.create()
        self.assertEqual(self.rows()[0][1:], tuple(self.record.values()))
        self.assertIn("Δοκιμή", self.client.get("/").text)
        edit = self.client.get(f"/edit/{rowid}")
        self.assertIn('value="0123"', edit.text)
        updated = {**self.record, "pliris_titlos": "", "stratopedo": "", "paratirisis": "changed"}
        self.assertEqual(self.post(f"/edit/{rowid}", updated).status_code, 303)
        self.assertEqual(self.rows()[0][1:], tuple(updated.values()))
        self.assertIn("Δ/Υ", self.client.get("/").text)
        self.assertEqual(self.client.get(f"/delete/{rowid}").status_code, 405)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.post(f"/delete/{rowid}").status_code, 303)
        self.assertEqual(self.rows(), [])

    def test_missing_and_invalid_records(self):
        self.login()
        self.assertEqual(self.client.get("/edit/999").status_code, 404)
        self.assertEqual(self.post("/edit/999", self.record).status_code, 404)
        self.assertEqual(self.rows(), [])
        self.post("/delete/999")
        self.assertIn("δεν υπάρχει πλέον", self.client.get("/").text)
        for field in ("antapokritis", "arithmos"):
            bad = {**self.record, field: " "}
            r = self.post("/add", bad)
            self.assertEqual(r.status_code, 400)
            self.assertIn('value="Test"', r.text)
            self.assertEqual(self.rows(), [])
        rowid = self.create()
        before = self.rows()
        incomplete = dict(self.record)
        incomplete.pop("stratopedo")
        self.assertEqual(self.post(f"/edit/{rowid}", incomplete).status_code, 400)
        self.assertEqual(self.rows(), before)

    def test_csrf_and_database_failure(self):
        self.login()
        rowid = self.create()
        before = self.rows()
        self.assertEqual(self.client.post(f"/delete/{rowid}").status_code, 400)
        self.assertEqual(self.client.post(f"/edit/{rowid}", data=self.record).status_code, 400)
        self.assertEqual(self.rows(), before)
        missing = Path(self.temp.name) / "missing.sqlite"
        with patch.dict(os.environ, {"KATALOGOS_DB_PATH": str(missing)}):
            r = self.post("/add", self.record)
            self.assertEqual(r.status_code, 503)
            self.assertIn('value="0123"', r.text)
            r = self.post(f"/edit/{rowid}", self.record)
            self.assertEqual(r.status_code, 503)
            self.assertIn('value="0123"', r.text)
            self.assertFalse(missing.exists())
        self.assertEqual(self.rows(), before)

    def test_excel_preserves_text(self):
        self.login()
        self.record["arithmos"] = "01234"
        self.record["paratirisis"] = "=1+1"
        self.create()
        r = self.client.get("/export-to-excel")
        self.assertEqual(r.status_code, 200)
        sheet = load_workbook(io.BytesIO(r.data)).active
        headings = {v.value: v.column for v in sheet[1]}
        self.assertEqual(sheet.cell(2, headings["arithmos"]).value, "01234")
        cell = sheet.cell(2, headings["paratirisis"])
        self.assertEqual(cell.value, "=1+1")
        self.assertEqual(cell.data_type, "s")

if __name__ == "__main__":
    unittest.main()
