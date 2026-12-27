"""Read the complete directory in a stable order shared with exports."""
import sqlite3
import unicodedata

from flask import get_flashed_messages, render_template, request

from core.config import ConfigError
from core.database import get_database
from core.helpers import record_snapshot


def _short_name_key(record):
    name = (record["antapokritis"] or "").strip().lower()
    decomposed = unicodedata.normalize("NFD", name)
    key = "".join(c for c in decomposed if not "\u0300" <= c <= "\u036f").replace("ς", "σ")
    if not key:
        return 2, key, record["ID"]
    return (0 if "α" <= key[0] <= "ω" else 1), key, record["ID"]


def ordered_records():
    """Return original field values in Greek-first order with signed ID as tie-breaker."""
    with get_database().read() as conn:
        records = conn.execute(
            "SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos"
        ).fetchall()
    return sorted(records, key=_short_name_key)


def directory():
    """Check storage on HEAD as well, without consuming pending notices."""
    try:
        records = ordered_records()
    except (sqlite3.Error, ConfigError, OSError):
        if request.method == "HEAD":
            return "", 503
        return render_template("directory.html", unavailable=True), 503

    if request.method == "HEAD":
        return "", 200
    notices = get_flashed_messages(with_categories=True)
    dismissible = bool(notices) and all(category == "success" for category, _ in notices)
    return render_template("directory.html", records=records, record_snapshot=record_snapshot,
                           starter_flash_dismissible=dismissible)
