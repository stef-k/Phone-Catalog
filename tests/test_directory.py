"""Public directory behavior across actual SQLite reads."""
import re

import pytest

from core.bootstrap import create_app
from core.config import load_settings
from core.database import Database
from core.helpers import record_snapshot
from core.security import set_password


@pytest.fixture
def catalog(tmp_path):
    settings = load_settings(data_dir=tmp_path)
    set_password(settings, "Disposable password")
    db = Database(settings)
    db.prepare(create=True)
    return create_app(settings).test_client(), db


def test_directory_order_and_display(catalog):
    client, db = catalog
    empty = client.get("/").text
    assert "ΕΝΕΡΓΕΙΕΣ" in empty and "Ο κατάλογος είναι κενός." in empty
    assert "Δεν βρέθηκαν εγγραφές." not in empty
    # The unenhanced directory must be usable until the local modules load.
    assert re.search(r'<input [^>]*id="search"[^>]* disabled>', empty)
    assert "Φορτώστε ξανά" in empty
    assert 'src="/static/search.js"' in empty
    for path in ("/static/search.js", "/_starter/table-search.js"):
        with client.get(path) as module:
            assert module.status_code == 200 and module.mimetype in ("text/javascript", "application/javascript")
    imported = (0, "Άγγελος", "00\x0012", "", " ", "<b>")
    records = [
        (99, "Office", "001-24", "ΘΕΣΣΑΛΟΝΙΚΗ", "Βόλος", ""),
        (85, "Μαΐου", "+30 210", "Κέντρο", "Πάτρα", None),
        (71, "Άγγελος", "001-23", "Θεσσαλονίκη", "Αθήνα", "Νύχτα"),
        (9, "ΑΛΦΑ", None, None, None, None),
        (4, "άλφα", None, None, None, None),
        (2, "Βήτα", None, None, None, None),
        (1, "Office", None, None, None, None),
        (6, None, None, None, None, None),
        (-1, "Νύχτα", "001-2", None, "", "A\r\nB"),
        imported,
        (23, None, None, None, None, None),
    ]
    with db.write() as conn:
        conn.executemany("INSERT INTO katalogos VALUES (?,?,?,?,?,?)", records)

    for admin in (False, True):
        if admin:
            csrf = re.search(r'name="_csrf" value="([^"]+)"', client.get("/login").text)[1]
            assert client.post("/login", data={"_csrf": csrf, "password": "Disposable password"}).status_code == 302
        page = client.get("/")
        assert page.status_code == 200 and page.cache_control.no_store
        assert re.findall('data-record-id="(-?\\d+)"', page.text) == [
            "0", "71", "4", "9", "2", "85", "-1", "1", "99", "6", "23"
        ]
        cells = re.findall(r'<td data-search-cell>(.*?)</td>', page.text, re.S)
        assert len(cells) == 5 * len(records)
        assert cells[:5] == ["Άγγελος", "00\ufffd12", "Δ/Υ", " ", "&lt;b&gt;"]
        assert "Ο κατάλογος είναι κενός." not in page.text
        target = "Ανταποκριτής: Άγγελος — Αριθμός: 00\ufffd12"
        assert f'aria-label="Ενημέρωση — {target}"' in page.text
        if admin:
            assert f'aria-label="Διαγραφή — {target}"' in page.text
            assert f'data-starter-confirm="{target}"' in page.text
            assert record_snapshot(imported) in page.text
        assert cells[-10:] == ["Δ/Υ"] * 10
        head = client.head("/")
        assert head.status_code == 200 and not head.data


def test_storage_unavailable_and_recovery(catalog):
    client, db = catalog
    saved = db.path.rename(db.path.with_suffix(".offline"))
    head = client.head("/")
    assert head.status_code == 503 and not head.data
    page = client.get("/")
    assert page.status_code == 503 and 'role="alert"' in page.text
    assert "Ο κατάλογος δεν είναι διαθέσιμος αυτή τη στιγμή." in page.text
    assert 'href="/">Δοκιμάστε ξανά' in page.text and "<table" not in page.text
    assert "Ο κατάλογος είναι κενός." not in page.text and "Δεν βρέθηκαν εγγραφές." not in page.text
    assert not db.path.exists()
    saved.rename(db.path)
    page = client.get("/")
    assert page.status_code == 200 and "ΕΝΕΡΓΕΙΕΣ" in page.text and "data-search-row" not in page.text
