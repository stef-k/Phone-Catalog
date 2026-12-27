"""Capture only guest response bodies from the two Windows packages on loopback."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import sqlite3
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from check_hosted import extract
from check_package import PASSWORD, ROOT, serve
from core.config import load_settings
from core.database import Database
from core.security import set_password

LEGACY_SHA = "b73bc8481181859782fd340308e5acb4b0406aefcec77717a154b3f13e120ca1"
FIXTURE = (
    ("Άγγελος", "001-23", "Θεσσαλονίκη", "Αθήνα", "Νύχτα"),
    ("Μαΐου", "+30 210", "Κέντρο", "Πάτρα", None),
    ("Office", "001-24", "ΘΕΣΣΑΛΟΝΙΚΗ", "Βόλος", ""),
)


def prepare(folder, port, legacy):
    rows = [(key, *FIXTURE[(key - 1) % 3]) for key in range(5000, 0, -1)]
    insert = "INSERT INTO katalogos VALUES (?, ?, ?, ?, ?, ?)"
    if legacy:
        path = folder / "test.sqlite"
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript((ROOT / "app/migrations/0001_catalog.sql").read_text(encoding="utf-8"))
            db.executemany(insert, rows)
        return dict(os.environ, KATALOGOS_DB_PATH=str(path), KATALOGOS_ADMIN_PASSWORD=PASSWORD,
                    KATALOGOS_HOST="127.0.0.1", KATALOGOS_PORT=str(port))

    data = folder / "data"
    data.mkdir()
    (data / "settings.toml").write_text(f"[server]\nport = {port}\n", encoding="utf-8")
    settings = load_settings(data_dir=data)
    set_password(settings, PASSWORD)
    database = Database(settings)
    database.prepare(create=True)
    with database.write() as db:
        db.executemany(insert, rows)
    return None


def capture(browser, url, target, legacy):
    page = browser.new_page(viewport={"width": 1280, "height": 800}, color_scheme="light")
    urls = set()
    page.on("request", lambda request: urls.add(request.url))
    page.goto(url, wait_until="networkidle")
    page.wait_for_selector("#searchInput" if legacy else "#search:enabled")
    assert page.locator("tbody tr").count() == 5000 and not page.locator("form").count()
    # Headless browsers may skip the favicon. Include all link targets alongside module imports.
    urls.update(page.locator("link[href]").evaluate_all("links => links.map(el => el.href)"))
    page.close()
    if not legacy:
        for name in ("feedback.js", "dialogs.js", "table-search.js"):
            assert url + "_starter/" + name in urls
    for resource in sorted(urls):
        assert resource.startswith(url)
        name = resource[len(url):] or "index.html"
        assert name == "index.html" or name.startswith(("static/", "_starter/"))
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(resource, timeout=15) as response:
            assert response.status == 200 and response.url == resource
            path.write_bytes(response.read())


def test_capture_search(tmp_path):
    output = Path(os.environ["RUNNER_TEMP"]) / "search-captures"
    output.mkdir()
    metadata = {key: os.environ[key] for key in (
        "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "CANDIDATE_ARTIFACT_ID", "CANDIDATE_SHA256",
    )}
    metadata["legacy_sha256"] = LEGACY_SHA
    archives = {"legacy": (ROOT / "legacy", LEGACY_SHA), "current": (ROOT / "release", metadata["CANDIDATE_SHA256"])}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, (directory, digest) in archives.items():
            archive = directory / "Katalogos.zip"
            assert sha256(archive.read_bytes()).hexdigest() == digest
            folder = extract(archive, tmp_path / name)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            url = f"http://127.0.0.1:{port}/"
            env = prepare(folder, port, name == "legacy")
            with serve(folder, url, env=env):
                capture(browser, url, output / name, name == "legacy")
        browser.close()
    metadata["files"] = {p.relative_to(output).as_posix(): sha256(p.read_bytes()).hexdigest()
                         for p in sorted(output.rglob("*")) if p.is_file()}
    (output / "manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
