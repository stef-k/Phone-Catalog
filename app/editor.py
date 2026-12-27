"""Administrator contact changes. Only authorized submissions reach these views."""
from flask import flash, redirect, render_template, request, url_for

from core.helpers import record_snapshot
from core.security import roles_required

from .records import (
    MissingRecord, StaleRecord, WriteFailure, delete_record, display_value, fetch_record, line_endings,
    read_records, record_id, save_record, submitted_snapshot,
)
from .recovery import ABORTED, COMMITTED, STORAGE, UNKNOWN, busy, report, with_reference

FIELDS = {
    "antapokritis": "ΑΝΤΑΠΟΚΡΙΤΗΣ",
    "arithmos": "ΑΡΙΘΜΟΣ",
    "pliris_titlos": "ΠΛΗΡΗΣ ΤΙΤΛΟΣ",
    "stratopedo": "ΣΤΡΑΤΟΠΕΔΟ",
    "paratirisis": "ΠΑΡΑΤΗΡΗΣΕΙΣ",
}
MISSING = "Η εγγραφή δεν υπάρχει πλέον."


def _form(key, values, snapshot=None, *, status=200, error=None, invalid=()):
    title = "Εισαγωγή Νέας Εγγραφής" if key is None else "Ενημέρωση Εγγραφής"
    return render_template(
        "contact.html", submit=title, submit_once=True, fields=FIELDS, values=values,
        snapshot=snapshot, error=error, invalid=invalid, cancel=url_for("directory"),
    ), status


def _recovery(status, message, values=None, reopen=None):
    return render_template(
        "contact_recovery.html", message=with_reference(message) if status >= 500 else message,
        fields=FIELDS, values=values, reopen=reopen,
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
        with read_records() as conn:
            row = fetch_record(conn, key)
    except MissingRecord as error:
        report("INFO", "read", "missing", 404, error)
        return _recovery(404, MISSING)
    except STORAGE as error:
        report("WARNING" if busy(error) else "ERROR", "read", "failed", 503, error)
        return _recovery(503, "Ο κατάλογος δεν είναι διαθέσιμος αυτή τη στιγμή. "
                         "Αν το πρόβλημα επιμένει, επικοινωνήστε με τον διαχειριστή.", reopen=key)
    return _form(key, dict(zip(FIELDS, map(display_value, row[1:]), strict=True)), record_snapshot(row))


def _submit(key):
    values = {name: line_endings(request.form.get(name, "")) for name in FIELDS}
    request.catalog_draft = (FIELDS, values)
    snapshot = None if key is None else submitted_snapshot()
    if key is not None and snapshot is None:
        report("WARNING", "validation", "invalid_snapshot", 400)
        return _recovery(400, "Δεν έγινε αποθήκευση. Ανοίξτε ξανά την εγγραφή.", values, key)
    invalid = [name for name in FIELDS if len(request.form.getlist(name)) != 1]
    if invalid:
        report("INFO", "validation", "incomplete", 400)
        return _form(key, values, snapshot, status=400, invalid=invalid,
                     error="Η φόρμα είναι ελλιπής. Ελέγξτε τα πεδία και δοκιμάστε ξανά.")
    blank = [name for name in ("antapokritis", "arithmos") if not values[name].strip()]
    if blank:
        report("INFO", "validation", "blank", 400)
        return _form(key, values, snapshot, status=400, invalid=blank,
                     error="Συμπληρώστε τον ανταποκριτή και τον αριθμό.")
    try:
        save_record(key, snapshot, tuple(values.values()))
    except MissingRecord as error:
        report("INFO", "write", "missing", 404, error)
        return _recovery(404, MISSING, values)
    except StaleRecord as error:
        report("WARNING", "write", "conflict", 409, error)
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
        report("WARNING", "validation", "invalid_snapshot", 400)
        return _recovery(400, "Η εγγραφή δεν διαγράφηκε. Επιλέξτε την ξανά στον κατάλογο και επιβεβαιώστε.")
    try:
        delete_record(key, snapshot)
    except MissingRecord as error:
        report("INFO", "write", "missing", 303, error)
        return _notice(with_reference(MISSING + " Ελέγξτε τον κατάλογο."), "error")
    except StaleRecord as error:
        report("WARNING", "write", "conflict", 409, error)
        return _recovery(409, "Η εγγραφή έχει αλλάξει. Δεν αποθηκεύτηκαν αλλαγές. "
                         "Επιλέξτε ξανά την εγγραφή στον κατάλογο και επιβεβαιώστε.")
    except WriteFailure as failure:
        return _failed_write(failure, key)
    return _committed("Η εγγραφή διαγράφηκε με επιτυχία.")


def _failed_write(failure, key, values=None, snapshot=None):
    error = failure.primary
    storage = isinstance(error, STORAGE)
    if failure.uncertain:
        status = 503 if storage else 500
        report("ERROR", "write", "uncertain", status, error)
        return _recovery(status, UNKNOWN + " Αν δεν είστε βέβαιοι, επικοινωνήστε με τον διαχειριστή.", values)
    if not storage:
        report("ERROR", "write", "failed", 500, error)
        return _recovery(500, ABORTED + " Επικοινωνήστε με τον διαχειριστή.", values)
    report("WARNING" if busy(error) else "ERROR", "write", "failed", 303 if values is None else 503, error)
    if busy(error):
        advice = "Περιμένετε λίγο και δοκιμάστε ξανά."
    else:
        advice = "Επικοινωνήστε με τον διαχειριστή πριν δοκιμάσετε ξανά."
    if values is None:
        message = "Η εγγραφή δεν διαγράφηκε. " + advice + " Επιλέξτε ξανά την εγγραφή και επιβεβαιώστε."
        return _notice(with_reference(message), "error")
    message = "Δεν έγινε αποθήκευση. Τα στοιχεία σας παραμένουν στη φόρμα. " + advice
    return _form(key, values, snapshot, status=503, error=with_reference(message))


def _notice(message, category):
    response = redirect(url_for("directory"), code=303)
    flash(message, category)
    return response


def _committed(message):
    try:
        response = _notice(message, "success")
    except Exception as error:
        report("ERROR", "response", "failed", 500, error)
        return _recovery(500, COMMITTED)
    report("INFO", "write", "saved", 303)
    return response
