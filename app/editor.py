"""Administrator contact changes. Only authorized submissions reach these views."""
import sqlite3

from flask import flash, redirect, render_template, request, url_for

from core.config import ConfigError
from core.database import get_database
from core.helpers import record_snapshot
from core.security import roles_required

from .records import (
    MissingRecord, StaleRecord, WriteFailure, delete_record, display_value, fetch_record, line_endings,
    record_id, save_record, submitted_snapshot,
)

FIELDS = {
    "antapokritis": "ΑΝΤΑΠΟΚΡΙΤΗΣ",
    "arithmos": "ΑΡΙΘΜΟΣ",
    "pliris_titlos": "ΠΛΗΡΗΣ ΤΙΤΛΟΣ",
    "stratopedo": "ΣΤΡΑΤΟΠΕΔΟ",
    "paratirisis": "ΠΑΡΑΤΗΡΗΣΕΙΣ",
}
MISSING = "Η εγγραφή δεν υπάρχει πλέον."
STORAGE = (ConfigError, sqlite3.Error, OSError)


def _form(key, values, snapshot=None, *, status=200, error=None, invalid=()):
    title = "Εισαγωγή Νέας Εγγραφής" if key is None else "Ενημέρωση Εγγραφής"
    return render_template(
        "contact.html", submit=title, submit_once=True, fields=FIELDS, values=values,
        snapshot=snapshot, error=error, invalid=invalid, cancel=url_for("directory"),
    ), status


def _recovery(status, message, values=None, reopen=None):
    return render_template(
        "contact_recovery.html", message=message, fields=FIELDS, values=values, reopen=reopen,
    ), status


@roles_required("admin")
def add():
    if request.method == "POST":
        return _submit(None)
    return _form(None, dict.fromkeys(FIELDS, ""))


@roles_required("admin")
def edit(raw_id):
    key = record_id(raw_id)
    if request.method == "POST":
        return _submit(key)
    try:
        with get_database().read() as conn:
            row = fetch_record(conn, key)
    except MissingRecord:
        return _recovery(404, MISSING)
    except STORAGE:
        return _recovery(503, "Ο κατάλογος δεν είναι διαθέσιμος αυτή τη στιγμή. "
                         "Αν το πρόβλημα επιμένει, επικοινωνήστε με τον διαχειριστή.", reopen=key)
    return _form(key, dict(zip(FIELDS, map(display_value, row[1:]), strict=True)), record_snapshot(row))


def _submit(key):
    values = {name: line_endings(request.form.get(name, "")) for name in FIELDS}
    snapshot = None if key is None else submitted_snapshot()
    if key is not None and snapshot is None:
        return _recovery(400, "Δεν έγινε αποθήκευση. Ανοίξτε ξανά την εγγραφή.", values, key)
    invalid = [name for name in FIELDS if len(request.form.getlist(name)) != 1]
    if invalid:
        return _form(key, values, snapshot, status=400, invalid=invalid,
                     error="Η φόρμα είναι ελλιπής. Ελέγξτε τα πεδία και δοκιμάστε ξανά.")
    blank = [name for name in ("antapokritis", "arithmos") if not values[name].strip()]
    if blank:
        return _form(key, values, snapshot, status=400, invalid=blank,
                     error="Συμπληρώστε τον ανταποκριτή και τον αριθμό.")
    try:
        save_record(key, snapshot, tuple(values.values()))
    except MissingRecord:
        return _recovery(404, MISSING, values)
    except StaleRecord:
        return _recovery(409, "Η εγγραφή έχει αλλάξει. Δεν αποθηκεύτηκαν αλλαγές.", values, key)
    except WriteFailure as failure:
        return _failed_write(failure, key, values, snapshot)
    return _committed("Η εγγραφή ολοκληρώθηκε με επιτυχία." if key is None else
                      "Η εγγραφή ενημερώθηκε με επιτυχία.")


@roles_required("admin")
def delete(raw_id):
    key = record_id(raw_id)
    snapshot = submitted_snapshot()
    if snapshot is None:
        return _recovery(400, "Η εγγραφή δεν διαγράφηκε. Επιλέξτε την ξανά στον κατάλογο και επιβεβαιώστε.")
    try:
        delete_record(key, snapshot)
    except MissingRecord:
        return _notice(MISSING + " Ελέγξτε τον κατάλογο.", "error")
    except StaleRecord:
        return _recovery(409, "Η εγγραφή έχει αλλάξει. Δεν αποθηκεύτηκαν αλλαγές. "
                         "Επιλέξτε ξανά την εγγραφή στον κατάλογο και επιβεβαιώστε.")
    except WriteFailure as failure:
        return _failed_write(failure, key)
    return _committed("Η εγγραφή διαγράφηκε με επιτυχία.")


def _failed_write(failure, key, values=None, snapshot=None):
    storage = isinstance(failure.primary, STORAGE)
    if failure.uncertain:
        return _recovery(503 if storage else 500, "Δεν μπορέσαμε να επιβεβαιώσουμε την αλλαγή. "
                         "Ελέγξτε τον κατάλογο πριν δοκιμάσετε ξανά. Αν δεν είστε βέβαιοι, "
                         "επικοινωνήστε με τον διαχειριστή.", values)
    if not storage:
        return _recovery(500, "Δεν αποθηκεύτηκαν αλλαγές. Επικοινωνήστε με τον διαχειριστή.", values)
    code = getattr(failure.primary, "sqlite_errorcode", 0)
    if code & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        advice = "Περιμένετε λίγο και δοκιμάστε ξανά."
    else:
        advice = "Επικοινωνήστε με τον διαχειριστή πριν δοκιμάσετε ξανά."
    if values is None:
        return _notice("Η εγγραφή δεν διαγράφηκε. " + advice +
                       " Επιλέξτε ξανά την εγγραφή και επιβεβαιώστε.", "error")
    return _form(key, values, snapshot, status=503,
                 error="Δεν έγινε αποθήκευση. Τα στοιχεία σας παραμένουν στη φόρμα. " + advice)


def _notice(message, category):
    response = redirect(url_for("directory"), code=303)
    flash(message, category)
    return response


def _committed(message):
    try:
        return _notice(message, "success")
    except Exception:
        return _recovery(500, "Η αλλαγή αποθηκεύτηκε. Ανοίξτε τον κατάλογο για έλεγχο.")
