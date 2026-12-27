"""Public, complete Excel download from a single directory snapshot."""
from contextlib import suppress

from flask import render_template
from werkzeug.exceptions import HTTPException

from core.excel import ExcelExportError, to_xlsx_download
from core.helpers import download_file

from .directory import read_directory, sort_records
from .recovery import STORAGE, busy, report, standalone, with_reference

# Excel historically places the title before the phone, unlike the directory and CSV.
_COLUMNS = ("ID", "antapokritis", "pliris_titlos", "arithmos", "stratopedo", "paratirisis")


def _excel_row(record):
    key = record["ID"]
    return (str(key) if abs(key) >= 10**15 else key, *(record[name] for name in _COLUMNS[1:]))


def _failure(phase, error):
    level = "ERROR"
    if phase == "read" and isinstance(error, STORAGE):
        status = 503
        level = "WARNING" if busy(error) else "ERROR"
        message = ("Δεν ήταν δυνατή η ανάγνωση του καταλόγου. "
                   "Αν το πρόβλημα επιμένει, επικοινωνήστε με τον διαχειριστή.")
    elif phase == "workbook" and isinstance(error, ExcelExportError):
        status, level = 422, "WARNING"
        message = ("Κάποια τιμή δεν μπορεί να αποθηκευτεί στο Excel. Δεν δημιουργήθηκε αρχείο. "
                   "Κάθε κελί επιτρέπει έως 32.767 μονάδες UTF-16 και μόνο έγκυρους χαρακτήρες XML. "
                   "Ζητήστε από τον διαχειριστή να ελέγξει τα δεδομένα πριν δοκιμάσετε ξανά.")
    elif isinstance(error, OSError):
        status = 503
        message = "Η εξαγωγή δεν ολοκληρώθηκε. Δοκιμάστε ξανά αργότερα."
    else:
        status = 500
        message = "Η εξαγωγή απέτυχε. Επικοινωνήστε με τον διαχειριστή."
    report(level, phase, "failed", status, error)
    try:
        return render_template("export_error.html", message=with_reference(message), retry=status == 503), status
    except Exception:
        return standalone(status, guidance=message)


def export_excel():
    """Finish generation before handing ownership of the stream to Flask."""
    phase = "read"
    try:
        records = read_directory()
        phase = "sort"
        sort_records(records)
        phase = "workbook"
        result = to_xlsx_download(_COLUMNS, map(_excel_row, records), basename="katalogos",
                                  sheet_name="Katalogos", row_count=len(records))
        phase = "delivery"
        try:
            return download_file(*result)
        except Exception:
            with suppress(Exception):
                result[0].close()
            raise
    except HTTPException:
        # Keep conditional and range responses, including Content-Range on 416.
        raise
    except Exception as error:
        return _failure(phase, error)
