"""Verify actual Excel responses and the independent Access interchange format."""
from contextlib import closing
import csv
from io import BytesIO, StringIO
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from openpyxl import load_workbook

from test_editor import catalog, login
from test_recovery import events, serving

URL = "/export-to-excel"
COLUMNS = ("ID", "antapokritis", "pliris_titlos", "arithmos", "stratopedo", "paratirisis")
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
CONTACTS = [
    (-1, "Νύχτα", "001-2", None, "", "A\r\nB"),
    (0, "Άγγελος", "+30 210", "", " ", None),
    (23, None, None, None, None, None),
    (2**63 - 1, "Άγγελος", "=1+2", '-Χ,"Ψ"', "@foo", "_x0041_"),
    (-2**63, "ΑΓΓΕΛΟΣ", "001", "Τίτλος", " Αθήνα ", "Γ\nΔ"),
]


def check_book(content, expected):
    with closing(load_workbook(BytesIO(content))) as book:
        assert book.sheetnames == ["Katalogos"]
        sheet = book.active
        assert sheet.freeze_panes == "A2" and sheet.auto_filter.ref == f"A1:F{len(expected) + 1}"
        assert tuple(cell.value for cell in sheet[1]) == COLUMNS and all(cell.font.bold for cell in sheet[1])
        for cells, values in zip(sheet.iter_rows(min_row=2), expected, strict=True):
            assert tuple(cell.value for cell in cells) == values
            for cell, value in zip(cells, values):
                if value is not None:
                    assert cell.data_type == ("n" if isinstance(value, int) else "s")


def test_complete_download_is_fresh_and_literal(catalog):
    client, db = catalog
    page = client.get("/").text
    assert f'href="{URL}"' in page and "Εξαγωγή σε Excel" in page
    with client.get(URL) as empty:
        check_book(empty.data, [])
    with db.write() as conn:
        conn.executemany("INSERT INTO katalogos VALUES (?,?,?,?,?,?)", CONTACTS)
    expected = [
        (str(-2**63), "ΑΓΓΕΛΟΣ", "Τίτλος", "001", " Αθήνα ", "Γ\nΔ"),
        (0, "Άγγελος", None, "+30 210", " ", None),
        (str(2**63 - 1), "Άγγελος", '-Χ,"Ψ"', "=1+2", "@foo", "_x0041_"),
        (-1, "Νύχτα", None, "001-2", None, "A\r\nB"),
        (23, None, None, None, None, None),
    ]
    for admin in (False, True):
        if admin:
            login(client)
        with client.get(URL + "?search=no-match") as result:
            assert result.status_code == 200 and result.mimetype == XLSX and result.cache_control.no_store
            assert result.headers["Content-Disposition"] == "attachment; filename=katalogos.xlsx"
            check_book(result.data, expected)
        with client.head(URL) as head:
            assert head.status_code == 200 and head.mimetype == XLSX and not head.data
    with client.get(URL, headers={"Range": "bytes=0-1"}) as partial:
        assert partial.status_code == 206 and partial.data == b"PK"
    assert client.get(URL, headers={"Range": "bytes=99999999-"}).status_code == 416


def test_split_keeps_ties_and_rejects_bad_last_part(serving):
    client, db, path = serving
    limit = "😀" * 16383 + "α"
    with db.write() as conn:
        conn.executemany("INSERT INTO katalogos VALUES (?, 'Α', '001', NULL, '', NULL)",
                         ((n,) for n in range(1, 10001)))
        conn.execute("INSERT INTO katalogos VALUES (?, 'Α', '002', NULL, NULL, ?)", (10**15, limit))
    with client.get(URL) as result:
        assert result.status_code == 200 and result.mimetype == "application/zip"
        assert result.headers["Content-Disposition"] == "attachment; filename=katalogos-excel.zip"
        with ZipFile(BytesIO(result.data)) as archive:
            assert archive.namelist() == ["katalogos-001.xlsx", "katalogos-002.xlsx"]
            check_book(archive.read("katalogos-001.xlsx"), [(n, "Α", None, "001", None, None) for n in range(1, 10001)])
            check_book(archive.read("katalogos-002.xlsx"), [(str(10**15), "Α", None, "002", None, limit)])
    with db.write() as conn:
        conn.execute("UPDATE katalogos SET paratirisis=? WHERE ID=?", (limit + "β", 10**15))
    failed = client.get(URL)
    assert failed.status_code == 422 and "Content-Disposition" not in failed.headers
    assert "Δεν δημιουργήθηκε αρχείο." in failed.text and "32.767" in failed.text
    event, = events(path)
    assert event["level"] == "WARNING" and event["reference"] in failed.text


def test_export_faults_report_once_and_allow_retry(serving, monkeypatch):
    client, db, path = serving
    streams = []

    def delivery(stream, *args):
        streams.append(stream)
        raise OSError("private fault")

    for phase, target, status in (
        ("sort", "app.export.sort_records", 500),
        ("workbook", "core.excel.ZipFile", 500),
        ("delivery", "app.export.download_file", 503),
    ):
        with monkeypatch.context() as patch:
            patch.setattr(target, delivery if phase == "delivery" else fail)
            failed = client.get(URL)
            assert failed.status_code == status and failed.mimetype == "text/html"
            assert "Content-Disposition" not in failed.headers and "private" not in failed.text
            assert "Επιστροφή στον κατάλογο" in failed.text
    assert streams[0].closed
    moved = db.path.rename(db.path.with_suffix(".offline"))
    failed = client.get(URL)
    assert failed.status_code == 503 and "Δοκιμάστε ξανά" in failed.text
    with monkeypatch.context() as patch:
        patch.setattr("app.export.render_template", fail)
        fallback = client.get(URL)
    assert fallback.status_code == 503 and "Content-Disposition" not in fallback.headers
    assert f'href="{URL}">Δοκιμάστε ξανά</a>' in fallback.text
    assert "επικοινωνήστε με τον διαχειριστή" in fallback.text
    assert not db.path.exists()
    moved.rename(db.path)
    with client.get(URL) as result:
        assert result.status_code == 200 and result.mimetype == XLSX
    reports = events(path)
    assert [entry["phase"] for entry in reports] == ["sort", "workbook", "delivery", "read", "read"]
    assert reports[-1]["reference"] in fallback.text
    assert all(entry["operation"] == "export_excel" and entry["write_outcome"] == "none" for entry in reports)


def fail(*args, **kwargs):
    raise RuntimeError("private fault")


def test_access_interchange_in_schema_order(catalog, tmp_path):
    _, db = catalog
    with db.write() as conn:
        conn.executemany("INSERT INTO katalogos VALUES (?,?,?,?,?,?)", CONTACTS)
    folder = tmp_path / "CSV"
    folder.mkdir()
    shutil.copyfile(db.backup(), folder / "katalogos.sqlite")
    subprocess.run([sys.executable, Path(__file__).resolve().parents[1] / "sqlite_to_access.py"],
                   cwd=folder, check=True)
    data = (folder / "katalogos.csv").read_bytes()
    assert data.startswith(b"ID,antapokritis,arithmos,pliris_titlos,stratopedo,paratirisis\r\n")
    assert '"-Χ,""Ψ"""'.encode() in data and data.endswith(b"\r\n")
    _, *rows = csv.reader(StringIO(data.decode("utf-8"), newline=""))
    assert sorted(rows) == sorted(["" if v is None else str(v) for v in contact] for contact in CONTACTS)
