"""One offline transaction for both legacy and converted SQLite catalogs."""
import sqlite3
import sys
from contextlib import closing
from itertools import zip_longest

from app import require_catalog_settings
from app.storage import check_installation, check_location, validate_schema
from core.config import ConfigError, load_settings
from core.console import announce
from core.database import Database

_COLUMNS = "ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis"
_SELECT = f"SELECT {_COLUMNS} FROM katalogos ORDER BY ID"
_INSERT = f"INSERT INTO katalogos ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?)"


def _check_local(path):
    if path.anchor.startswith(("//", "\\\\")) or path.is_symlink():
        raise ConfigError("Επιλέξτε τοπικές διαδρομές χωρίς συμβολικούς συνδέσμους.")
    if sys.platform == "win32":
        from ctypes import windll

        if windll.kernel32.GetDriveTypeW(path.anchor) == 4:  # DRIVE_REMOTE
            raise ConfigError("Μεταφέρετε τα αντίγραφα σε τοπικό δίσκο.")


def _destination(source, directory):
    _check_local(directory)
    _check_local(source)
    settings = load_settings(data_dir=directory)
    check_location(settings, None)
    require_catalog_settings(settings.values, settings.messages)
    check_installation(settings)
    db = Database(settings)
    if not db.marker.is_file() or not db.path.is_file():
        raise ConfigError("Ολοκληρώστε πρώτα την αρχική εγκατάσταση του νέου καταλόγου.")
    if not source.is_file() or source.samefile(db.path):
        raise ConfigError("Επιλέξτε ξεχωριστό αντίγραφο της παλιάς βάσης.")
    _check_local(source.resolve())
    _check_local(db.path.resolve())
    return db


def _records(snapshot):
    for row in snapshot.execute(_SELECT):
        if type(row[0]) is not int or any(value is not None and type(value) is not str for value in row[1:]):
            raise ConfigError("Ελέγξτε τους τύπους των πεδίων στο αρχικό αντίγραφο.")
        yield row


def _copy(snapshot, target, db):
    validate_schema(target, db)
    if target.execute("SELECT 1 FROM katalogos LIMIT 1").fetchone():
        raise ConfigError("Ο προορισμός περιέχει εγγραφές. Επιλέξτε νέο κενό κατάλογο.")
    target.executemany(_INSERT, _records(snapshot))
    count = 0
    # Compare every field and the length against the same source snapshot.
    for original, stored in zip_longest(snapshot.execute(_SELECT), target.execute(_SELECT)):
        if stored is None or original != tuple(stored):
            raise ConfigError("Απέτυχε η επαλήθευση των εγγραφών.")
        count += 1
    validate_schema(target, db)
    return count


def _transfer(source, db):
    uri = source.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as snapshot:
        snapshot.execute("BEGIN")
        if (snapshot.execute("PRAGMA application_id").fetchone()[0] != 0
                or snapshot.execute("PRAGMA user_version").fetchone()[0] != 0):
            raise ConfigError("Επιλέξτε παλιά βάση χωρίς αναγνωριστικό ή έκδοση.")
        validate_schema(snapshot, db)
        with db.write() as target:
            return _copy(snapshot, target, db)


def import_sqlite(source, directory):
    """Report success only after commit. Never retry a potentially completed import."""
    try:
        db = _destination(source, directory)
        count = _transfer(source, db)
        announce(f"Εισαγωγή εγγραφών: {count} — {db.path.resolve()}")
    except (ConfigError, OSError, sqlite3.Error, KeyboardInterrupt) as exc:
        cause = str(exc) if isinstance(exc, ConfigError) else getattr(exc, "sqlite_errorname", type(exc).__name__)
        announce(f"Αδυναμία επιβεβαίωσης εισαγωγής: {cause}\n"
                 "Σταματήστε τις εφαρμογές. Διατηρήστε τα αρχεία. Ελέγξτε τις εγγραφές στον προορισμό "
                 "πριν από επανάληψη και χρησιμοποιήστε πλήρες επαληθευμένο αντίγραφο.", error=True)
        return 2
    return 0
