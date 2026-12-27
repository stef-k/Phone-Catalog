"""Catalog installation checks around the starter's setup reservation."""
from core.config import ConfigError, SETUP_LOCK, read_utf8, setup_busy
from core.database import Database
from core.security import load_state

_SIDECARS = ("-wal", "-shm", "-journal")
_LEGACY = {"katalogos.sqlite", "password.txt", "server.txt", "diadromi_basis_dedomenon.txt",
           ".catalog-setup.lock", *("katalogos.sqlite" + suffix for suffix in _SIDECARS)}
_PREPARED = {"settings.toml", ".initialized", "auth.json", ".auth-initialized"}


def check_location(settings, program_dir):
    """Check all commands, including checks which never reserve setup."""
    directory = settings.data_dir
    lock = directory / SETUP_LOCK
    if lock.exists() or lock.is_symlink():
        raise setup_busy(directory)
    if program_dir and not (directory / ".database-initialized").exists():
        for name in _LEGACY:
            path = program_dir / name
            if path.exists() or path.is_symlink():
                raise ConfigError("Βρέθηκε παλιά εγκατάσταση. Χρησιμοποιήστε νέο φάκελο "
                                  "προγράμματος και ακολουθήστε τις οδηγίες μεταφοράς.")


def _require_file(path):
    if path.is_symlink() or not path.is_file():
        raise ConfigError(f"Λείπει ή δεν είναι κανονικό αρχείο: {path.name}")


def _check_database_files(database, names):
    directory = database.settings.data_dir
    _require_file(database.marker)
    _require_file(database.path)
    if read_utf8(database.marker).strip() != database.path.name:
        raise ConfigError("Επαναφέρετε το αρχικό database.filename στο settings.toml.")
    for name in names:
        if name.endswith(_SIDECARS):
            _require_file(directory / name)
            if name.rsplit("-", 1)[0] != database.path.name:
                raise ConfigError("Βρέθηκαν ξένα βοηθητικά αρχεία SQLite.")


def check_installation(settings, *, password_only=False):
    """Refuse partial installations before run, or inside a password-only reservation."""
    directory = settings.data_dir
    names = {p.name for p in directory.iterdir()} if directory.exists() else set()
    if password_only:
        names.discard(SETUP_LOCK)
    if not names:
        return
    _require_file(directory / "settings.toml")
    if names == {"settings.toml"}:
        return

    database = Database(settings)
    prepared = names - {"settings.example.toml"} == _PREPARED
    if prepared and "settings.example.toml" in names:
        _require_file(directory / "settings.example.toml")
    for name in (".initialized", ".auth-initialized"):
        _require_file(directory / name)
    # load_settings already checked the application identity when present.
    if read_utf8(directory / ".auth-initialized").strip() != "1":
        raise ConfigError("Μη έγκυρο αρχείο .auth-initialized.")
    if not prepared:
        _check_database_files(database, names)
    auth = directory / "auth.json"
    if auth.exists() or auth.is_symlink():
        _require_file(auth)
    if password_only and not prepared:
        # Only a complete managed installation permits recovery of missing/invalid credentials.
        database.check_existing(reserved=True)
        validate_managed(database)
    else:
        load_state(settings)


def _normalize(sql):
    return " ".join(sql.strip().removesuffix(";").split())


def validate_schema(connection, database):
    """Verify a managed or staged snapshot against the same first migration."""
    if [row[0] for row in connection.execute("PRAGMA integrity_check")] != ["ok"]:
        raise ConfigError("Αποτυχία ελέγχου ακεραιότητας της βάσης.")
    rows = connection.execute(
        "SELECT type, name, sql FROM sqlite_schema "
        "WHERE NOT (type = 'table' AND name GLOB 'sqlite_stat[1-4]')"
    ).fetchall()
    expected = read_utf8(database.migrations_dir / "0001_catalog.sql")
    if (len(rows) != 1 or rows[0][:2] != ("table", "katalogos")
            or _normalize(rows[0][2]) != _normalize(expected)):
        raise ConfigError("Μη υποστηριζόμενη δομή της βάσης καταλόγου.")


def validate_managed(database):
    """Check identity, current migration, integrity and schema in one read snapshot."""
    with database.read() as connection:
        validate_schema(connection, database)
