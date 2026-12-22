import io
import os
import signal
import secrets
import socket
import sqlite3
import sys
import time
import threading
import webbrowser
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from openpyxl import Workbook
from waitress import create_server, serve
from first_run import before_start


def runtime_dir() -> Path:
    # Writable folder where the exe lives (or project dir in dev)
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_dir() -> Path:
    # Where bundled templates/static live (onefile uses _MEIPASS)
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


RES = resource_dir()

app = Flask(
    __name__,
    template_folder=str(RES / "templates"),
    static_folder=str(RES / "static"),
)
app.secret_key = os.getenv("KATALOGOS_SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=20)


# SQLite Database Connection
@contextmanager
def get_connection():
    # A missing catalog is an error, not permission to create a replacement.
    path = Path(get_db_path()).expanduser().resolve()
    conn = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        with conn:
            yield conn
    finally:
        conn.close()


def get_stored_password():
    # Prefer env var so password isn't in any file you ship
    print("Retrieving admin password...")
    env_pw = os.getenv("KATALOGOS_ADMIN_PASSWORD")
    if env_pw:
        return env_pw.strip()

    pw_file = runtime_dir() / "password.txt"
    with pw_file.open("r", encoding="utf-8") as f:
        return f.read().strip()


def get_db_path():
    # Prefer env var so you can point to any db path without shipping a txt
    print("Retrieving database path...")
    env_db = os.getenv("KATALOGOS_DB_PATH")
    if env_db:
        return env_db.strip()

    # Otherwise read the config file next to the exe (if you distribute it)
    cfg = runtime_dir() / "diadromi_basis_dedomenon.txt"
    if cfg.exists():
        encodings = ["utf-8", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "latin-1"]
        for enc in encodings:
            try:
                with cfg.open("r", encoding=enc) as f:
                    for line in f:
                        line = line.strip()
                        if not line.startswith("#") and line.startswith(
                            "DATABASE_PATH="
                        ):
                            return line.split("=", 1)[1].strip()
            except UnicodeDecodeError:
                continue
            except Exception as e:
                print(f"Error reading file with encoding {enc}: {e}")
                break

    # Final fallback: expect katalogos.sqlite next to the exe
    return str((runtime_dir() / "katalogos.sqlite").resolve())


# set the session non permanent
@app.before_request
def make_session_non_permanent():
    session.permanent = False


@app.before_request
def enforce_timeout():
    timeout = 20 * 60  # 20 minutes in seconds
    now = time.time()
    last_activity = session.get("last_activity")
    if last_activity and (now - last_activity > timeout):
        session.clear()
        return redirect(url_for("login"))
    session["last_activity"] = now


def csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def protect_mutations():
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        supplied = request.form.get("csrf_token", "")
        if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
            abort(400, description="Μη έγκυρο ή ληγμένο αίτημα. Ανανεώστε τη σελίδα.")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            password = get_stored_password()
        except OSError:
            app.logger.exception("Unable to read administrator password configuration")
            return render_template("login.html", error="Δεν είναι διαθέσιμες οι ρυθμίσεις σύνδεσης."), 503
        if password and secrets.compare_digest(
            request.form.get("password", "").encode(), password.encode()
        ):
            session.clear()
            session.permanent = False
            session["logged_in"] = True
            session["last_activity"] = time.time()
            flash("Καλώς ήρθες διαχειριστή!", "success")
            return redirect(url_for("index"), code=303)
        return render_template("login.html", error="Λανθασμένος κωδικός."), 401
    return render_template("login.html")


@app.route("/")
def index():
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT ID, antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis FROM katalogos"
            )
            records = cursor.fetchall()
        return render_template("index.html", records=records)

    except sqlite3.Error:
        app.logger.exception("Unable to list records")
        flash("Αποτυχία πρόσβασης στη βάση δεδομένων του καταλόγου.", "error")
        return render_template("index.html", records=[]), 503


