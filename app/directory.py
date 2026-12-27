"""Read the complete directory in a stable order shared with exports."""
import unicodedata

from flask import get_flashed_messages, render_template, request

from core.helpers import record_snapshot

from .records import display_value, read_records
from .recovery import STORAGE, busy, report, with_reference


def _short_name_key(record):
    name = (record["antapokritis"] or "").strip().lower()
    decomposed = unicodedata.normalize("NFD", name)
    key = "".join(c for c in decomposed if not "\u0300" <= c <= "\u036f").replace("ς", "σ")
    if not key:
        return 2, key, record["ID"]
    return (0 if "α" <= key[0] <= "ω" else 1), key, record["ID"]


def read_directory():
    """Release the full snapshot before sorting or producing a download."""
    with read_records() as conn:
        return conn.execute(
            "SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos"
        ).fetchall()


def sort_records(records):
    """Order raw records by Greek-first short name and signed numeric ID."""
    records.sort(key=_short_name_key)


def _directory_value(value):
    """Use the same visible text for search cells and delete confirmation."""
    return display_value(value) or "Δ/Υ"


def directory():
    """Render for GET and HEAD so both detect storage and presentation failures."""
    try:
        records = read_directory()
        sort_records(records)
    except STORAGE as error:
        report("WARNING" if busy(error) else "ERROR", "read", "failed", 503, error)
        message = with_reference("Ο κατάλογος δεν είναι διαθέσιμος αυτή τη στιγμή.")
        return render_template("directory.html", unavailable=message), 503

    notices = get_flashed_messages(with_categories=True)
    dismissible = request.method == "GET" and bool(notices) and all(category == "success" for category, _ in notices)
    return render_template("directory.html", records=records, record_snapshot=record_snapshot,
                           directory_value=_directory_value, starter_flash_dismissible=dismissible)
