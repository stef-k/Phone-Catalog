# Phone Catalog (Τηλεφωνικός Κατάλογος)

[Οδηγίες στα ελληνικά](README.el.md)

A lightweight, self-hosted telephone directory. Staff can browse and search
the catalog in a web browser and export it to Excel. An administrator can add,
edit and delete entries. The application stores records in an SQLite database
and provides a Greek-language interface.

## Installation on Windows

1. Download `Katalogos.zip` from the repository's [Releases](../../releases)
   page and extract the entire folder, keeping `Katalogos.exe` and its
   `_internal` directory together. Python is not needed to run the executable.
2. Provide an existing SQLite catalog (see **Database** below). The executable
   must have write access to the database and its directory for SQLite's
   WAL journal.
3. Create `password.txt` next to the executable containing a strong
   administrator password on a single line, or set the
   `KATALOGOS_ADMIN_PASSWORD` environment variable instead.
4. To change the server address or port, create `server.txt` next to the
   executable. The defaults are shown below.
5. Double-click `run.cmd` to start the server and open the browser, or launch
   `Katalogos.exe` directly and open the displayed address.

For a **local-only** installation, use `HOST=127.0.0.1` in `server.txt`.
For a trusted LAN installation, the default `HOST=0.0.0.0` listens on the
computer's network interfaces. Other authorised LAN users can use the
displayed LAN address and configured port. The application is intended for a
trusted internal network; browsing and Excel export do not require a login.
Do not expose it directly to the public internet.

To stop the server, press **Ctrl+C** in its console.

### Database

By default, the application opens `katalogos.sqlite` next to the executable.
For an existing database elsewhere, create the following text file next to the
executable, replacing the example path with your own:

`diadromi_basis_dedomenon.txt`

    DATABASE_PATH=C:\PhoneCatalog\data\katalogos.sqlite

Alternatively, set `KATALOGOS_DB_PATH` to an absolute path. Environment
settings take precedence over the corresponding text files. A missing database
is reported as an error rather than silently creating a new one.

If installing for the first time, create an **empty** database with the
provided `schema.sql` using the SQLite command-line tool. In PowerShell, from
the extracted directory:

    if (Test-Path .\katalogos.sqlite) { throw "Database already exists" }
    sqlite3 .\katalogos.sqlite ".read schema.sql"

Only use this command for a new empty catalog. If you already have a catalog,
use your existing database instead. For an existing Access catalog, follow the one-time conversion below.

The release ZIP deliberately contains **no live database, password, or
deployment-specific configuration**. Do not copy these from a different
installation or commit real records or credentials to a repository.

### One-time conversion from Microsoft Access (.mdb)

The bundled `access_to_sqlite.py` is an optional migration utility, not required for normal use of the Windows executable. It expects an Access database named `katalogos.mdb` with a table named `katalogos` and the existing catalog columns. Install Python and the Microsoft Access ODBC driver that matches its architecture (32-bit or 64-bit); the script specifically uses `Microsoft Access Driver (*.mdb)`. If your installed driver has a different name, adjust the connection string to match it.

1. Make a separate working folder. Copy `access_to_sqlite.py` and a **copy** of the original Access database named `katalogos.mdb` into it. Keep the original unchanged.
2. Open PowerShell in that folder and run:

       py -m venv .venv
       .\.venv\Scripts\python.exe -m pip install pyodbc
       if (Test-Path .\katalogos.sqlite) { throw "Database already exists" }
       .\.venv\Scripts\python.exe access_to_sqlite.py

   The driver and the chosen Python installation must have matching architecture. The script creates `katalogos.sqlite` and copies the entries.
3. Verify the resulting catalog (record count and sample entries) against the original before using it. Configure the application to use that SQLite file following the database instructions above.

Perform this once. Do not delete, overwrite or repeatedly reconvert an active SQLite catalog: that would risk losing changes made in the web application. This migration script has not been tested with your particular Access database or ODBC driver.

### Server configuration

Example `server.txt`:

    HOST=0.0.0.0
    PORT=5003

| Variable | Purpose | Default |
|---|---|---|
| `KATALOGOS_DB_PATH` | Absolute SQLite database file path | `katalogos.sqlite` beside executable |
| `KATALOGOS_ADMIN_PASSWORD` | Administrator password | Read `password.txt` |
| `KATALOGOS_HOST` | Server bind address | `0.0.0.0` |
| `KATALOGOS_PORT` | Listening port | `5003` |
| `KATALOGOS_SECRET_KEY` | Optional strong, randomly generated session signing key | Random value on each server startup |

With the default settings, open [http://127.0.0.1:5003](http://127.0.0.1:5003)
on the server computer. Restart after changing settings. Without a configured
session key, restarting invalidates previous login sessions.

### Scheduled startup

Use Windows Task Scheduler to run `run-scheduled.cmd` in its extracted folder
with a suitable user account that has access to the configured catalog. It runs
without opening a browser and writes console output to the `logs` subfolder.
Make sure the server is not already running on the configured port.

## Usage

- **Search (Αναζήτηση):** type a name, phone number, title, location or note.
  Greek and Greeklish are supported. Press Esc to clear the filter.
- **Add (Εισαγωγή Νέας Εγγραφής):** sign in as administrator, enter the short
  name and phone number (both required), and optionally the full title,
  location and comments.
- **Edit (Ενημέρωση):** select the record, modify fields and save. Optional
  fields may be cleared completely.
- **Delete (Διαγραφή):** sign in as administrator, select the record and confirm.
  Deleting removes the record from the database, so maintain regular backups.
- **Export (Εξαγωγή σε Excel):** download the full catalog as an XLSX workbook.
  Export is not limited to the currently filtered rows.
- **Logout (Αποσύνδεση):** ends the administrator session. Inactive sessions
  time out after 20 minutes.

Empty optional values are displayed as `Δ/Υ` in the list and as blank fields
in the editor. The original database format is unchanged.

## Upgrade an existing installation

Stop the old server or scheduled task, back up your database and settings,
and unzip the new version into a new folder. Reuse the old configuration or
copy the stopped database as appropriate. Follow [UPGRADE.md](UPGRADE.md)
for detailed steps and rollback guidance. Do not overwrite your database.

## Run or build from source

On Windows with Python 3.13 installed, open PowerShell in the project folder:

    py -3.13 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe app.py

The same configuration and database rules apply in source mode, with files
located next to `app.py`. Use a disposable database for development and tests,
not a production catalog. Run the tests and build the executable:

    .\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
    .\build-exe.ps1

The build output is `dist\Katalogos\`. The GitHub Actions workflow runs the
regression suite and tests the compiled executable using synthetic records before
creating a clean Windows ZIP.

## License

See [LICENSE](LICENSE).