FIELDS = ("antapokritis", "pliris_titlos", "arithmos", "stratopedo", "paratirisis")


def read_record():
    values = {field: request.form.get(field, "") for field in FIELDS}
    if not all(field in request.form for field in FIELDS):
        return values, "Η φόρμα είναι ελλιπής. Ελέγξτε τα πεδία και δοκιμάστε ξανά."
    # Validation policy: both short name and phone number required.
    if not (values["antapokritis"].strip() and values["arithmos"].strip()):
        return values, "Συμπληρώστε τον ανταποκριτή και τον αριθμό."
    return values, None


def show_record_error(action, record, message, status, id=None):
    flash(message, "error")
    return render_template("form.html", action=action, record=record, id=id), status


@app.route("/add", methods=["GET", "POST"])
def add():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    if request.method == "GET":
        return render_template("form.html", action="Add", record=dict.fromkeys(FIELDS, ""))
    record, error = read_record()
    if error:
        return show_record_error("Add", record, error, 400)
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO katalogos (antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis) VALUES (?, ?, ?, ?, ?)",
                tuple(record[field] for field in FIELDS),
            )
        flash("Η εγγραφή ολοκληρώθηκε με επιτυχία.", "success")
        return redirect(url_for("index"), code=303)
    except sqlite3.Error:
        app.logger.exception("Unable to add record")
        return show_record_error("Add", record, "Αποτυχία αποθήκευσης. Τα δεδομένα σας διατηρήθηκαν στη φόρμα.", 503)


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    if request.method == "POST":
        record, error = read_record()
        if error:
            return show_record_error("Edit", record, error, 400, id)
        try:
            with get_connection() as conn:
                result = conn.execute(
                    "UPDATE katalogos SET antapokritis = ?, pliris_titlos = ?, arithmos = ?, stratopedo = ?, paratirisis = ? WHERE ID = ?",
                    (*[record[field] for field in FIELDS], id),
                )
                if result.rowcount == 0:
                    return show_record_error("Edit", record, "Η εγγραφή δεν υπάρχει πλέον. Δεν αποθηκεύτηκαν αλλαγές.", 404, id)
            flash("Η εγγραφή ενημερώθηκε με επιτυχία.", "success")
            return redirect(url_for("index"), code=303)
        except sqlite3.Error:
            app.logger.exception("Unable to update record")
            return show_record_error("Edit", record, "Αποτυχία αποθήκευσης. Τα δεδομένα σας διατηρήθηκαν στη φόρμα.", 503, id)
    try:
        with get_connection() as conn:
            record = conn.execute(
                "SELECT antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis FROM katalogos WHERE ID = ?",
                (id,),
            ).fetchone()
        if record is None:
            abort(404, description="Η εγγραφή δεν υπάρχει.")
        return render_template("form.html", action="Edit", record=record, id=id)
    except sqlite3.Error:
        app.logger.exception("Unable to read record")
        abort(503, description="Αποτυχία πρόσβασης στη βάση δεδομένων.")


@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    try:
        with get_connection() as conn:
            result = conn.execute("DELETE FROM katalogos WHERE ID = ?", (id,))
        if result.rowcount == 0:
            flash("Η εγγραφή δεν υπάρχει πλέον.", "error")
        else:
            flash("Η εγγραφή διαγράφηκε με επιτυχία.", "success")
    except sqlite3.Error:
        app.logger.exception("Unable to delete record")
        flash("Αποτυχία διαγραφής. Δοκιμάστε ξανά.", "error")
    return redirect(url_for("index"), code=303)


"""Export katalogos to Excel

Returns:
    Excel: An Excel file containing the contents of katalogos table.
"""


