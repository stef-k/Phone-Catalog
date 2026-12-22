"""Run a packaged Windows catalog against a temporary synthetic database."""
import http.cookiejar
import io
from contextlib import closing
import os
import pathlib
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from openpyxl import load_workbook


def main():
    executable = pathlib.Path(sys.argv[1]).resolve()
    # A clean distribution must refuse unattended setup without writing any files.
    clean_env = {k: v for k, v in os.environ.items() if not k.startswith("KATALOGOS_")}
    first = subprocess.run([str(executable), "--scheduled"], cwd=executable.parent,
                           env=clean_env, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    assert first.returncode != 0 and b"First launch requires" in first.stderr
    for name in ("katalogos.sqlite", "password.txt", "server.txt", ".catalog-setup.lock"):
        assert not (executable.parent / name).exists(), name
    print("Packaged executable refuses unattended first-run setup without creating files.")
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder)
        db = root / "test.sqlite"
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("CREATE TABLE katalogos (ID INTEGER PRIMARY KEY, antapokritis TEXT, arithmos TEXT, pliris_titlos TEXT, stratopedo TEXT, paratirisis TEXT)")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, KATALOGOS_DB_PATH=str(db),
                   KATALOGOS_ADMIN_PASSWORD="smoke-test-only", KATALOGOS_HOST="127.0.0.1",
                   KATALOGOS_PORT=str(port))
        url = f"http://127.0.0.1:{port}"
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        def get(path):
            with opener.open(url + path, timeout=5) as r:
                return r.read()
        def token(page):
            match = re.search(rb'name="csrf_token"\s+value="([^"]+)"', page)
            assert match, "Missing CSRF token"
            return match.group(1).decode()
        def post(path, data):
            with opener.open(url + path, urllib.parse.urlencode(data).encode(), timeout=5) as r:
                return r.read()
        with (root / "process.log").open("w+b") as log:
            proc = subprocess.Popen([str(executable)], cwd=executable.parent, env=env, stdout=log, stderr=subprocess.STDOUT)
            try:
                for _ in range(80):
                    if proc.poll() is not None:
                        raise AssertionError("EXE exited during startup")
                    try:
                        get("/")
                        break
                    except OSError:
                        time.sleep(.25)
                else:
                    raise AssertionError("EXE did not become ready")
                post("/login", {"password": "smoke-test-only", "csrf_token": token(get("/login"))})
                record = {"antapokritis": "Synthetic", "arithmos": "0123", "pliris_titlos": "", "stratopedo": "", "paratirisis": "comment"}
                assert b"Synthetic" in post("/add", {**record, "csrf_token": token(get("/add"))})
                with closing(sqlite3.connect(db)) as conn, conn:
                    rowid = conn.execute("SELECT ID FROM katalogos").fetchone()[0]
                record["paratirisis"] = ""
                assert b"Synthetic" in post(f"/edit/{rowid}", {**record, "csrf_token": token(get(f"/edit/{rowid}"))})
                with closing(sqlite3.connect(db)) as conn, conn:
                    assert conn.execute("SELECT paratirisis FROM katalogos").fetchone() == ("",)
                ws = load_workbook(io.BytesIO(get("/export-to-excel"))).active
                assert ws.max_row == 2
                assert b"Synthetic" not in post(f"/delete/{rowid}", {"csrf_token": token(get("/"))})
                with closing(sqlite3.connect(db)) as conn, conn:
                    assert conn.execute("SELECT COUNT(*) FROM katalogos").fetchone() == (0,)
                print("Packaged executable CRUD and Excel export passed.")
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                log.seek(0)
                print(log.read().decode(errors="replace"))

if __name__ == "__main__":
    main()
