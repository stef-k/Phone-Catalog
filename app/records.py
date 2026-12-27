"""Catalog record identity, optimistic concurrency and atomic writes."""
from contextlib import contextmanager
import re

from flask import abort, request

from core.database import get_database
from core.helpers import record_snapshot


class MissingRecord(Exception):
    """The selected record no longer exists."""


class StaleRecord(Exception):
    """The stored values have changed since the administrator opened the page."""


class WriteFailure(Exception):
    """Carry the primary failure and whether commit or cleanup left the result uncertain."""

    def __init__(self, primary, uncertain):
        super().__init__()
        self.primary = primary
        self.uncertain = uncertain


def record_id(raw):
    """Parse only after authorization, before reading any contact."""
    if not re.fullmatch(r"-?[0-9]+", raw):
        abort(404)
    digits = raw.lstrip("-0") or "0"
    if len(digits) > 19:
        abort(404)
    key = int(digits) * (-1 if raw.startswith("-") else 1)
    if not -(2**63) <= key < 2**63:
        abort(404)
    return key


def submitted_snapshot():
    tokens = request.form.getlist("snapshot")
    if len(tokens) == 1 and re.fullmatch("[0-9a-f]{64}", tokens[0]):
        return tokens[0]
    return None


def fetch_record(connection, key, snapshot=None):
    """Read the exact raw tuple in snapshot order inside the caller's transaction."""
    row = connection.execute(
        "SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos WHERE ID = ?",
        (key,),
    ).fetchone()
    if row is None:
        raise MissingRecord
    if snapshot is not None and record_snapshot(tuple(row)) != snapshot:
        raise StaleRecord
    return tuple(row)


@contextmanager
def write_record():
    """Separate an aborted operation from failure leaving the starter transaction."""
    primary = None
    committing = False
    try:
        with get_database().write() as connection:
            try:
                yield connection
            except Exception as exc:
                primary = exc
                raise
            committing = True
    except (MissingRecord, StaleRecord):
        raise
    except Exception as exc:
        # A second failure during rollback or close must not replace the first.
        uncertain = committing or (primary is not None and exc is not primary)
        raise WriteFailure(primary or exc, uncertain) from exc


def line_endings(value):
    return value.replace("\r\n", "\n").replace("\r", "\n")


def display_value(value):
    """Browsers replace NUL in HTML and normalize line breaks. Keep originals on unchanged edits."""
    return line_endings(value or "").replace("\0", "\ufffd")


def save_record(key, snapshot, values):
    """Store the five fields in schema order and return only after commit."""
    with write_record() as conn:
        if key is None:
            result = conn.execute(
                "INSERT INTO katalogos (antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis) "
                "VALUES (?, ?, ?, ?, ?)", values,
            )
        else:
            row = fetch_record(conn, key, snapshot)
            fields = [old if display_value(old) == new else new for old, new in zip(row[1:], values, strict=True)]
            result = conn.execute(
                "UPDATE katalogos SET antapokritis=?, arithmos=?, pliris_titlos=?, stratopedo=?, paratirisis=? "
                "WHERE ID=?", (*fields, key),
            )
        if result.rowcount != 1:
            raise RuntimeError("Expected one affected record")


def delete_record(key, snapshot):
    """Check all six values before removing the selected row under the same write lock."""
    with write_record() as conn:
        fetch_record(conn, key, snapshot)
        result = conn.execute("DELETE FROM katalogos WHERE ID = ?", (key,))
        if result.rowcount != 1:
            raise RuntimeError("Expected one affected record")