@app.route("/export-to-excel")
def export_to_excel():
    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "SELECT ID, antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis FROM katalogos"
            )
            rows = cursor.fetchall()
            column_names = [description[0] for description in cursor.description]
        wb = Workbook()
        ws = wb.active
        ws.title = "Katalogos"
        ws.append(column_names)
        for row in rows:
            ws.append(tuple(row))
            # Catalog text, including a phone number starting with =, is not a formula.
            for cell in ws[ws.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return send_file(
            output, as_attachment=True, download_name="katalogos.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except (sqlite3.Error, ValueError, OSError):
        app.logger.exception("Unable to export catalog")
        flash("Αποτυχία εξαγωγής σε Excel.", "error")
        return redirect(url_for("index"))


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Έχετε αποσυνδεθεί με επιτυχία.", "success")
    return redirect(url_for("index"), code=303)


def get_server_config():
    # Optional env overrides (handy for deployments)
    host = os.getenv("KATALOGOS_HOST")
    port = os.getenv("KATALOGOS_PORT")

    cfg = runtime_dir() / "server.txt"
    if cfg.exists():
        encodings = ["utf-8", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "latin-1"]
        for enc in encodings:
            try:
                with cfg.open("r", encoding=enc) as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        k, v = line.split("=", 1)
                        k = k.strip().upper()
                        v = v.strip()
                        if k == "HOST" and not host:
                            host = v
                        elif k == "PORT" and not port:
                            port = v
                break
            except UnicodeDecodeError:
                continue

    # Defaults
    if not host:
        host = "0.0.0.0"
    if not port:
        port = "5003"

    print(f"Server configuration: host={host}, port={port}")
    return host, int(port)


def get_local_ipv4s():
    ips = set()

    # Method 1: hostname resolution (works on most LAN setups)
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None):
            ip = info[4][0]
            if "." in ip and not ip.startswith("127."):
                ips.add(ip)
    except Exception:
        pass

    # Always include localhost
    ips.add("127.0.0.1")
    print(f"Local IPv4 addresses found: {ips}")
    return sorted(ips)


def install_windows_close_handler():
    # Handle Windows "close window" event to exit gracefully
    if os.name != "nt":
        return

    try:
        import win32api  # from pywin32
    except Exception:
        return  # no pywin32; skip

    def handler(ctrl_type):
        # 0=CTRL_C, 2=CTRL_CLOSE, 5=CTRL_LOGOFF, 6=CTRL_SHUTDOWN (common ones)
        # Convert "close window" into a SIGINT so Python exits like Ctrl+C
        try:
            os.kill(os.getpid(), signal.SIGINT)
        except Exception:
            pass
        return True  # tell Windows we handled it

    win32api.SetConsoleCtrlHandler(handler, True)


if __name__ == "__main__":
    install_windows_close_handler()
    try:
        before_start(runtime_dir(), scheduled="--scheduled" in sys.argv)
    except (OSError, sqlite3.Error, RuntimeError, EOFError, KeyboardInterrupt) as exc:
        print(f"Setup could not complete: {exc}", file=sys.stderr)
        sys.exit(1)
    host, port = get_server_config()

    print("")
    print("========================================")
    print("Katalogos server starting")
    print("Press Ctrl+C to stop the app")
    print("Ctrl + Mouse click on links to open in browser")
    print("")

    if host == "0.0.0.0":
        print("App runs at (this PC):")
        print(f"  http://127.0.0.1:{port}")
        print("")
        print("App runs at (LAN):")
        for ip in get_local_ipv4s():
            if ip != "127.0.0.1":
                print(f"  http://{ip}:{port}")
    else:
        print(f"App runs at: http://{host}:{port}")

    print("========================================")
    print("")

    if "--open-browser" in sys.argv:
        # Bind before opening a browser, after first-run setup has completed.
        server = create_server(app, host=host, port=port)
        browser_host = "127.0.0.1" if host == "0.0.0.0" else host
        threading.Thread(target=webbrowser.open, args=(f"http://{browser_host}:{port}/",), daemon=True).start()
        try:
            server.run()
        finally:
            server.close()
    else:
        serve(app, host=host, port=port)
