import sqlite3
from pathlib import Path
import time
from datetime import timedelta
from flask import Flask, request, redirect, render_template, send_file, session, url_for, flash
from openpyxl import Workbook
import io
from waitress import serve

app = Flask(__name__)
app.secret_key = "replace_with_a_secure_key"
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=20)

# SQLite Database Connection
def get_connection():
    print(f"Connecting to SQLite DB at: {get_db_path()}")
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Allows accessing columns by name (not index)
    conn.execute("PRAGMA journal_mode=WAL;")  # Enable Write-Ahead Logging for concurrency
    return conn

def get_stored_password():
    with open("password.txt") as f:
        return f.read().strip()

def get_db_path():
    encodings = ["utf-8", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "latin-1"]
    for enc in encodings:
        try:
            with open("diadromi_basis_dedomenon.txt", "r", encoding=enc) as f:
                for line in f:
                    line = line.strip()
                    if not line.startswith("#") and line.startswith("DATABASE_PATH="):
                        return line.split("=", 1)[1].strip()
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"Error reading file with encoding {enc}: {e}")
            break
    print("Could not read database path from file with any known encoding.")
    return None

# set the session non permanent
@app.before_request
def make_session_non_permanent():
    session.permanent = False

@app.before_request
def enforce_timeout():
    timeout = 20 * 60  # 20 minutes in seconds
    now = time.time()
    last_activity = session.get('last_activity')
    if last_activity and (now - last_activity > timeout):
        session.clear()
        return redirect(url_for('login'))
    session['last_activity'] = now

@app.route("/login", methods=["GET", "POST"])
def login():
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
            f"Παρουσιάστηκε σφάλμα κατά τη σύνδεση με τη βάση δεδομένων του καταλόγου."
            + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
        return render_template("index.html", records=[])

    except Exception as e:
        flash(
            f"Παρουσιάστηκε κάποιο σφάλμα."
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
                    (antapokritis,
                    pliris_titlos,
                    arithmos,
                    stratopedo,
                    paratirisis),
                )
                conn.commit()
                flash("Η εγγραφή ολοκληρώθηκε με επιτυχία.", "success")
            return redirect(url_for("index"))
        except Exception as e:
            flash(
                f"Παρουσιάστηκε κάποιο σφάλμα."
                + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
                "error",
            )
    empty_record = {
    'antapokritis': '',
    'arithmos': '',
    'pliris_titlos': '',
    'stratopedo': '',
    'paratirisis': ''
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
                    (antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis, id),
                )
                conn.commit()
                flash("Η εγγραφή ενημερώθηκε με επιτυχία.", "success")
                return redirect(url_for("index"))

            cursor.execute(
                "SELECT antapokritis, pliris_titlos, arithmos, stratopedo, paratirisis FROM katalogos WHERE ID = ?",
                (id,),
            )
            record = cursor.fetchone()

    except Exception as e:
        flash(
            f"Παρουσιάστηκε κάποιο σφάλμα."
            + f" Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )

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
    except Exception as e:
        flash(
            f"Παρουσιάστηκε κάποιο σφάλμα."
            + f"Παρακαλώ ενημερώστε τον διαχειριστή της εφαρμογής.<br> Λεπτομέρειες:<br> {e}",
            "error",
        )
    return redirect(url_for("index"))

"""Export katalogos to Excel

Returns:
    Excel: An Excel file containing the contents of katalogos table.
"""
@app.route('/export-to-excel')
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
                mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        except Exception as e:
            flash(f"Αποτυχία εξαγωγής σε Excel.<br>Λεπτομέρειες σφάλματος:<br>{e}","error")
            return redirect(url_for("index"))

@app.route("/logout")
def logout():
    session.clear()
    flash("Έχετε αποσυνδεθεί με επιτυχία.", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    serve(app, host="0.0.0.0", port=5003)
