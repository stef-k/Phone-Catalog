import io
import os
import signal
import socket
import sqlite3
import sys
import time
from datetime import timedelta
from pathlib import Path

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from openpyxl import Workbook
from waitress import serve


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
app.secret_key = "replace_with_a_secure_key"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=20)


# SQLite Database Connection
def get_connection():
    print(f"Connecting to SQLite DB at: {get_db_path()}")
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name (not index)
    conn.execute(
        "PRAGMA journal_mode=WAL;"
    )  # Enable Write-Ahead Logging for concurrency
    return conn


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


@app.route("/login", methods=["GET", "POST"])
def login():
    print("Login attempt")
    if request.method == "POST":
        if request.form["password"] == get_stored_password():
            session.permanent = False
            session["logged_in"] = True
            flash("Καλώς ήρθες διαχειριστή!", "success")
            return redirect(url_for("index"))
        return render_template("login.html", error="Wrong password")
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

    except sqlite3.Error as e:
        flash(
            "Παρουσιάστηκε σφάλμα κατά τη σύνδεση με τη βάση δεδομένων του καταλόγου."
            + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
        return render_template("index.html", records=[])

    except Exception as e:
        flash(
            "Παρουσιάστηκε κάποιο σφάλμα."
            + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
        return render_template("index.html", records=[])


@app.route("/add", methods=["GET", "POST"])
def add():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    if request.method == "POST":
        antapokritis = request.form["antapokritis"]
        pliris_titlos = request.form["pliris_titlos"]
        arithmos = request.form["arithmos"]
        stratopedo = request.form["stratopedo"]
        paratirisis = request.form["paratirisis"]
        try:
            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO katalogos (antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis) VALUES (?, ?, ?, ?, ?)",
                    (antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis),
                )
                conn.commit()
                flash("Η εγγραφή ολοκληρώθηκε με επιτυχία.", "success")
                print(
                    f"New record added: {antapokritis=}, {pliris_titlos=}, {arithmos=}, {stratopedo=}, {paratirisis=}"
                )
            return redirect(url_for("index"))
        except Exception as e:
            flash(
                "Παρουσιάστηκε κάποιο σφάλμα."
                + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
                "error",
            )
            print(f"Error adding new record: {e}")
    empty_record = {
        "antapokritis": "",
        "arithmos": "",
        "pliris_titlos": "",
        "stratopedo": "",
        "paratirisis": "",
    }
    return render_template("form.html", action="Add", record=empty_record)


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    record = None  # ← initialize here to avoid UnboundLocalError

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            if request.method == "POST":
                antapokritis = request.form["antapokritis"]
                pliris_titlos = request.form["pliris_titlos"]
                arithmos = request.form["arithmos"]
                stratopedo = request.form["stratopedo"]
                paratirisis = request.form["paratirisis"]

                cursor.execute(
                    "UPDATE katalogos SET antapokritis = ?, pliris_titlos = ?, arithmos = ?, stratopedo = ?, paratirisis = ? WHERE ID = ?",
                    (
                        antapokritis,
                        pliris_titlos,
                        arithmos,
                        stratopedo,
                        paratirisis,
                        id,
                    ),
                )
                conn.commit()
                flash("Η εγγραφή ενημερώθηκε με επιτυχία.", "success")
                print(
                    f"Record updated: {antapokritis=}, {pliris_titlos=}, {arithmos=}, {stratopedo=}, {paratirisis=}"
                )

                return redirect(url_for("index"))

            cursor.execute(
                "SELECT antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis FROM katalogos WHERE ID = ?",
                (id,),
            )
            record = cursor.fetchone()

    except Exception as e:
        flash(
            "Παρουσιάστηκε κάποιο σφάλμα."
            + f" Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
        print(f"Error editing record with ID={id}: {e}")
    return render_template("form.html", action="Edit", record=record, id=id)


@app.route("/delete/<int:id>")
def delete(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM katalogos WHERE ID = ?", (id,))
            conn.commit()
            flash("Η εγγραφή διαγράφηκε με επιτυχία.", "success")
            print(f"Record with ID={id} deleted.")
    except Exception as e:
        flash(
            "Παρουσιάστηκε κάποιο σφάλμα."
            + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
        print(f"Error deleting record with ID={id}: {e}")
    return redirect(url_for("index"))


"""Export katalogos to Excel

Returns:
    Excel: An Excel file containing the contents of katalogos table.
"""


@app.route("/export-to-excel")
def export_to_excel():
    # Connect to SQLite DB
    with get_connection() as conn:
        try:
            cursor = conn.cursor()

            # Execute your query
            cursor.execute("""
                SELECT ID, antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis
                FROM katalogos
            """)
            rows = [tuple(row) for row in cursor.fetchall()]
            column_names = [description[0] for description in cursor.description]

            # Create an Excel workbook and sheet
            wb = Workbook()
            ws = wb.active
            ws.title = "Katalogos"

            # Write column headers
            ws.append(column_names)

            # Write rows
            for row in rows:
                ws.append(row)

            # Save to a BytesIO stream
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)

            # Send file as a downloadable response
            return send_file(
                output,
                as_attachment=True,
                download_name="katalogos.xlsx",
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            print("Exported katalogos to Excel successfully.")
        except Exception as e:
            flash(
                f"Αποτυχία εξαγωγής σε Excel.<br>Λεπτομέρειες σφάλματος:<br>{e}",
                "error",
            )
            print(f"Error exporting to Excel: {e}")
            return redirect(url_for("index"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Έχετε αποσυνδεθεί με επιτυχία.", "success")
    print("User logged out.")
    return redirect(url_for("index"))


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

    serve(app, host=host, port=port)
