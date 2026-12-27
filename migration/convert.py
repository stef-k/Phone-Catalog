"""One-shot Windows Jet conversion. Keep all ODBC dependencies outside the server."""
from contextlib import chdir, closing, redirect_stdout, suppress
import io
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

DRIVER = "Microsoft Access Driver (*.mdb)"
INPUT = "katalogos.mdb"
OUTPUT = "katalogos.sqlite"
ROOT = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False):
    ROOT = ROOT.parent


class ConversionError(Exception):
    """Only operator-safe messages may be displayed."""


def check_files(folder):
    source = folder / INPUT
    if not source.is_file() or source.is_symlink() or source.stat().st_nlink != 1:
        raise ConversionError("Χρειάζεται κανονικό αντίγραφο katalogos.mdb χωρίς συνδέσμους.")
    if os.path.lexists(folder / OUTPUT):
        raise ConversionError("Υπάρχει ήδη αρχείο SQLite.")
    check_sidecars(folder)


def check_sidecars(folder):
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(folder / (OUTPUT + suffix)):
            raise ConversionError("Υπάρχει ήδη συνοδευτικό αρχείο SQLite.")


def snapshot(cursor):
    kinds = [row.table_type for row in cursor.tables() if row.table_name.casefold() == "katalogos"]
    if kinds != ["TABLE"]:
        raise ConversionError("Χρειάζεται ένας τοπικός πίνακας katalogos χωρίς σύνδεση ή ερώτημα.")
    records = {}
    for key, *fields in cursor.execute(
        "SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos"
    ):
        if type(key) is not int or key in records:
            raise ConversionError("Ελέγξτε ότι κάθε ID είναι μοναδικός ακέραιος χωρίς NULL.")
        if any(value is not None and type(value) is not str for value in fields):
            raise ConversionError("Τα υπόλοιπα πεδία πρέπει να είναι κείμενο ή NULL.")
        records[key] = tuple(fields)
    return records


def jet_directory(stage):
    """Keep both relative DBQ reads in the same folder, using its short alias if available."""
    if os.name != "nt":
        return stage
    from ctypes import create_unicode_buffer, windll

    # Legacy Jet may expand DBQ through the ANSI current directory. Never
    # resolve the alias back to the long path before entering the folder.
    buffer = create_unicode_buffer(32768)
    length = windll.kernel32.GetShortPathNameW(str(stage), buffer, len(buffer))
    return Path(buffer.value) if 0 < length < len(buffer) else stage


def read_access():
    try:
        import pyodbc

        # Release Jet file handles before the next connection and staging cleanup.
        pyodbc.pooling = False
        if DRIVER not in pyodbc.drivers():
            raise ImportError
    except (ImportError, OSError):
        raise ConversionError(f"Απαιτείται {DRIVER} (32-bit Jet). Δοκιμάστε συμβατό υπολογιστή.")
    operation = "άνοιγμα MDB"
    try:
        with closing(pyodbc.connect(f"DRIVER={{{DRIVER}}};DBQ={INPUT};")) as connection:
            operation = "ανάγνωση πίνακα"
            return snapshot(connection.cursor())
    except pyodbc.Error as exc:
        # Keep the standardized status only. Driver text can include private data.
        state = str(exc.args[0]) if exc.args else ""
        if state.isascii() and len(state) == 5 and state.isalnum():
            operation += f", SQLSTATE {state}"
        raise ConversionError(f"Αποτυχία Jet ({operation}). Ελέγξτε το MDB, τη διαδρομή και τον οδηγό 32-bit.")


def run_original():
    # The pinned 1.0.1 script owns both connections and uses relative filenames.
    # Run only the bundled bytes and close partial work if the script exits early.
    script = ROOT / "access_to_sqlite.py"
    scope = {}
    try:
        with redirect_stdout(io.StringIO()):
            exec(compile(script.read_bytes(), script.name, "exec"), scope)
    except BaseException:
        for name in ("sqlite_conn", "access_conn"):
            if name in scope:
                with suppress(Exception):
                    scope[name].close()
        raise


