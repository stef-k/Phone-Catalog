"""Verify the shipped source entry point and the preserved 1.0.1 inputs."""
from hashlib import sha256
from pathlib import Path
import socket
import subprocess
import sys
import time
import tomllib
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from core.config import example_text, load_settings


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


def test_source_launch(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    (tmp_path / "settings.toml").write_text(f"[server]\nport = {port}\n", encoding="utf-8")
    args = [sys.executable, ROOT / "main.py", "--data-dir", tmp_path, "--no-browser"]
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
            for name in ("bootstrap.min.css", "bootstrap.bundle.min.js"):
                path = f"/_starter/{name}"
                assert path in page
                with urlopen(url + path, timeout=2) as asset:
                    assert asset.read() == (ROOT / "core/ui" / name).read_bytes()
            for path in ("/about", "/admin", "/index.html", "/tests/fixtures/katalogos.sqlite"):
                with pytest.raises(HTTPError) as error:
                    urlopen(url + path, timeout=2)
                assert error.value.code == 404
        finally:
            if server.poll() is None:
                server.terminate()
