"""Rehearse the downloaded Windows artifact on disposable loopback installations."""
from contextlib import closing
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import time
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener
from zipfile import ZipFile

from check_package import PASSWORD, rows, serve
from core.config import load_settings
from core.database import Database
from core.security import set_password
from scripts.package import ROOT, validate_package


def extract(archive, target):
    with ZipFile(archive) as bundle:
        bundle.extractall(target)
    return target / "Katalogos"


def import_legacy(folder, port):
    # Copy the stopped 1.0.1 fixture with sidecars, never open the original files.
    staging = shutil.copytree(ROOT / "tests/fixtures", folder.parent / "Παλιός κατάλογος")
    source = staging / "katalogos.sqlite"
    data = folder / "data"
    data.mkdir()
    (data / "settings.toml").write_text(f"[server]\nport = {port}\nopen_browser = true\n", encoding="utf-8")
    settings = load_settings(data_dir=data)
    set_password(settings, PASSWORD)
    Database(settings).prepare(create=True)
    subprocess.run([folder / "Katalogos.exe", "--import-sqlite", source, "--data-dir", data],
                   check=True, cwd=staging, stdin=subprocess.DEVNULL, timeout=30)
    expected = rows(source)
    assert expected and rows(data / "katalogos.sqlite") == expected
    return expected


def check_directory(url, expected):
    client = build_opener(HTTPCookieProcessor())
    with client.open(url + "login", timeout=5) as response:
        token = re.search(r'name="_csrf" value="([^"]+)"', response.read().decode())[1]
    form = urlencode({"_csrf": token, "password": PASSWORD}).encode()
    with client.open(url + "login", form, timeout=5) as response:
        page = response.read().decode()
        assert 'action="/logout"' in page
        ids = re.findall(r'data-record-id="(-?\d+)"', page)
        assert sorted(map(int, ids)) == [row[0] for row in expected]
    with client.open(url + "export-to-excel", timeout=15) as response:
        assert response.status == 200 and response.read(2) == b"PK"


def check_launcher(folder, url, expected, launcher):
    # Use an observable browser command on headless runners, not a desktop application.
    command = f'cmd.exe /d /s /c ""{folder / launcher}""'
    desktop = launcher == "run.cmd"
    ready = f"Serving at {url}".encode()
    marker = f"LAUNCH {url}".encode() if desktop else ready
    env = dict(os.environ, BROWSER="cmd.exe /d /c echo LAUNCH %s")
    output = folder.parent / f"{launcher}.txt"
    with output.open("wb") as stream:
        process = subprocess.Popen(command, cwd=folder.parent, env=env, stdin=subprocess.DEVNULL,
                                   stdout=stream, stderr=subprocess.STDOUT)
        try:
            until = time.monotonic() + 30
            while process.poll() is None and time.monotonic() < until:
                if marker in output.read_bytes():
                    break
                time.sleep(0.2)
            else:
                raise RuntimeError(f"{launcher} failed (exit {process.poll()})")
            check_directory(url, expected)
        finally:
            if process.poll() is None:
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], check=True, timeout=15)
            process.wait(timeout=10)
    log = output.read_bytes()
    if desktop:
        assert log.count(b"LAUNCH ") == 1 and log.index(ready) < log.index(marker)
    else:
        assert b"LAUNCH " not in log


def backup(folder):
    backups = folder / "data/backups"
    before = set(backups.glob("*.sqlite"))
    subprocess.run([folder / "Katalogos.exe", "--backup", "--non-interactive"], check=True,
                   cwd=folder.parent, stdin=subprocess.DEVNULL, timeout=30)
    snapshot, = set(backups.glob("*.sqlite")) - before
    return snapshot


def restore(folder, target, snapshot, url, expected):
    data = target / "data"
    data.mkdir()
    for name in ("settings.toml", "auth.json", ".initialized", ".auth-initialized", ".database-initialized"):
        source = folder / "data" / name
        copied = shutil.copyfile(source, data / name)
        assert copied.read_bytes() == source.read_bytes()
    restored = shutil.copyfile(snapshot, data / "katalogos.sqlite")
    with closing(sqlite3.connect(restored.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert rows(restored) == expected
    with serve(target, url):
        check_directory(url, expected)


def test_hosted_rehearsal(tmp_path):
    archive = ROOT / "release/Katalogos.zip"
    digest = validate_package(archive)
    assert digest == os.environ["CANDIDATE_SHA256"]
    assert (archive.parent / "SHA256SUMS").read_bytes() == f"{digest}  Katalogos.zip\n".encode()
    folder = extract(archive, tmp_path / "Αρχική εγκατάσταση")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/"
    expected = import_legacy(folder, port)
    snapshot = backup(folder)
    for launcher in ("run.cmd", "run-scheduled.cmd"):
        check_launcher(folder, url, expected, launcher)
    subprocess.run(["pwsh", "-NoProfile", "-File", ROOT / "tests/check_scheduler.ps1",
                    "-Folder", folder, "-Port", str(port), "-RecordId", str(expected[0][0])], check=True, timeout=240)
    restore(folder, extract(archive, tmp_path / "Δοκιμή επαναφοράς"), snapshot, url, expected)

    # A row added after rehearsal must survive the final transfer and rollback.
    change = (expected[-1][0] + 1, "Τελική αλλαγή", "00034", "", None, "A\r\nB")
    with Database(load_settings(data_dir=folder / "data")).write() as db:
        db.execute("INSERT INTO katalogos VALUES (?,?,?,?,?,?)", change)
    expected.append(change)
    restore(folder, extract(archive, tmp_path / "Τελική μετάβαση"), backup(folder), url, expected)
    with serve(folder, url):
        check_directory(url, expected)
    assert rows(folder / "data/katalogos.sqlite") == expected