def normalized(sql):
    return " ".join(sql.strip().removesuffix(";").split())


def verify(connection, records):
    """Check the closed script output against migration 1 and every typed Jet value."""
    expected = (ROOT / "app/migrations/0001_catalog.sql").read_text(encoding="utf-8")
    schema = connection.execute(
        "SELECT type, name, sql FROM sqlite_schema WHERE NOT (type = 'table' AND name GLOB 'sqlite_stat[1-4]')"
    ).fetchall()
    if (len(schema) != 1 or schema[0][:2] != ("table", "katalogos")
            or normalized(schema[0][2]) != normalized(expected)
            or connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or connection.execute("PRAGMA application_id").fetchone()[0] != 0
            or connection.execute("PRAGMA user_version").fetchone()[0] != 0):
        raise ConversionError("Μη έγκυρη δομή ή ακεραιότητα SQLite.")
    count = 0
    for key, *fields in connection.execute("SELECT * FROM katalogos ORDER BY ID"):
        if type(key) is not int or records.get(key) != tuple(fields):
            raise ConversionError("Διαφορά στις εγγραφές μεταξύ MDB και SQLite.")
        count += 1
    if count != len(records):
        raise ConversionError("Διαφορά στο πλήθος εγγραφών μεταξύ MDB και SQLite.")


def convert(folder):
    check_files(folder)
    stage = Path(tempfile.mkdtemp(dir=folder, prefix="migration-"))
    try:
        shutil.copyfile(folder / INPUT, stage / INPUT)
        with chdir(jet_directory(stage)):
            records = read_access()
            run_original()
        output = stage / OUTPUT
        with closing(sqlite3.connect(output.as_uri() + "?mode=ro", uri=True)) as connection:
            verify(connection, records)
        check_sidecars(stage)
        check_files(folder)
        # On Windows rename is atomic on the same volume and refuses an existing file.
        if sys.platform != "win32":
            raise ConversionError("Απαιτούνται Windows.")
        output.rename(folder / OUTPUT)
        return len(records)
    finally:
        try:
            shutil.rmtree(stage)
        except OSError:
            print(f"Προσοχή! Ελέγξτε τον ιδιωτικό φάκελο για υπολείμματα: {stage}")


def main(folder):
    """Return a result only after publication or a safe recovery instruction."""
    try:
        count = convert(folder)
    except (Exception, KeyboardInterrupt) as exc:
        cause = "Η μετατροπή διακόπηκε. Ελέγξτε το MDB, τον ελεύθερο χώρο και τα δικαιώματα."
        if isinstance(exc, ConversionError):
            cause = str(exc)
        print(cause)
        print("Διατηρήστε τα αρχεία. Ελέγξτε τυχόν αποτέλεσμα πριν από νέα προσπάθεια σε νέο φάκελο.")
        return 2
    print(f"Επαληθεύτηκαν {count} εγγραφές: {folder / OUTPUT}")
    print("Κάντε εισαγωγή με --import-sqlite σε νέο ιδιωτικό κατάλογο και συγκρίνετε με την παλιά εφαρμογή.")
    return 0


def console_input():
    """Windows also reports the NUL device as a TTY. Require an actual console."""
    if not sys.stdin or not sys.stdin.isatty():
        return False
    if os.name != "nt":
        return True
    from ctypes import byref, c_ulong, c_void_p, windll
    import msvcrt

    handle = c_void_p(msvcrt.get_osfhandle(sys.stdin.fileno()))
    return bool(windll.kernel32.GetConsoleMode(handle, byref(c_ulong())))


if __name__ == "__main__":
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    program = sys.executable if getattr(sys, "frozen", False) else __file__
    result = main(Path(program).resolve().parent)
    if console_input():
        with suppress(EOFError, KeyboardInterrupt):
            input("Πατήστε Enter για κλείσιμο.")
    raise SystemExit(result)
