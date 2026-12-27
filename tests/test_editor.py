"""Administrator contact changes against a disposable managed catalog."""
from contextlib import contextmanager
import re
import sqlite3

import pytest

from core.bootstrap import create_app
from core.config import load_settings
from core.database import Database
from core.security import set_password

CONTACT = dict(antapokritis=" Βήτα ", arithmos="001-2 ext. 4", pliris_titlos="", stratopedo="", paratirisis="A\r\nB")


@pytest.fixture
def catalog(tmp_path):
    settings = load_settings(data_dir=tmp_path)
    set_password(settings, "Disposable password")
    db = Database(settings)
    db.prepare(create=True)
    return create_app(settings).test_client(), db


def login(client):
    guest = re.search(r'name="_csrf" value="([^"]+)"', client.get("/login").text)[1]
    client.post("/login", data={"_csrf": guest, "password": "Disposable password"})
    return re.search(r'name="_csrf" value="([^"]+)"', client.get("/add").text)[1]


def snapshot(page):
    return re.search(r'name="snapshot" value="([a-f0-9]+)"', page.text)[1]


def rows(db):
    with db.read() as conn:
        return list(map(tuple, conn.execute("SELECT * FROM katalogos ORDER BY ID")))


def test_guests_and_signed_out_forms(catalog):
    client, db = catalog
    csrf = re.search(r'name="_csrf" value="([^"]+)"', client.get("/login").text)[1]
    for path in ("/add", "/edit/0"):
        for read in (client.get, client.head):
            response = read(path)
            assert response.status_code == 302 and response.location == "/login"
    for path in ("/add", "/edit/0", "/delete/0"):
        for data, status in ((CONTACT, 400), (dict(CONTACT, _csrf=csrf), 403)):
            denied = client.post(path, data=data)
            assert denied.status_code == status and "Βήτα" not in denied.text
    for read in (client.get, client.head):
        assert read("/delete/0").status_code == 405
    token = login(client)
    client.post("/logout", data={"_csrf": token})
    for path in ("/add", "/edit/0", "/delete/0"):
        denied = client.post(path, data=dict(CONTACT, _csrf=token))
        assert denied.status_code == 400 and "Βήτα" not in denied.text
    assert rows(db) == []


def test_add_duplicate_refresh_edit_and_restart(catalog):
    client, db = catalog
    data = dict(CONTACT, _csrf=login(client), ID="999")
    for _ in range(2):
        response = client.post("/add", data=data)
        assert response.status_code == 303 and response.location == "/"
        assert client.get("/").text.count("Η εγγραφή ολοκληρώθηκε με επιτυχία.") == 1
        assert "Η εγγραφή ολοκληρώθηκε" not in client.get("/").text
    fields = (" Βήτα ", "001-2 ext. 4", "", "", "A\nB")
    assert rows(db) == [(1, *fields), (2, *fields)]
    update = dict(data, antapokritis="άλφα", snapshot=snapshot(client.get("/edit/2")))
    assert client.post("/edit/2", data=update).status_code == 303
    client.application = create_app(db.settings)
    page = client.get("/").text
    assert page.index('href="/edit/2"') < page.index('href="/edit/1"')
    assert "Η εγγραφή ενημερώθηκε με επιτυχία." in page
    assert rows(db) == [(1, *fields), (2, "άλφα", *fields[1:])]


def test_imported_values_and_signed_extremes(catalog):
    client, db = catalog
    csrf = login(client)
    for invalid in ("x", str(2**63), str(-(2**63)-1)):
        assert client.post("/edit/" + invalid, data={"_csrf": csrf}).status_code == 404
    for key in (0, -(2**63), 2**63-1):
        with db.write() as conn:
            conn.execute("INSERT INTO katalogos VALUES (?, ?, ?, NULL, ?, ?)", (key, "\r\nΩ", "001", "Σ", "A\r\nB"))
        path = f"/edit/{key}"
        assert client.head(path).status_code == 200
        page = client.get(path)
        assert 'name="snapshot"' in page.text and "Δ/Υ" not in page.text
        data = dict(CONTACT, antapokritis="\nΩ", arithmos="001", _csrf=csrf, snapshot=snapshot(page))
        assert client.post(path, data=data).status_code == 303
        data["snapshot"] = snapshot(client.get(path))
        assert client.post(path, data=data).status_code == 303
        assert (key, "\r\nΩ", "001", None, "", "A\r\nB") in rows(db)


