"""Run explicitly after building the Windows ZIP. Exercise only extracted programs."""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

from core.config import load_settings
from core.database import Database
from core.security import set_password
from jet_fixture import ROWS
from scripts.package import ROOT, validate_package


PASSWORD = "Disposable catalog password"


def rows(path):
    assert path.is_file()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("SELECT * FROM katalogos ORDER BY ID").fetchall()


def convert_and_import(folder, data, fixture_dir):
    jet = os.environ["JET_PYTHON"]
    migration = folder / "migration"
    subprocess.run([jet, "-c", "import sys; from pathlib import Path; from scripts.build_converter import verify; "
                    "verify(Path(sys.argv[1]))", migration], cwd=ROOT, check=True, timeout=30)
    # ADOX needs the plain temporary path. Exercise both shipped programs under the Greek path.
    subprocess.run([jet, ROOT / "tests/jet_fixture.py", fixture_dir], cwd=fixture_dir, check=True, timeout=60)
    shutil.copyfile(fixture_dir / "ready.mdb", migration / "katalogos.mdb")
    work = folder.parent
    subprocess.run([migration / "AccessMigration.exe"], cwd=work, stdin=subprocess.DEVNULL,
                   check=True, timeout=60)
    source = migration / "katalogos.sqlite"
    assert rows(source) == ROWS
    subprocess.run([folder / "Katalogos.exe", "--import-sqlite", source, "--data-dir", data],
                   cwd=work, stdin=subprocess.DEVNULL, check=True, timeout=30)
    assert rows(data / "katalogos.sqlite") == ROWS


@contextmanager
def serve(folder, url, *, env=None):
    # Exercise the default data directory and start from outside the extracted tree.
    process = subprocess.Popen([folder / "Katalogos.exe", "--scheduled"], cwd=folder.parent, env=env,
                               stdin=subprocess.DEVNULL)
    try:
        until = time.monotonic() + 30
        while process.poll() is None and time.monotonic() < until:
            try:
                with urlopen(url, timeout=3) as response:
                    assert response.status == 200 and "Τηλεφωνικός Κατάλογος" in response.read().decode()
                break
            except URLError:
                time.sleep(0.2)
        else:
            raise RuntimeError(f"Packaged server failed to start (exit {process.poll()})")
        yield
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)


def add_and_edit(page, url):
    page.locator('a[href="/add"]').click()
    page.locator("#antapokritis").fill("   ")
    page.locator("#arithmos").fill("003")
    page.locator("#arithmos").press("Enter")
    assert "Συμπληρώστε" in page.locator("#form-error").inner_text()
    assert page.locator("#arithmos").input_value() == "003"
    page.locator("#antapokritis").fill("Δοκιμή")
    page.locator("#arithmos").press("Enter")
    page.wait_for_url(url)
    notice = page.locator("[role=status]")
    assert "Η εγγραφή ολοκληρώθηκε" in notice.inner_text()
    notice.get_by_role("button", name="Κλείσιμο").press("Enter")
    assert not notice.count() and page.evaluate("document.activeElement.id") == "main"

    page.locator('a[href="/edit/-1"]').click()
    assert page.locator("#paratirisis").input_value() == "A\nB"
    other = page.context.new_page()
    other.goto(url + "edit/-1")
    other.locator("#arithmos").fill("001-3")
    other.locator("#arithmos").press("Enter")
    other.wait_for_url(url)
    other.close()
    page.locator("#arithmos").fill("stale")
    with page.expect_response(url + "edit/-1") as conflict:
        page.locator("#arithmos").press("Enter")
    assert conflict.value.status == 409
    assert "Η εγγραφή έχει αλλάξει" in page.locator("[role=alert]").inner_text()
    assert page.locator("#arithmos[readonly]").input_value() == "stale"
    page.goto(url)


def inspect_conversion(page, url, database):
    """Compare the Jet fixture in both themes before permitting any writes."""
    controls = ("antapokritis", "arithmos", "pliris_titlos", "stratopedo", "paratirisis")
    for theme in ("light", "dark"):
        page.locator("#theme").select_option(theme)
        for key, *fields in ROWS:
            page.locator(f'a[href="/edit/{key}"]').click()
            page.wait_for_url(url + f"edit/{key}")
            assert page.locator("html").get_attribute("data-bs-theme") == theme
            for name, value in zip(controls, fields, strict=True):
                assert page.locator("#" + name).input_value() == (value or "").replace("\r\n", "\n")
            page.goto(url)
    assert rows(database) == ROWS


