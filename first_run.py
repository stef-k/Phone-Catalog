"""First launch setup for a completely fresh installation."""
import getpass
import os
import sqlite3
import sys
import tempfile
import warnings
from contextlib import closing
from pathlib import Path

CONFIG_FILES = (
    "katalogos.sqlite", "katalogos.sqlite-wal", "katalogos.sqlite-shm",
    "katalogos.sqlite-journal", "password.txt", "server.txt",
    "diadromi_basis_dedomenon.txt",
)
CONFIG_ENV = ("KATALOGOS_DB_PATH", "KATALOGOS_ADMIN_PASSWORD", "KATALOGOS_HOST",
              "KATALOGOS_PORT", "KATALOGOS_SECRET_KEY")


def localized(english, greek):
    """Use bilingual prompts when the console encoding supports Greek."""
    message = f"{english} / {greek}"
    try:
        for stream in (sys.stdout, sys.stderr):
            encoding = getattr(stream, "encoding", None)
            if encoding:
                message.encode(encoding)
    except UnicodeEncodeError:
        return english
    return message


def fresh_install(root):
    # Any existing configuration or database, including a dangling symlink or
    # a leftover SQLite journal, belongs to an existing installation.
    return not any(os.path.lexists(root / name) for name in CONFIG_FILES) and not any(
        name in os.environ for name in CONFIG_ENV
    )


def initialize(root, *, read_password=getpass.getpass, confirm=input):
    """Create only a new local catalog; never replace any existing file."""
    root = Path(root)
    if os.path.lexists(root / ".catalog-setup.lock"):
        raise RuntimeError("Setup already running or interrupted. Inspect the installation folder.")
    if not fresh_install(root):
        return False

    lock = root / ".catalog-setup.lock"
    lock.mkdir()  # exclusive: prevents two processes from initializing together
    created = []
    try:
        # Recheck after taking ownership, before reading or writing any settings.
        if not fresh_install(root):
            return False
        schema = (root / "schema.sql").read_text(encoding="utf-8")
        print(localized("First launch", "Πρώτη εκκίνηση"))
        print(localized("An empty catalog will be created for use on this PC only.",
                        "Θα δημιουργηθεί κενός κατάλογος για χρήση μόνο στον υπολογιστή αυτό."))
        if confirm(localized("Create a new catalog?", "Δημιουργία νέου καταλόγου;") + " [y/N]: ").strip().lower() not in ("y", "yes", "ν", "ναι"):
            raise RuntimeError("Setup cancelled. No catalog was created.")

        while True:
            password = read_password(localized("Administrator password (12+ characters)", "Κωδικός διαχειριστή (12+ χαρακτήρες)") + ": ")
            if len(password) < 12 or password != password.strip() or "\r" in password or "\n" in password:
                print("Use at least 12 characters with no leading or trailing whitespace.")
                continue
            if password != read_password(localized("Repeat password", "Επανάληψη κωδικού") + ": "):
                print(localized("Passwords do not match.", "Οι κωδικοί δεν ταιριάζουν."))
                continue
            break

        def write_new(name, data):
            path = root / name
            # Exclusive create, never truncate or overwrite.
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            created.append(path)
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)

        # Build the database in a disposable directory first. No partial SQL
        # can become the live catalog if the schema fails.
        with tempfile.TemporaryDirectory(dir=root) as folder:
            db = Path(folder) / "new.sqlite"
            with closing(sqlite3.connect(db)) as conn:
                conn.executescript(schema)
                if conn.execute("SELECT COUNT(*) FROM katalogos").fetchone() != (0,):
                    raise RuntimeError("The starter schema did not create an empty catalog.")
            if not fresh_install(root):
                raise RuntimeError("Configuration appeared during setup; no existing files will be overwritten.")
            write_new("server.txt", b"HOST=127.0.0.1\nPORT=5003\n")
            write_new("password.txt", (password + "\n").encode("utf-8"))
            write_new("katalogos.sqlite", db.read_bytes())
        return True
    except BaseException:
        # Only files created by this invocation can be removed, and the
        # server has not started yet.
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
    finally:
        lock.rmdir()


def before_start(root, *, scheduled=False):
    """Require a local interactive console for creation; skip configured installs."""
    if os.path.lexists(Path(root) / ".catalog-setup.lock"):
        raise RuntimeError("Setup already running or interrupted. Inspect the installation folder.")
    if not fresh_install(root):
        if os.path.lexists(Path(root) / ".catalog-setup.lock"):
            raise RuntimeError("Setup already running or interrupted. Inspect the installation folder.")
        return
    if scheduled or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError("First launch requires an interactive run.cmd or Katalogos.exe. "
                           "Do not schedule the server until setup is complete.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            initialize(root)
        except getpass.GetPassWarning as exc:
            raise RuntimeError("Cannot securely read the password in this console.") from exc
    print(localized("Setup complete", "Η αρχική ρύθμιση ολοκληρώθηκε."))