def test_correction_conflict_disappearance_and_reuse(catalog):
    client, db = catalog
    csrf = login(client)
    client.post("/add", data=dict(CONTACT, _csrf=csrf))
    path = "/edit/1"
    original = snapshot(client.get(path))
    deletion = dict(_csrf=csrf, snapshot=snapshot(client.get("/")))
    assert deletion["snapshot"] == original
    data = dict(CONTACT, _csrf=csrf, snapshot=original, paratirisis="<draft>")
    for invalid in ([], [original, original], ["A"*64]):
        error = client.post(path, data=dict(data, snapshot=invalid, arithmos=""))
        assert error.status_code == 400 and error.text.count("readonly") == 5
        assert "&lt;draft&gt;" in error.text and "data-starter-submit-once" not in error.text
    incomplete = client.post(path, data=dict(data, arithmos=["001", "002"], stratopedo=[]))
    assert incomplete.status_code == 400 and 'value="001"' in incomplete.text
    assert incomplete.text.count('aria-invalid="true"') == 2
    correction = client.post(path, data=dict(data, arithmos=" \t"))
    assert correction.status_code == 400 and snapshot(correction) == original
    assert 'id="form-error"' in correction.text and 'aria-describedby="form-error"' in correction.text
    assert client.post(path, data=dict(data, arithmos="new")).status_code == 303
    for phone in ("new", "replacement"):
        conflict = client.post(path, data=data)
        assert conflict.status_code == 409 and "&lt;draft&gt;" in conflict.text
        assert conflict.text.count("readonly") == 5 and 'href="/edit/1"' in conflict.text
        stale = client.post("/delete/1", data=deletion)
        assert stale.status_code == 409 and "Η εγγραφή έχει αλλάξει." in stale.text
        assert 'action="/delete/' not in stale.text and rows(db)[0][2] == phone
        current = snapshot(client.get("/"))
        assert client.post("/delete/1", data=dict(_csrf=csrf, snapshot=current)).status_code == 303
        missing_delete = client.post("/delete/1", data=deletion)
        assert missing_delete.status_code == 303 and missing_delete.location == "/"
        assert client.get("/").text.count("Η εγγραφή δεν υπάρχει πλέον.") == 1
        assert "Η εγγραφή δεν υπάρχει πλέον." not in client.get("/").text
        assert client.post(path, data=dict(data, arithmos="")).status_code == 400
        missing = client.post(path, data=data)
        assert missing.status_code == 404 and "&lt;draft&gt;" in missing.text
        assert client.get(path).status_code == 404 and rows(db) == []
        client.post("/add", data=dict(data, arithmos="replacement"))


def test_known_abort_and_uncertain_commit(catalog, monkeypatch):
    client, db = catalog
    data = dict(CONTACT, _csrf=login(client))
    saved = db.path.rename(db.path.with_suffix(".offline"))
    failure = client.post("/add", data=data)
    assert failure.status_code == 503 and "Δεν έγινε αποθήκευση." in failure.text
    assert "data-starter-submit-once" in failure.text and not db.path.exists()
    saved.rename(db.path)
    real_write = Database.write

    @contextmanager
    def close_failed(database):
        with real_write(database) as conn:
            yield conn
        raise sqlite3.OperationalError("private diagnostic")

    monkeypatch.setattr(Database, "write", close_failed)
    uncertain = client.post("/add", data=data)
    assert uncertain.status_code == 503 and "Δεν μπορέσαμε να επιβεβαιώσουμε" in uncertain.text
    assert "data-starter-submit-once" not in uncertain.text and "private diagnostic" not in uncertain.text
    assert len(rows(db)) == 1
    deletion = dict(_csrf=data["_csrf"], snapshot=snapshot(client.get("/")))
    removed = client.post("/delete/1", data=deletion)
    assert removed.status_code == 503 and "Δεν μπορέσαμε να επιβεβαιώσουμε" in removed.text
    assert 'action="/delete/' not in removed.text and rows(db) == []


def test_confirmed_delete_only_removes_selected_row_after_recovery(catalog):
    client, db = catalog
    keys = [-(2**63), 0, 2**63-1]
    with db.write() as conn:
        conn.executemany("INSERT INTO katalogos (ID) VALUES (?)", [(key,) for key in keys])
    assert "/delete/" not in client.get("/").text
    csrf = login(client)
    path = f"/delete/{keys[0]}"
    assert client.get(path).status_code == client.head(path).status_code == 405
    page = client.get("/")
    assert page.text.count('id="starter-confirm"') == 1
    assert page.text.count("data-starter-confirm=") == 3
    token = snapshot(page)
    assert client.post(path, data={"snapshot": token}).status_code == 400
    for invalid in ([], [token, token], ["x"*64]):
        response = client.post(path, data=dict(_csrf=csrf, snapshot=invalid))
        assert response.status_code == 400 and 'action="/delete/' not in response.text
    data = dict(_csrf=csrf, snapshot=token)
    with db.write():
        failure = client.post(path, data=data)
        assert failure.status_code == 303 and failure.location == "/"
    notice = client.get("/")
    assert notice.text.count("Η εγγραφή δεν διαγράφηκε.") == 1
    for key in keys:
        assert rows(db)[0][0] == key
        path = f"/delete/{key}"
        response = client.post(path, data=dict(_csrf=csrf, snapshot=snapshot(notice), ID=9))
        assert response.status_code == 303 and response.location == "/"
        notice = client.get("/")
        assert notice.text.count("Η εγγραφή διαγράφηκε με επιτυχία.") == 1
        assert "Η εγγραφή δεν διαγράφηκε." not in notice.text
    assert rows(db) == [] and "Η εγγραφή διαγράφηκε" not in client.get("/").text
