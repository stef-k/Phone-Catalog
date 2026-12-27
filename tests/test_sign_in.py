"""Catalog journeys through the starter's real password routes and signed sessions."""
import re
import time

import pytest

from core.bootstrap import create_app
from core.config import load_settings
from core.database import Database
from core.security import set_password

PASSWORD = "Disposable password"


@pytest.fixture
def settings(tmp_path):
    settings = load_settings(data_dir=tmp_path)
    set_password(settings, PASSWORD)
    Database(settings).prepare(create=True)
    return settings


def token(page):
    return re.search(r'name="_csrf" value="([^"]+)"', page.text)[1]


def sign_in(client):
    csrf = token(client.get("/login"))
    response = client.post("/login?next=/login", data={"_csrf": csrf, "password": PASSWORD})
    assert response.status_code == 302 and response.location == "/"
    renewed = token(client.get("/"))
    assert csrf != renewed
    return renewed


def test_greek_sign_in_and_logout(settings, monkeypatch):
    client = create_app(settings).test_client()
    page = client.get("/login")
    assert page.status_code == 200 and page.cache_control.no_store
    assert "Είσοδος Διαχειριστή" in page.text and "θα πρέπει να εισέλθετε" in page.text
    assert 'href="/">Επιστροφή στην αρχική σελίδα' in page.text
    assert 'name="username"' not in page.text
    csrf = token(page)
    for data in ({}, {"_csrf": "invalid"}):
        denied = client.post("/login", data=data)
        assert denied.status_code == 400 and "Φορτώστε ξανά" in denied.text

    now = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: now)
    for password in ["", "incorrect", "incorrect", "incorrect", "incorrect", PASSWORD]:
        page = client.post("/login", data={"password": password, "_csrf": csrf})
        assert page.status_code == (429 if password == PASSWORD else 401)
        message = "Πάρα πολλές προσπάθειες." if password == PASSWORD else "Λανθασμένος κωδικός."
        assert message in page.text and 'role="alert"' in page.text
        assert 'aria-describedby="login-error"' in page.text and page.cache_control.no_store
        assert PASSWORD not in page.text and "incorrect" not in page.text

    now += 61
    renewed = sign_in(client)
    assert client.post("/login", data={"_csrf": renewed, "password": "wrong"}).status_code == 401
    assert client.get("/login").status_code == 302
    assert client.get("/logout").status_code == client.head("/logout").status_code == 405
    assert client.post("/logout", data={"_csrf": csrf}).status_code == 400
    response = client.post("/logout", data={"_csrf": renewed})
    assert response.status_code == 302 and response.location == "/login"
    assert client.post("/logout", data={"_csrf": renewed}).status_code == 400
    assert client.get("/login").status_code == 200


def rejected_drafts(client, csrf, settings):
    payload = dict(_csrf=csrf, antapokritis="Private draft", arithmos="001",
                   pliris_titlos="", stratopedo="", paratirisis="")
    for path in ("/add", "/edit/0", "/delete/0"):
        response = client.post(path, data=payload)
        assert response.status_code == 400 and "Private draft" not in response.text
        assert "Φορτώστε ξανά τη φόρμα" in response.text
    with Database(settings).read() as conn:
        assert conn.execute("SELECT COUNT(*) FROM katalogos").fetchone()[0] == 0


def test_session_expiration_with_and_without_save(settings, monkeypatch):
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now)
    app = create_app(settings)
    reader, writer = app.test_client(), app.test_client()
    stale = sign_in(reader)
    sign_in(writer)
    now += 19 * 60
    assert "Αποσύνδεση" in reader.get("/").text
    # Save the real signed session without adding a test-only catalog route.
    with writer.session_transaction() as session:
        session.modified = True
    now += 2 * 60
    rejected_drafts(reader, stale, settings)
    assert reader.post("/logout", data={"_csrf": stale}).status_code == 400
    assert 'href="/login"' in reader.get("/").text
    assert "Αποσύνδεση" in writer.get("/").text


def test_restart_and_password_rotation(settings):
    app = create_app(settings)
    clients = [app.test_client(), app.test_client()]
    tokens = [sign_in(client) for client in clients]
    restarted = create_app(settings)
    for client in clients:
        client.application = restarted
        assert "Αποσύνδεση" in client.get("/").text
    set_password(settings, "Another disposable password")
    rotated = create_app(settings)
    for client, csrf in zip(clients, tokens):
        client.application = rotated
        rejected_drafts(client, csrf, settings)
        assert client.post("/logout", data={"_csrf": csrf}).status_code == 400
        assert client.get("/login").status_code == 200
