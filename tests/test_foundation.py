"""Verify the shipped source entry point and the preserved 1.0.1 inputs."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import socket
import subprocess
import sys
import time
import tomllib
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from core.bootstrap import create_app
from core.config import ConfigError, example_text, load_settings
from core.database import Database
from core.security import set_password


ROOT = Path(__file__).resolve().parents[1]
APP_ID = "app-e0b86649bc47"


def test_original_migration_inputs():
    # The converter scripts may have Windows checkout line endings. SQLite must be byte-exact.
    originals = {
        "access_to_sqlite.py": "1199f577eb36c0272556d770a27d116c75d9be75311ef310963e624c9b48ab79",
        "sqlite_to_access.py": "fb235d7e3eae410e55c426873343036c7c6096a3028c6cbebd74c2561966cb45",
        "tests/fixtures/katalogos.sqlite": "bb43124f163df8c96f2ce914656bc79ed35b14ad45d95c5b74ca7facf1f5475d",
        "tests/fixtures/katalogos.sqlite-shm": "fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb",
        "tests/fixtures/katalogos.sqlite-wal": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    }
    for name, digest in originals.items():
        data = (ROOT / name).read_bytes()
        if name.endswith(".py"):
            data = data.replace(b"\r\n", b"\n")
        assert sha256(data).hexdigest() == digest, name


def test_catalog_identity(tmp_path):
    defaults = load_settings(root=ROOT, data_dir=tmp_path).defaults
    reference = (ROOT / "settings.example.toml").read_text(encoding="utf-8")
    assert reference == example_text(defaults, root=ROOT)
    assert defaults["app"]["id"] == tomllib.loads(reference)["app"]["id"] == APP_ID


def test_catalog_settings(tmp_path, monkeypatch):
    settings = load_settings(root=ROOT, data_dir=tmp_path)
    assert settings.values["app"]["locale"] == "el"
    assert settings.values["authentication"]["session_minutes"] == 20
    assert settings.values["logging"]["level"] == "INFO"
    monkeypatch.setenv("KATALOGOS_HOST", "0.0.0.0")
    (tmp_path / "settings.toml").write_text(
        '[authentication]\nsession_minutes = 35\nsecure_cookie = true\n[logging]\nlevel = "DEBUG"\n',
        encoding="utf-8",
    )
    settings = load_settings(root=ROOT, data_dir=tmp_path)
    set_password(settings, "Disposable password")
    Database(settings).prepare(create=True)
    app = create_app(settings)
    assert settings.values["server"]["host"] == "127.0.0.1"
    assert app.permanent_session_lifetime.total_seconds() == 35 * 60
    assert app.config["SESSION_COOKIE_SECURE"]
    assert app.test_client().get("/").status_code == 200
    settings.values["features"]["authentication"] = False
    with pytest.raises(ConfigError, match="features.authentication"):
        create_app(settings)


@pytest.mark.parametrize("override", [
    '[app]\nlocale = "en"', '[authentication]\nmode = "accounts"',
    '[authentication]\nrequire_login = true', '[features]\nauthentication = false',
    '[features]\nlogging = false', '[logging]\nlevel = "WARNING"',
    '[features]\ndatabase = true\nuploads = true',
    '[features]\ndatabase = false', '[database]\nconfirm_creation = false',
])
def test_bad_override_stops_before_setup(tmp_path, override):
    (tmp_path / "settings.toml").write_text(override, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-X", "utf8", ROOT / "main.py", "--set-password", "--data-dir", tmp_path],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
    )
    assert result.returncode == 2
    assert "settings.toml" in result.stderr.decode() and "Η εκκίνηση απέτυχε" in result.stderr.decode()
    assert list(tmp_path.iterdir()) == [tmp_path / "settings.toml"]


def test_incomplete_greek_resources(tmp_path):
    root = tmp_path / "resources"
    for name in ("app/defaults.toml", "core/defaults.toml", "app/migrations/0001_catalog.sql"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / name, root / name)
    locale = root / "app/locales/el.toml"
    locale.parent.mkdir()
    data = tmp_path / "data"
    with pytest.raises(ConfigError, match="el.toml"):
        load_settings(root=root, data_dir=data)
    locale.write_text('[error]\nstatus = "Σφάλμα {id}"', encoding="utf-8")
    with pytest.raises(ConfigError, match="error.status"):
        load_settings(root=root, data_dir=data)
    locale.write_text('[nav]\nmain = "Κύρια πλοήγηση"', encoding="utf-8")
    settings = load_settings(root=root, data_dir=data)
    set_password(settings, "Disposable password")
    with pytest.raises(ConfigError, match="el.toml"):
        create_app(settings)


def test_source_launch(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    (tmp_path / "settings.toml").write_text(f"[server]\nport = {port}\n", encoding="utf-8")
    settings = load_settings(root=ROOT, data_dir=tmp_path)
    set_password(settings, "Disposable password")
    Database(settings).prepare(create=True)
    args = [sys.executable, ROOT / "main.py", "--data-dir", tmp_path]
    subprocess.run([*args, "--check-config"], check=True, cwd=tmp_path, timeout=10)
    args.append("--no-browser")
    with subprocess.Popen(args, cwd=tmp_path) as server:
        try:
            for _ in range(100):
                assert server.poll() is None
                try:
                    with urlopen(url, timeout=2) as response:
                        page = response.read().decode()
                    break
                except HTTPError:
                    raise
                except OSError:
                    time.sleep(0.1)
            else:
                pytest.fail("Catalog did not start")
            assert (tmp_path / ".initialized").read_text().strip() == APP_ID
            assert "Τηλεφωνικός Κατάλογος" in page
            assert 'lang="el"' in page and 'href="/login">Είσοδος' in page
            for name in ("bootstrap.min.css", "bootstrap.bundle.min.js"):
                path = f"/_starter/{name}"
                assert path in page
                with urlopen(url + path, timeout=2) as asset:
                    assert asset.read() == (ROOT / "core/ui" / name).read_bytes()
            for path in ("/about", "/admin", "/index.html", "/tests/fixtures/katalogos.sqlite"):
                with pytest.raises(HTTPError) as error:
                    urlopen(url + path, timeout=2)
                assert error.value.code == 404
                assert "Η σελίδα δεν βρέθηκε" in error.value.read().decode()
        finally:
            if server.poll() is None:
                server.terminate()
