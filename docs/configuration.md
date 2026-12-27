# Phone Catalog 2.0 development

Use this guide to [run source checks](#run-the-source-checks),
[build the archive](#build-and-verify-the-windows-archive) and
[qualify a candidate](#qualify-the-downloaded-candidate).
For ordinary use see the packaged [English](guide.md) or
[Greek](guide.el.md) guide.

Use a fresh development checkout with disposable data. Keep any installed
1.0.1 catalog and its settings in their original location.

See [Windows operation](windows-operation.md) for shared launchers, Task
Scheduler, online backups, isolated restore and upgrade rollback.

## Browse the directory

Guests and administrators see the same records at `/`. Reload to read the
latest saved data. Greek short names appear first, followed by other names
and then blank names. Accents, case and final sigma do not affect ordering.
The numeric ID breaks ties. The page shows **Δ/Υ** for a missing or empty
value without changing the stored record. On narrow screens, scroll the
table sideways to read all columns. Use Tab to move through the edit links.
All matching rows remain in the page. The browser can defer layout of rows
outside the viewport to keep search responsive in large directories.

A fresh catalog shows the headings with no records. If storage is unavailable,
the page shows a warning instead. Choose **Δοκιμάστε ξανά** to retry the read.
Check the directory before repeating a change. If the warning persists,
contact the administrator. Keep the existing database and its sidecars intact.

## Find a contact

Type or paste into **Αναζήτηση στον κατάλογο**. Every change filters all
loaded records in the browser, even those hidden by the previous query.
Press Escape in the search field to return to the full list. In a delete
confirmation, Escape cancels and keeps the filter. Use the menu button to
open and close mobile navigation. Escape can clear the filter while that
menu stays open. Reload to see other users’ changes.

Search matches part of any one displayed field, keeping the directory order.
Try `angelos` for Άγγελος, `maiou` for Μαΐου or `001-2` for 001-23.
Case and accents are ignored. Spaces inside a query and punctuation count,
so `00123` misses 001-23. **Δ/Υ** is searchable as `d/y`. IDs and action
labels are excluded. Headings remain visible when nothing matches.

If search is disabled, browse the complete directory and reload. If the
warning persists, check that JavaScript is enabled and that the installation
includes both `app/static/search.js` and `core/ui/table-search.js`. The catalog
module maps Greek text to Latin letters in the original 1.0.1 order. The
starter handles filtering, keyboard shortcuts and history restoration.

## Download the entire directory

Choose **Εξαγωγή σε Excel**. Anyone who can browse the directory can download
all contacts. The link works without JavaScript and even with no matches.
Each download reads the latest saved directory in its usual order. Your filter
and the age of the open page have no effect. Keep the downloaded copy private.

- Up to 10,000 contacts, open `katalogos.xlsx`. An empty directory gives
  you a sheet with headings only.
- Above 10,000, extract `katalogos-excel.zip`. Read `katalogos-001.xlsx`,
  `katalogos-002.xlsx` and the remaining parts in order. Each part except
  the last contains exactly 10,000 contacts. Every sheet is named `Katalogos`.

The full title precedes the phone number in Excel. Phone numbers and other
text remain literal, including leading zeros. IDs of 16 or more digits are
text to preserve precision. Empty text and missing values both appear blank.
Use a database backup for recovery.

If a download is interrupted, discard the incomplete file and request a new
one. It can contain newer changes. For a read or output error, try again
later. Report persistent problems and any displayed reference to the
administrator. A single cell beyond 32,767 UTF-16 code units or containing
an unsupported XML character prevents the entire download. Have the
administrator check the source data before retrying. The server holds a
snapshot and the final download in memory per request. Allow for concurrent
exports when sizing larger installations.

## Prepare a CSV for manual Access import

The separate `sqlite_to_access.py` script requires Python 3 and uses only its
standard library. Run it in a fresh private working folder with a **verified
standalone copy** of a SQLite backup named `katalogos.sqlite`. Copy the
script there, too. Verify the folder, input name and absence of
`katalogos.csv` before running `py -3 sqlite_to_access.py`. The script can
create a missing database or overwrite an existing CSV. On failure discard
the output, check the snapshot and permissions and retry in a fresh folder.

Use Access **External Data → Text File** and select `katalogos.csv`. Choose
UTF-8 without BOM, comma delimiting, double quotes and first row as field
names. Use a compatible integer for ID and text columns for the remaining
fields, allowing enough room for multiline remarks. The phone number comes
before the full title in CSV. Do not open this file as a spreadsheet.
Numbers beginning with + and formula-like text are literal import data.
Check that Access supports the entire ID range, then compare the count,
IDs and field values by ID before accepting the import. Empty strings and
missing values both become empty fields.

## Add, inspect or edit a contact

Choose **Εισαγωγή Νέας Εγγραφής** to add a contact or **Ενημέρωση** in the
matching row to inspect or edit it. These links are visible to everyone.
Guests are asked to [sign in](#sign-in-as-administrator), then choose the
action again. To inspect imported records without changing them, compare
the fields with the original application, then choose **Επιστροφή στην αρχική
σελίδα** without submitting. See the [migration guide](sqlite-import.md).

Enter a short name and a phone number. Both must contain more than whitespace.
Keep leading zeros, spaces and extensions as needed. The full title, location
and multiline notes are optional. Missing values appear blank in the editor.
To clear an optional field, remove its text. Unchanged imported fields retain
their original null values and line endings.

Choose **Εισαγωγή Νέας Εγγραφής** or **Ενημέρωση Εγγραφής** on the form to
save. A success notice appears on the directory. Changing the short name
can move the contact. If a response is lost, check the directory before
trying again. The catalog accepts duplicate contacts.

- Correct highlighted fields and submit again. When a temporary lock prevents
  saving, wait briefly before submitting the preserved form.
- If someone changed the record, copy the text you want to keep. Open the
  current record, compare it and enter your changes again. If it disappeared,
  check the directory before deciding what to do. Drafts are not stored.
- If the result is uncertain, copy the displayed text and check the directory.
  Ask the administrator for help if you cannot confirm the outcome.

## Delete a contact

[Sign in as administrator](#sign-in-as-administrator), locate the row and
choose **Διαγραφή**. Check the short name and phone in the dialog before
choosing **Διαγραφή** again to remove that record. If two contacts look
alike, cancel and use **Ενημέρωση** to inspect the other fields first.

- Press Escape or choose **Ακύρωση** to return to the same filtered list.
  Closing the dialog or clicking outside it also cancels the deletion.
- If the button stays disabled, reload with JavaScript enabled. Check the
  bundled Bootstrap files and `core/ui/confirm.js` if the warning persists.
  Confirmation works independently of search.
- If another administrator tab changed the contact, review the latest
  record before selecting and confirming it again. A contact already removed
  needs no further action. If the catalog is busy, wait briefly and reload.
- If you lose the response or cannot confirm the result, check the directory
  before repeating the action. Contact the administrator if still unsure.

## Recover from a failed request

A success notice appears once after a confirmed change. Choose **Κλείσιμο**
to dismiss it. The list keeps its filter. Errors and mixed notices stay
visible until you navigate away. A later directory failure can appear below
a successful save or a failed deletion. Read both messages. A broken or
missing response can leave the outcome unknown. Check the directory before
making any further changes, especially before adding a contact again.

- If a form expires, sign in again and reopen it. The catalog discards
  denied submissions. Reduce oversized submissions before trying again.
- If an error page includes **Κωδικός αναφοράς**, give that reference to
  the administrator. Two failures can have separate references. Without a
  reference, describe the action and approximate time. Keep contact details
  and passwords private.
- A plain Greek recovery page can appear if the normal page cannot load.
  Follow its link back to the directory. If the catalog is unavailable,
  ask the administrator to check the data folder before trying again.

### Look up a reference

On the computer running the server, search the active data folder under
`logs/application.log` and the rotated files `application.log.1` and
`application.log.2` for the exact reference. Each line is a JSON event.
Check its time, operation, status and `write_outcome`. A `committed` entry
means the write finished even if building the response failed. Treat
`unknown` as a reason to check the records before deciding how to proceed.
An ordinary successful read or local search creates no event.

The starter rotates the log at 1 MiB and retains two backups by default.
Keep the folder private and writable by the serving account. On Windows,
restrict access with folder permissions. Use ordinary local files without
links or junctions. Keep `features.logging=true` and choose `INFO` (default)
or `DEBUG` for `logging.level`. If writing fails, check the server console
or captured standard error for an event with `fallback=true`. If neither
destination works there may be no reference. Repair the folder or free
space and check the next event. Early startup failures use the console.

## Run the source checks

Use Windows x64, Python 3.12 and PowerShell from the checkout root.

```powershell
py -3.12-64 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

## Create an empty local catalog

On first launch, check the absolute destination shown in the console.
Use a new private local folder, empty or containing only `settings.toml`.
Type `y` or `yes` to approve the new empty database, then enter the same
disposable administrator password twice (12–1024 characters, input hidden).
Press Enter to decline. The prompt ignores surrounding spaces and case.

**Πρώτη εκκίνηση** — Ελέγξτε τη διαδρομή της νέας κενής βάσης.
Για δημιουργία πληκτρολογήστε `y` ή `yes`. Τα `ν`, `ναι` και το κενό
σημαίνουν ακύρωση. Αν περιμένατε υπάρχοντα κατάλογο, ακυρώστε και
ελέγξτε τον φάκελο δεδομένων και το αντίγραφο ασφαλείας σας.

Open [the directory](http://127.0.0.1:5003/) and check that the heading
reads Τηλεφωνικός Κατάλογος. Press Tab and Enter to skip to the main
content. On a narrow screen, expand Εναλλαγή πλοήγησης to see Αρχική,
Θέμα and Είσοδος. Try both themes offline.
Press Ctrl+C to stop the server. This source check does not build the
Windows package. The verification workflow also runs the native package
checks described below.

## Sign in as administrator

Open the catalog and choose **Είσοδος**. On a narrow screen, expand
**Εναλλαγή πλοήγησης** first. Enter the single administrator password
under **Κωδικός Διαχειριστή**. There is no username. Choose **Είσοδος**
to reach the directory or **Επιστροφή στην αρχική σελίδα** to browse
without signing in.

If the password is wrong, the Greek alert stays visible until you submit
again or leave the page. After five failed attempts from the same address
within a minute, wait a full minute before trying again. A successful
sign-in clears the count. If a form has expired, reload it and sign in
again if needed.

Use **Αποσύνδεση** before leaving a shared computer. Closing the browser
or restarting the server can leave a session active. The default lifetime
is 20 minutes. Ordinary reads do not extend it. Saving session changes,
including adding or consuming a notification, can renew it. Closing a
notice on the page does not renew access. A `HEAD` request for the directory
or a contact form checks rendering without consuming pending notices or
extending the session.

## Password setup and recovery

With the server stopped, use `.\.venv\Scripts\python.exe main.py --set-password`
to prepare credentials ahead of time, rotate the password or recover missing
or invalid `auth.json` in an otherwise complete installation. This command
never creates a database. Enter the same 12–1024 character password
twice at the local prompts. On cancellation with Ctrl+C, a mismatch or
an invalid length, the existing password stays unchanged. After a successful
reset, restart the server. Everyone must sign in again.

A prepared folder contains only `settings.toml`,
`.initialized`, `auth.json`, `.auth-initialized` and optionally
`settings.example.toml`. A warning at the next launch means setup could have
been interrupted. Check the destination before confirming creation.

Use `--check-config` after password setup to check settings and routes.
It leaves the business database unopened. Normal startup checks the database
identity, version, integrity and schema. An established folder also needs
`katalogos.sqlite` and its matching `.database-initialized` marker.
Keep credentials, markers, database files and `logs/application.log` private.
Run one server per folder. Use `--non-interactive` only after local setup.

If startup exits with code 2, read the console and preserve all files.

- For cancellation, a missing terminal or a busy port, check the destination
  and available port before retrying locally. A busy port stops setup before
  prompting. Ctrl+C at a prompt cancels setup.
- Give the running account write access to the private data directory or
  choose a writable local folder using `--data-dir`. The catalog never switches
  to a per-user folder on failure.
- If `.starter-setup.lock` remains, stop all processes using the folder,
  preserve the folder and inspect it. Remove only a confirmed abandoned lock.
- If files or markers are missing, or SQLite reports damage, stop and restore
  a complete verified set as described in [Windows operation](windows-operation.md).
  Keep the original intact. Never invent markers, rename databases or discard journals to
  force startup. Use a separate folder for a new installation.

## Settings and test data

Startup loads `core/defaults.toml`, then `app/defaults.toml`, then the
installation's `settings.toml`. Later files override individual settings.
The default installation folder is `data/` beside `main.py` or the packaged executable,
regardless of the current working directory. Use
`--data-dir` with an absolute path to a fresh folder to test in isolation.
Repeat the same absolute override for every command.
Only edit that installation's `settings.toml` and restart the process.
`settings.example.toml` lists the defaults and has no runtime effect.

Use the same data folder for setup, checks and server runs. Copy only
the keys you need, editing any existing sections in place. For example,
to try a different port, session lifetime and diagnostic level, use

```toml
[server]
# An unused port from 1 to 65535. Default 5003.
port = 5010

[authentication]
# Minutes from 1 to 1440. Default 20.
session_minutes = 35

[logging]
# "INFO" (default) or "DEBUG".
level = "DEBUG"
```

Remove an override line to restore its default. Keep the settings file
even if empty. Run `--check-config` again, then restart. If a translation
is missing or invalid, restore `app/locales/el.toml` from the same revision.

The generated reference describes the wider starter. The catalog requires
`app.locale="el"`, `features.authentication=true`,
`authentication.mode="password"`, `authentication.require_login=false`,
`features.logging=true`, `features.uploads=false`, `features.database=true`
and `database.confirm_creation=true`. Choose `database.filename` (a local
`.sqlite` or `.db` filename) only before creation. Invalid overrides
stop every command, including setup. Set `authentication.session_minutes`
to a whole number from 1 to 1440 to change the session lifetime.

## Network and older installations

The server listens on `127.0.0.1:5003` and leaves the browser closed.
Use `--open-browser` for one interactive run. The catalog ignores old
`KATALOGOS_*` environment variables, `password.txt`, `server.txt` and
`diadromi_basis_dedomenon.txt`. Transfer desired host and port values
explicitly under `[server]` and set a new password. For each old value,
`KATALOGOS_HOST` or `KATALOGOS_PORT` took precedence over the corresponding
`HOST` or `PORT` in `server.txt`. Keep loopback unless LAN access is intended.

Default first launch stops if the program folder contains a legacy database,
its SQLite sidecars, any of those three old text files or `.catalog-setup.lock`.
Preserve the complete old deployment and database. Start in a fresh program
folder. Never place a 1.0.1 database directly in `data/`. Follow the
[offline import guide](sqlite-import.md) with a disposable copy.

For intentional trusted LAN access only, set `host = "0.0.0.0"` under
`[server]`, restrict inbound access to intended clients and restart.
Check the host's LAN address and port from a client. The catalog leaves
the firewall unchanged. Everyone who can reach the directory can browse
as a guest. HTTP exposes passwords and cookies in transit. For HTTPS-only
use, run behind a trusted HTTPS reverse proxy, keep the backend private
and set `secure_cookie = true` under `[authentication]`. Leave it false
for local HTTP or the browser will withhold the session cookie.

## Test fixtures

Keep the SQLite fixture in `tests/fixtures/` untouched. To inspect it,
copy the database, `-shm` and `-wal` files together to a private temporary
folder and work there. The checks pin the bytes of these files and the
two original conversion scripts to the [1.0.1 source](https://github.com/stef-k/Phone-Catalog/tree/90ac6506b5d82ec72337fb3a39d7966b3d0cd831).
Do not use production files or credentials.

## Source origin

The initial generation from [WebApp-Starter v1.2.0](https://github.com/stef-k/WebApp-Starter/tree/7a25b25c5213c1f1cd2ee5373c170da59dc16243)
used this command from the starter root with an empty temporary parent folder.

```sh
python -I -S -B create.py "$D/Phone-Catalog" --name "Τηλεφωνικός Κατάλογος"
```

The generated application ID is `app-e0b86649bc47`. Keep it across builds
and upgrades. Running the generator again would create a different ID.
The starter core remains unchanged. Catalog functionality belongs in
`app/` and catalog command handling in `main.py`.

Include the [WebApp-Starter license](WebApp-Starter-LICENSE.txt) alongside
the [Phone Catalog license](../LICENSE) in every distributed copy, including
the Windows ZIP.

## Build and check the optional Access converter

Use a clean Windows x64 checkout with the x64 environment above, a separate
32-bit Python 3.12 installation and the [32-bit Jet driver](../migration/README.md).
Keep both environments separate. The packaged utility runs without Python.
The converter targets a fresh `dist/migration` folder. Preserve any previous
build elsewhere before starting.

```powershell
py -3.12-32 -m venv build\jet
$env:JET_PYTHON = (Resolve-Path build\jet\Scripts\python.exe).Path
& $env:JET_PYTHON -m pip install --only-binary=:all: -r migration\requirements.txt
& $env:JET_PYTHON scripts\build_converter.py
.\.venv\Scripts\python.exe -m pytest -q
```

The build checks the executable architecture, embedded 1.0.1 script digest,
schema and notices. Keep `AccessMigration.exe`, `README.md` and `NOTICES.txt`
together. The native test uses 32-bit Windows PowerShell to create synthetic
Jet databases, runs the executable from another directory, then imports
with the x64 catalog. A missing driver fails verification. Without
`JET_PYTHON`, pytest skips this Windows-only check. The packaged import
and optional offline double-click rehearsal require the complete catalog build.

## Build and verify the Windows archive

From a clean checkout, follow [the source setup](#run-the-source-checks)
using **64-bit** Python 3.12 (`py -3.12-64`). Install the pinned build
requirements in `.venv`. Complete [the separate converter build](#build-and-check-the-optional-access-converter)
in the same PowerShell session, leaving `JET_PYTHON` set. Use disposable
records only. Move any existing `release` folder elsewhere before building.

```powershell
.\build.ps1
.\.venv\Scripts\python.exe -m pip install playwright==1.66.1
.\.venv\Scripts\python.exe -m playwright install --only-shell chromium
.\.venv\Scripts\python.exe -m pytest -q tests/check_package.py
Get-FileHash .\release\Katalogos.zip -Algorithm SHA256
Get-Content .\release\SHA256SUMS
```

The build uses a fresh directory, copies only the listed resources and
checks the finished ZIP. Register new catalog assets in
[`scripts/package.py`](../scripts/package.py). The archive contains
`Katalogos/`, the x64 server and its `_internal/` runtime, both launchers,
guides, original migration scripts and the separate x86 converter under
`migration/`. Keep the licenses, including `_internal/WebApp-Starter-LICENSE.txt`,
`_internal/NOTICES.txt`, the UI notices and `migration/NOTICES.txt`.
Configuration help is built into the server and the generated reference.
An archive over 40 MiB warrants size review.

### Maintain offline help

Edit the [Greek](guide.el.md) and [English](guide.md) guides together.
The build renders them with [UPGRADE.md](../UPGRADE.md) and the
[Access guide](../migration/README.md) into `Katalogos/Help.html`.
[The renderer](../scripts/help.py) uses `markdown-it-py` only during
the build. Keep the `Ελληνικά` and `English` section headings in both
bilingual files so links open the right language. The two top-level
READMEs introduce the product and point to the guides.

Link to named tasks with the Markdown heading fragment, for example
`guide.md#stop-the-scheduled-task`. Use unique plain-text headings in
each file. Update links in both languages when renaming a heading.

After extracting the ZIP, open `Help.html` directly in a browser with
the server stopped. Check both languages, topic links, tables and commands.
The packaged browser check also opens the file with networking and
JavaScript disabled and verifies the internal links. This exercises the
help file independently of the optional disconnected desktop rehearsal.

### Verify the extracted application

The explicit package check extracts into a temporary Greek path, runs
the converter with a real synthetic Access file, imports it using the
packaged server and inspects all converted fields in both themes without
saving. It then exercises editing, restart and backup. A failure
blocks distribution. Compare the ZIP hash with `SHA256SUMS` before using
the archive. Browser tooling is only needed on the verification machine.

Windows verification runs on pull requests and pushes to `feature/catalog-v2`
and `main`, and on manual verification. The job summary records the commit,
run, attempt, artifact ID, size and ZIP hash. The immutable
`Katalogos-windows-<run_id>-<run_attempt>` artifact contains just
`Katalogos.zip` and `SHA256SUMS`. Only a successful push build on `main`
can proceed to qualification. For a fresh candidate rerun **all** jobs,
including upload, and repeat qualification. Verification never publishes.

## Check the hosted rehearsal

After upload, the `rehearse` job uses a fresh GitHub-hosted Windows runner.
It downloads by artifact ID into `release` and compares the ZIP with both
the build job’s SHA-256 and `SHA256SUMS`. The workflow runs
`python -m pytest -q -s tests/check_hosted.py` against disposable copies
in Greek paths with spaces. Review both jobs before recording a pass.

- Both CMD launchers open the same imported 1.0.1 fixture. A browser probe
  records the requested URL once for `run.cmd` and no launch for
  `run-scheduled.cmd` even with `open_browser = true`.
- [The task check](../tests/check_scheduler.ps1) registers a temporary
  on-demand task for the runner account, running `Katalogos.exe --scheduled`
  directly from the program folder. Both starts must serve a known record on
  the configured port under the expected account and executable path. A
  duplicate start must leave the original listener PID unchanged. After each
  start, disabling and ending the task alone must remove the process and
  listener. Emergency cleanup cannot turn a failed check into a pass.
  The job removes its task during cleanup. Never use this script on a deployment.
- The check restores a private backup, adds a record to the original
  installation and makes a fresh backup for the final switch. It verifies
  records, sign-in and export after restore and again on rollback.

The hosted jobs use test tooling and prepared credentials. A scheduled
start on a runner cannot demonstrate a reboot or the permissions of a
particular office account.

## Qualify the downloaded candidate

Use the downloaded ZIP from the exact successful main push and obtain
the identifiers and hash described below. Keep all evidence together.
Repeat qualification whenever the candidate changes. Use the hosted
Windows package checks for steps 1 and 2. Step 3 requires a separate
reference desktop benchmark.

1. Review the extracted package checks on Windows x64 in paths with Greek
   letters and spaces. Verify both launchers using the browser probe,
   guest and administrator access, both themes, Greek feedback, error
   correction and dismissal, conflicting changes, complete Excel downloads
   and sign-out.
2. Check the [upgrade](../UPGRADE.md) from a stopped 1.0.1 copy and
   conversion of a synthetic Jet MDB with the bundled converter. Verify
   private inspection without saving, backup, isolated restore, final
   cutover including a change after rehearsal, and rollback. Verify a
   [direct scheduled start](windows-operation.md#configure-task-scheduler-manually),
   duplicate prevention and restart. Verify both stops through Scheduler alone,
   with no remaining process or listener.
3. For the [search comparison](https://github.com/stef-k/Phone-Catalog/issues/2),
   capture each running Windows package’s guest page and every referenced
   local asset with the same 5,000 synthetic records. Include feedback
   and dialog modules. Replay the unmodified captures from localhost on
   the reference Linux i7-10700K desktop in the same headless Chromium,
   one tab, light theme, 1280×800 at 100% zoom with no throttling.
   Warm up once. Run five rounds of `a`, `an`, `ang`, `zz`, `001-2`,
   then empty, without reloading. Measure from input dispatch to the
   second animation frame, excluding assertions. Check exact visible IDs
   in order at each checkpoint and no requests while filtering. Save the
   environment and all 30 durations. The 29th smallest unrounded time
   must be at most 200 ms for 2.0. Record 1.0.1 as context only.
   Keep the live Windows checks separate from this rendering benchmark.

**Optional field checks.** The package must run offline without installed
Python, Office or frontend tooling. To check this on a clean Windows x64
desktop, disconnect the internet and follow both packaged guides with
disposable data. Try first launch and double-click the launcher and
converter. Record these observations, actual reboot, desktop Office and
original MDB checks separately only when performed. None is required for
publication.

### Replay the search captures

The hosted [capture step](../tests/capture_search.py) checks the pinned
1.0.1 ZIP digest and the uploaded build digest, then runs each executable
with the same synthetic contacts. It saves only the guest HTML, local assets
and a manifest to a separate `Search-captures-<run_id>-<run_attempt>`
artifact. The Windows ZIP stays unchanged.

On the reference Linux desktop use a Python 3.12 environment with
`playwright==1.66.1` and the installed Chromium headless shell
`156.0.8078.4`. Obtain approval before substituting the reference setup.
From the matching checkout, set `RUN` and `ATTEMPT` to the verification
identifiers. Use a fresh directory and report filename for each comparison.

```bash
gh run download "$RUN" --name "Search-captures-$RUN-$ATTEMPT" --dir captures
cat captures/manifest.json
```

Check the manifest against the verification commit, run, attempt, Windows
artifact ID and ZIP hash. Stop if any differ. Set `CHROME` to the absolute
path to the reference shell and run the [comparison](../scripts/benchmark_search.py).

```bash
python scripts/benchmark_search.py captures "$CHROME" results.json
```

The program verifies each file hash, serves the captures over loopback
one at a time and checks every ordered ID list. Keep `results.json` with
the qualification record. It contains the manifest, environment, warmup,
all measured durations, ordered IDs and p95 for each version.

## Promote the verified Windows archive

Use [Publish qualified Phone Catalog](../.github/workflows/publish.yml)
only after completing the qualification record for a successful **push
to main**. The build, release and deployment are separate decisions.
Publishing makes a tag and a release. It does not update installations.

1. Open **Actions → Phone Catalog verification**. Select the successful
   main push at the commit currently on main. Check its current attempt
   and the **Verified Windows archive** job summary. The upload step
   must have run successfully in that attempt.
2. Download the matching `Katalogos-windows-<run_id>-<run_attempt>`
   artifact. Extract its two files into an empty folder. Compare
   `Get-FileHash .\Katalogos.zip -Algorithm SHA256` to the summary and
   `SHA256SUMS`. The latter must contain one lowercase digest, two spaces
   and `Katalogos.zip`, followed by one LF. Keep both files unchanged.
3. Record the commit, run, attempt, artifact ID, ZIP digest and acceptance
   evidence together. Before confirming, verify the hosted Windows checks
   and reference desktop search benchmark for this exact ZIP.
   Missing or expired artifact? Obtain a fresh successful main push build
   or rerun **all** jobs for the main push. Qualify the new artifact again.
4. After publication approval, open **Actions → Publish qualified Phone
   Catalog → Run workflow** and select **main**. Enter the unused version,
   verification run ID, attempt, artifact ID and lowercase ZIP digest.
   Use the digest of the inner `Katalogos.zip`. Confirm that the completed
   qualification record matches those inputs. Dispatch once.
5. The first stable rewrite version is `v2.0.0`. Use `vMAJOR.MINOR.PATCH`
   or a suffix such as `v2.0.0-rc.1`. Tags beginning with `v0.` and tags
   containing a hyphen produce prereleases. After success, check the tag
   commit, release status and both downloadable files against the record.

The read-only job verifies the candidate. Only the publish job receives
write access. It downloads the same immutable artifact by ID, repeats
validation, checks main immediately before creating the tag, then stages
the two original files in a draft and publishes it. Neither job rebuilds
the application. A moved main requires qualification at its new commit.

If publication fails, stop. Review the workflow report and inspect the tag
commit, published or draft release and any uploaded files in GitHub. Compare
their digests with the qualification record. If the report could not read
the state, verify it manually. Preserve all partial results for maintainer
reconciliation. Do not retry automatically, overwrite assets or delete tags.

The ordinary verification suite includes the offline checks in
[`tests/test_promotion.py`](../tests/test_promotion.py). They simulate GitHub
responses and publication failures without dispatching the manual workflow.
