"""One private report and one safe response per catalog request."""
from functools import wraps
from html import escape
import re
import sqlite3

from flask import render_template, request
from werkzeug.exceptions import HTTPException

from core.config import ConfigError
from core.helpers import get_logger, starter_text

STORAGE = (ConfigError, sqlite3.Error, OSError)
COMMITTED = "Η αλλαγή αποθηκεύτηκε. Ανοίξτε τον κατάλογο για έλεγχο."
UNKNOWN = "Δεν μπορέσαμε να επιβεβαιώσουμε την αλλαγή. Ελέγξτε τον κατάλογο πριν δοκιμάσετε ξανά."
ABORTED = "Δεν αποθηκεύτηκαν αλλαγές."
CHECK = "Ελέγξτε τον κατάλογο πριν επαναλάβετε κάποια αλλαγή."


def operation():
    """Routing failures such as 405 have no endpoint. Never log the raw URL."""
    if request.endpoint:
        return {"directory": "list", "add": "add", "edit": "edit", "delete": "delete"}.get(request.endpoint)
    if request.path in ("/", "/add"):
        return "list" if request.path == "/" else "add"
    match = re.fullmatch(r"/(edit|delete)/[^/]+", request.path)
    return match[1] if match else None


def busy(error):
    return getattr(error, "sqlite_errorcode", 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)


def report(level, phase, result, status, error=None):
    """Report before rendering failures, even if delivery returns no reference."""
    if hasattr(request, "catalog_reference"):
        return request.catalog_reference
    request.catalog_status = status
    try:
        request.catalog_reference = get_logger().event(
            level, operation(), phase, result, status=status, error=error,
            write_outcome=getattr(request, "catalog_write", "none"),
        )
    except Exception:
        request.catalog_reference = None
    return request.catalog_reference


def with_reference(message):
    reference = getattr(request, "catalog_reference", None)
    if reference:
        return f"{message} Κωδικός αναφοράς: {reference}"
    return message


def standalone(status):
    """No template, flash, database, submitted text or technical details."""
    outcome = getattr(request, "catalog_write", "none")
    guidance = {"committed": COMMITTED, "unknown": UNKNOWN, "rolled_back": ABORTED}.get(outcome, CHECK)
    if request.method == "POST" and outcome == "none":
        guidance = ABORTED
    retry = ""
    if request.method in ("GET", "HEAD") and request.endpoint in ("add", "edit"):
        retry = f'<a href="{escape(request.path)}">Φορτώστε ξανά τη φόρμα</a>'
    return (
        '<!doctype html><html lang="el"><meta charset="utf-8"><title>Σφάλμα</title>'
        f'<p role="alert" tabindex="-1" autofocus>Η σελίδα δεν είναι διαθέσιμη. '
        f'{escape(with_reference(guidance))}</p>{retry} '
        '<a href="/">Επιστροφή στον κατάλογο</a></html>', status
    )


def protected(view):
    """Keep normal Flask HTTP dispatch. Contain unexpected catalog failures here."""
    @wraps(view)
    def boundary(*args, **kwargs):
        try:
            response = view(*args, **kwargs)
        except HTTPException:
            raise
        except Exception as error:
            report("ERROR", "render", "failed", 500, error)
            status = request.catalog_status
            return standalone(status if 400 <= status < 500 else 500)
        if getattr(response, "status_code", None) == 302:
            report("INFO", "access", "login_redirect", 302)
        return response

    return boundary


def http_error(error):
    """Cover routing and pre-view rejection without changing unrelated starter pages."""
    if not operation():
        return error
    status = error.code
    reason = {400: "unreadable", 403: "denied", 404: "invalid_id", 405: "method", 413: "oversized"}[status]
    if status == 400 and error.description == starter_text("auth.csrf"):
        reason = "csrf"
    report("INFO" if status in (404, 405) else "WARNING", "request", reason, status, error)
    response = error.get_response(request.environ)
    try:
        message = starter_text(f"error.message_{status}")
        if reason == "unreadable":
            message = "Η υποβολή δεν διαβάστηκε. " + message
        if status == 413:
            message += " Ανοίξτε ξανά τη φόρμα και μειώστε το μέγεθος."
        if status == 403:
            message += " Συνδεθείτε και ανοίξτε ξανά τη φόρμα."
        body = render_template("contact_recovery.html", message=message, reopen=None, login=status in (400, 403))
    except Exception:
        body, _ = standalone(status)
    response.set_data(body)
    return response
