"""Follow catalog failures through the response, serving log and persisted rows."""
from contextlib import contextmanager
import json
import sqlite3
import sys

import pytest

from app import editor
from core.database import Database
from test_editor import CONTACT, catalog, login, rows, snapshot


@pytest.fixture
def serving(catalog):
    client, db = catalog
    writer = client.application.extensions["starter_diagnostics"]
    writer.activate(db.settings)
    try:
        yield client, db, db.settings.data_dir / "logs/application.log"
    finally:
        writer.close()


def events(path):
    lines = path.read_bytes().splitlines()
    assert all(len(line) < 1024 and b"private" not in line for line in lines)
    return [json.loads(line) for line in lines]


def broken(*args, **kwargs):
    raise RuntimeError("private rendering fault")


def test_pre_view_errors_keep_status_headers_and_one_event(serving, monkeypatch):
    client, db, path = serving
    assert client.get("/edit/1").status_code == 302
    assert client.post("/add", data=CONTACT).status_code == 400
    client.get("/login")
    with client.session_transaction() as session:
        csrf = session["_csrf"]
    assert client.post("/add", data=dict(CONTACT, _csrf=csrf)).status_code == 403
    client.application.config["MAX_CONTENT_LENGTH"] = 10
    assert client.post("/edit/1", data=CONTACT).status_code == 413
    monkeypatch.setattr("app.recovery.render_template", broken)
    response = client.get("/delete/1")
    assert response.status_code == 405 and "POST" in response.allow
    assert [event["result"] for event in events(path)] == [
        "login_redirect", "csrf", "denied", "oversized", "method"
    ]
    assert events(path)[-1]["reference"] in response.text and rows(db) == []


def test_head_checks_rendering_without_consuming_notice_or_renewing_session(serving, monkeypatch):
    client, db, path = serving
    assert client.post("/add", data=dict(CONTACT, _csrf=login(client))).status_code == 303
    for url in ("/", "/add", "/edit/1"):
        response = client.head(url)
        assert response.status_code == 200 and not response.data and "Set-Cookie" not in response.headers

    assert "Η εγγραφή ολοκληρώθηκε" in client.get("/").text

    monkeypatch.setattr(client.application.jinja_env, "get_template", broken)
    response = client.head("/")
    assert not response.data and response.status_code == client.get("/").status_code == 500
    db.path.rename(db.path.with_suffix(".offline"))
    response = client.head("/")
    assert not response.data and response.status_code == client.get("/").status_code == 500
    assert [event["phase"] for event in events(path)] == ["write", "render", "render", "read", "read"]


def test_response_failure_after_commit_and_failed_redirected_read(serving, monkeypatch):
    client, db, path = serving
    data = dict(CONTACT, _csrf=login(client), antapokritis="private name")
    with monkeypatch.context() as patch:
        patch.setattr(editor, "flash", broken)
        response = client.post("/add", data=data)
        assert response.status_code == 500 and "Η αλλαγή αποθηκεύτηκε." in response.text
        assert "private" not in response.text and len(rows(db)) == 1
        error, = events(path)
        assert error["write_outcome"] == "committed" and error["reference"] in response.text
    assert client.post("/add", data=data).status_code == 303
    monkeypatch.setattr(client.application.jinja_env, "get_template", broken)
    failed = client.get("/")
    assert failed.status_code == 500 and "Ελέγξτε τον κατάλογο" in failed.text
    assert "private" not in failed.text and "αποθηκεύτηκε" not in failed.text and len(rows(db)) == 2
    _, success, read = events(path)
    assert success["status"] == 303 and success["level"] == "INFO"
    assert read["operation"] == "list" and read["reference"] in failed.text and read["write_outcome"] == "none"


def test_missing_record_keeps_primary_even_if_template_fails(serving, monkeypatch):
    client, db, path = serving
    login(client)
    monkeypatch.setattr(editor, "render_template", broken)
    response = client.get("/edit/0")
    event, = events(path)
    assert event["level"] == "INFO" and event["result"] == "missing" and event["status"] == 404
    assert response.status_code == 404 and event["reference"] in response.text and "private" not in response.text
    response = client.get("/add")
    assert response.status_code == 500 and events(path)[-1]["level"] == "ERROR"
    assert 'href="/add"' in response.text