def check_offline_help(browser, folder):
    page = browser.new_page(offline=True, java_script_enabled=False)
    page.goto((folder / "Help.html").as_uri())
    assert "Τηλεφωνικός Κατάλογος" in page.locator("h1").first.inner_text()
    assert page.locator("a[href^='#']").evaluate_all(
        "links => links.every(a => document.getElementById(decodeURIComponent(a.hash.slice(1))))"
    )
    page.locator('header a[href="#en"]').click()
    assert "Phone Catalog" in page.locator("#en h1").inner_text()
    page.locator('#en a[href="#access-en"]').first.click()
    assert page.url.endswith("#access-en")
    assert "AccessMigration.exe" in page.locator("#access").inner_text()
    for label, heading in (
        ("Scheduler step 4", "Stop the scheduled task"),
        ("βήμα 4 του Χρονοπρογραμματιστή", "Διακοπή της προγραμματισμένης εργασίας"),
        ("backup and restore", "Back up and restore a 2.0 installation"),
        ("οδηγίες για αντίγραφα ασφαλείας και επαναφορά", "Αντίγραφο ασφαλείας και επαναφορά 2.0"),
    ):
        page.get_by_role("link", name=label, exact=True).click()
        assert page.locator(":target").inner_text() == heading
    page.close()


def browser_check(folder, url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        check_offline_help(browser, folder)
        page = browser.new_context().new_page()
        page.goto(url)
        assert page.locator("html").get_attribute("lang") == "el"
        for name in ("feedback.js", "dialogs.js"):
            response = page.request.get(url + "_starter/" + name)
            assert response.status == 200 and response.body() == (folder / "_internal/core/ui" / name).read_bytes()
        page.locator("#search").fill("angelos")
        assert page.locator("[data-search-row]:visible").get_attribute("data-record-id") == "0"
        assert not page.locator("[data-starter-confirm]").count()
        page.get_by_role("link", name=re.compile(r"^Ενημέρωση.*Άγγελος.*\+30 210")).click()
        page.wait_for_url(url + "login")
        page.locator("#password").fill(PASSWORD)
        page.locator("#password").press("Enter")
        page.wait_for_url(url)
        inspect_conversion(page, url, folder / "data/katalogos.sqlite")
        add_and_edit(page, url)

        page.locator("#search").fill("dokimi")
        target = page.locator("[data-search-row]:visible")
        assert target.get_attribute("data-record-id") == "24"
        target.get_by_role("button", name=re.compile(r"^Διαγραφή.*Δοκιμή.*003")).click()
        description = page.locator("#starter-confirm-description").inner_text()
        assert "Δοκιμή" in description and "003" in description
        with page.expect_navigation():
            page.locator("[data-confirm-accept]").click()
        assert "διαγράφηκε" in page.locator("[role=status]").inner_text()
        assert not page.locator('[data-record-id="24"]').count()
        # A stale link should focus the recovery summary only on the first visit.
        page.goto(url + "edit/24")
        summary = page.locator("#current-error")
        assert summary.evaluate("el => el === document.activeElement")
        page.locator('#main a[href="/"]').last.click()
        page.wait_for_url(url)
        page.go_back()
        # Give native autofocus a chance to run before checking history restoration.
        page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        assert summary.evaluate("el => el !== document.activeElement")
        page.goto(url)
        page.locator("#search").fill("no matches")
        no_matches = page.get_by_text("Δεν βρέθηκαν εγγραφές.", exact=True)
        assert no_matches.is_visible()
        with page.expect_download() as downloading:
            page.locator('a[href="/export-to-excel"]').click()
        download = downloading.value
        assert download.suggested_filename == "katalogos.xlsx"
        with download.path().open("rb") as file, closing(load_workbook(file)) as book:
            assert [r[0] for r in list(book.active.values)[1:]] == [0, -1, 23]
        page.locator("#search").press("Escape")
        assert no_matches.is_hidden() and page.locator("[data-search-row]:visible").count() == len(ROWS)
        page.locator('form[action="/logout"] button').click()
        page.wait_for_url(url + "login")
        page.goto(url)
        assert not page.locator("[data-starter-confirm]").count()
        browser.close()


def test_extracted_windows_package(tmp_path):
    archive = ROOT / "release/Katalogos.zip"
    digest = validate_package(archive)
    assert (archive.parent / "SHA256SUMS").read_bytes() == f"{digest}  Katalogos.zip\n".encode("ascii")
    work = tmp_path / "Έλεγχος πακέτου"
    with ZipFile(archive) as bundle:
        bundle.extractall(work)
    folder = work / "Katalogos"
    data = folder / "data"
    assert not data.exists()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}/"
    data.mkdir()
    (data / "settings.toml").write_text(f"[server]\nport = {port}\n", encoding="utf-8")
    settings = load_settings(data_dir=data)
    set_password(settings, PASSWORD)
    Database(settings).prepare(create=True)
    convert_and_import(folder, data, tmp_path)
    with serve(folder, url):
        browser_check(folder, url)
    expected = [(-1, "Νύχτα", "001-3", None, "", "A\r\nB"), *ROWS[1:]]
    assert rows(data / "katalogos.sqlite") == expected
    with serve(folder, url):
        subprocess.run([folder / "Katalogos.exe", "--backup", "--non-interactive"], cwd=work,
                       stdin=subprocess.DEVNULL, check=True, timeout=30)
    backup, = (data / "backups").glob("*.sqlite")
    assert rows(backup) == rows(data / "katalogos.sqlite") == expected