def test_unexpected_error_preserves_authorized_text_only_on_normal_recovery(serving, monkeypatch):
    client, db, path = serving
    data = dict(CONTACT, _csrf=login(client), antapokritis="private name")
    monkeypatch.setattr(editor, "save_record", broken)
    response = client.post("/add", data=data)
    assert response.status_code == 500 and "private name" in response.text
    assert response.text.count("readonly") == 5 and "private rendering" not in response.text
    monkeypatch.setattr(client.application.jinja_env, "get_template", broken)
    failed = client.post("/add", data=data)
    assert failed.status_code == 500 and "private" not in failed.text and rows(db) == []
    assert len(events(path)) == 2 and events(path)[-1]["reference"] in failed.text


def test_rollback_failed_cleanup_and_uncertain_commit(serving, monkeypatch):
    client, db, path = serving
    data = dict(CONTACT, _csrf=login(client), antapokritis="private name")
    real_write = Database.write

    @contextmanager
    def failed_commit(database):
        with real_write(database) as conn:
            yield conn
            try:
                raise sqlite3.OperationalError("private primary")
            finally:
                raise RuntimeError("private cleanup")

    with monkeypatch.context() as patch:
        patch.setattr(Database, "write", failed_commit)
        response = client.post("/add", data=data)
        assert response.status_code == 503 and "Δεν μπορέσαμε" in response.text
        error, = events(path)
        assert error["write_outcome"] == "unknown" and error["exception_type"] == "OperationalError"
    with db.write() as conn:
        conn.execute("""CREATE TRIGGER reject AFTER INSERT ON katalogos
                        BEGIN SELECT RAISE(ABORT, 'private database fault'); END""")
    response = client.post("/add", data=data)
    assert response.status_code == 503 and 'value="private name"' in response.text
    assert rows(db) == [] and events(path)[-1]["write_outcome"] == "rolled_back"


def test_redirected_read_preserves_distinct_notices(serving):
    client, db, path = serving
    csrf = login(client)
    client.post("/add", data=dict(CONTACT, _csrf=csrf))
    offline = db.path.rename(db.path.with_suffix(".offline"))
    page = client.get("/")
    assert page.status_code == 503 and page.text.index("Η εγγραφή ολοκληρώθηκε") < page.text.index("Ο κατάλογος δεν")
    assert 'data-starter-close-alert' not in page.text
    offline.rename(db.path)
    client.post("/add", data=dict(CONTACT, _csrf=csrf))
    client.post("/delete/9", data=dict(snapshot="0"*64, _csrf=csrf))
    mixed = client.get("/")
    assert 'data-starter-close-alert' not in mixed.text and 'role="status"' in mixed.text
    deletion = dict(snapshot=snapshot(mixed), _csrf=csrf)
    offline = db.path.rename(db.path.with_suffix(".offline"))
    assert client.post("/delete/1", data=deletion).status_code == 303
    page = client.get("/")
    delete, read = events(path)[-2:]
    assert delete["status"] == 303 and read["status"] == page.status_code == 503
    assert page.text.index(delete["reference"]) < page.text.index(read["reference"])
    offline.rename(db.path)
    assert len(rows(db)) == 2 and delete["reference"] not in client.get("/").text


def test_rotation_and_sink_failures_leave_mutation_intact(serving, monkeypatch, capsys):
    client, db, path = serving
    data = dict(CONTACT, _csrf=login(client))
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b" "*1024**2)
    assert client.post("/add", data=data).status_code == 303
    assert path.with_suffix(".log.1").is_file() and events(path)[0]["result"] == "saved"
    path.unlink()
    path.mkdir()
    error = client.get("/edit/999")
    fallback = json.loads(capsys.readouterr().err)
    assert fallback["fallback"] and error.status_code == 404
    db.path.rename(db.path.with_suffix(".offline"))
    failed = client.get("/")
    assert json.loads(capsys.readouterr().err)["reference"] in failed.text
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stderr", None)
        assert "Κωδικός αναφοράς" not in client.get("/").text
        db.path.with_suffix(".offline").rename(db.path)
        assert client.post("/add", data=data).status_code == 303
    assert len(rows(db)) == 2
