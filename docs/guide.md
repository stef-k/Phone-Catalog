# Phone Catalog 2.0 · Τηλεφωνικός Κατάλογος

[Ελληνικά](guide.el.md) · [Move or restore a catalog](../UPGRADE.md) · [Access converter](../migration/README.md)

Run one Greek telephone directory on a Windows x64 computer. Everyone who can
reach it can search and export **all** contacts in a browser. One administrator
password protects changes. The ZIP includes the runtime and interface for
offline use. Ordinary use requires no Python, SQLite or Office installation.

## Start here

| Your starting point | What to do |
| --- | --- |
| No records yet | Follow the steps below. |
| Access `.mdb` | Start with the [converter](../migration/README.md) and follow [legacy import](../UPGRADE.md). |
| Phone Catalog 1.0.1 | [Import a complete stopped SQLite copy](../UPGRADE.md). |
| A 2.0 installation or backup | [Restore the matching files together](../UPGRADE.md). Never import a managed backup. |

1. Get `Katalogos.zip` and `SHA256SUMS` from the same [release](https://github.com/stef-k/Phone-Catalog/releases).
   In PowerShell compare `Get-FileHash .\Katalogos.zip -Algorithm SHA256` with the
   checksum, ignoring letter case. Stop on mismatch. Extract the **whole** archive
   to a fresh local folder. Keep `Katalogos.exe` and `_internal` together.
2. For a new empty catalog double-click `run.cmd` in `Katalogos`. Its default
   data folder is `data` beside the executable, independent of the working
   folder or Windows account. Restrict that folder to operating accounts and
   administrators. Use a local disk, never a network share.
3. Check the proposed path to `katalogos.sqlite`. **If you expected existing
   records, press Enter to cancel.** Only `y` or `yes` approves empty creation
   (case and surrounding spaces ignored). Enter your own 12–1024 character
   password twice. The console hides it. There is no default password.
4. Keep the console open. If the browser does not open, use the printed URL,
   normally `http://127.0.0.1:5003/`. Closing the browser leaves the server
   running. Press Ctrl+C in the console to stop it. Verify the process has
   exited and the address no longer responds before restarting.

For another location, including a read-only program folder, run the following
from Command Prompt in `Katalogos` **instead of** double-clicking. Use your own
absolute private path and repeat `--data-dir` on **every** command and task.

```bat
run.cmd --data-dir "C:\Office Data\Catalog"
```

Direct `Katalogos.exe` prints the address by default. Override browser behavior
once with `--open-browser` or `--no-browser`. Run one server per data folder.

## Find and export contacts

- Type or paste into **Αναζήτηση**. Search runs locally across the five displayed
  fields. Try `angelos` for Άγγελος. Accents and case do not matter. Internal
  spaces and punctuation do. `Δ/Υ` marks blank values and matches `d/y`.
  An imported NUL character appears as `�`. Check the original before dialing.
- Use the menu button to open and close mobile navigation. Escape can
  clear the search while that menu stays open. In a delete confirmation,
  Escape cancels and keeps the filter. In the search field, Escape clears it.
  Reload for other users’ changes. If search is disabled, browse the complete
  list and reload with JavaScript enabled. Scroll the table sideways for row
  actions. On narrow screens expand the menu for **Θέμα** and **Είσοδος**.
- **Εξαγωγή σε Excel** fetches a fresh snapshot in directory order, even with
  zero matches. Up to 10,000 rows you get `katalogos.xlsx`. Above that,
  `katalogos-excel.zip` contains numbered workbooks of up to 10,000 rows each.
  Each simultaneous download needs memory for the snapshot and file.
- Discard an incomplete download and request a new one. It can include newer
  changes. For error 422, ask the administrator to check for unsupported XML
  characters or cells exceeding 32,767 UTF-16 units. Filtering cannot help.
  See [manual Access CSV transfer](../UPGRADE.md). Neither format is a backup.

## Change contacts

Choose **Είσοδος** and enter only the password. Guest Add and Edit links lead to
sign-in. After signing in, select the action again. After five failed attempts
in one minute, wait a minute before retrying.

- **Εισαγωγή Νέας Εγγραφής** adds a record. **Ενημέρωση** opens an existing
  record. Short name and phone are required. Leading zeros, punctuation and
  extensions are preserved. Full title, location and multiline remarks are
  optional. Use **Επιστροφή στην αρχική σελίδα** to leave without saving.
- **Διαγραφή** requires confirmation. Check the name and number. **Ακύρωση**
  or Escape cancels and preserves the filter. If confirmation is unavailable,
  reload with scripts enabled.
- Correct highlighted fields and submit again. If a record changed or vanished,
  copy any needed text before leaving, reopen the current entry if available
  and compare before editing. A stale deletion needs a fresh selection.
- Errors stay visible. Close a success notice with **Κλείσιμο** when available.
  A saved change and a failed reload can both be reported. If the outcome is
  unclear or the connection broke, **check the directory before repeating a
  change**. Separate Add submissions can create duplicates.

Select **Αποσύνδεση** when done. An unexpired login can survive browser or
server restart. The default lifetime is 20 minutes. Reading and searching do
not renew it. Saving the session, including showing a queued notice, can renew
it. After expiry sign in and reopen the form. Rejected drafts may be lost.

## Configure the server

Stop the server. Edit only `settings.toml` in the printed data folder.
Built-in `core/defaults.toml` loads first, then `app/defaults.toml`, then your
settings, one key at a time. [settings.example.toml](../settings.example.toml)
describes the wider starter. Some of its options prevent the catalog
from starting. For `logging.level` use only `"INFO"` (default) or `"DEBUG"`.
Leave these required defaults in place to keep all commands working.

`app.locale="el"`, `features.authentication=true`,
`authentication.mode="password"`, `authentication.require_login=false`,
`features.logging=true`, `features.uploads=false`, `features.database=true`
and `database.confirm_creation=true`. Remove conflicting overrides.
Keep the database identity unchanged. Edit existing sections in place.

```toml
[server]
# An unused port from 1 to 65535. Default 5003.
port = 5010
[authentication]
# Session lifetime in minutes, 1 to 1440. Default 20.
session_minutes = 30
```

Remove a changed key to restore its default. Keep the file. After setup run
`Katalogos.exe --check-config` to check settings and routes, then restart.
Startup checks the actual database.

**Trusted LAN only.** For shared access set `host = "0.0.0.0"` under `[server]`.
Limit inbound access to intended clients. The application leaves the firewall
unchanged. Restart and test the server’s LAN address and port from a client.
HTTP exposes passwords and cookies in transit. For HTTPS-only access use a
trusted HTTPS reverse proxy with a private backend and `secure_cookie = true`
under `[authentication]`. Keep it false for local HTTP.

## Run at startup

Complete setup interactively and stop the desktop server. Use one startup
task under a standard local account with batch logon, read/execute on the
program and Modify on the data folder.

**Upgrading from 1.0.1?** Follow the [offline upgrade steps](../UPGRADE.md)
before copying any data. The online backup command requires 2.0.

**Existing 2.0 task using CMD?** Finish edits, freeze writes and take a
[verified backup](../UPGRADE.md). Note the listener PID as in step 3. Disable
and end the old task, then verify shutdown as in steps 4–5. Windows can
end only the command host and leave its child running. Once stopped,
replace the action in the same task as below. Keep `run-scheduled.cmd`
for compatible scripts. Scheduler needs to control the executable directly.

1. In Task Scheduler choose **Run whether user is logged on or not**
   and an **At startup** trigger. Use **Start a program**. For example,
   if the extracted folder is `C:\Apps\Katalogos`, set these fields.

   | Field | Value |
   | --- | --- |
   | Program/script | `C:\Apps\Katalogos\Katalogos.exe` |
   | Add arguments | `--scheduled` |
   | Start in | `C:\Apps\Katalogos` |

   Use your actual absolute paths. For an external data folder use
   `--scheduled --data-dir "C:\Office Data\Catalog"` in **Add arguments**.
   Never include a password.
2. Allow manual starts, disable the time limit and select **Do not start a
   new instance**. Scheduled runs skip prompts and the browser even when
   `open_browser = true`. Use the executable directly for maintenance.
3. Enable and start the task. Check a known entry. Start again and verify only one
   server. Before stopping, finish edits, freeze writes and take a
   [verified backup](../UPGRADE.md). In Resource Monitor under **Network →
   Listening Ports**, note the PID of `Katalogos.exe` on your configured port.
4. Disable and end the task. Wait up to 45 seconds. If the listener
   remains, check the known entry and the same port and PID again.
   In Task Manager under **Details**, verify the user name matches the
   task account and the image path matches this installation. Only if all
   match and no writes are in progress, use **End task** on that PID.
   This forces the server to stop. If unsure, leave the task disabled and
   contact the administrator.
5. Confirm the process and listener are gone before maintenance or restart.
   Restart only with the direct executable action and check the same record.

## Resolve a problem

- For exit 2 read the console first. Check the data path, write permissions,
  free space and port. Early failures may appear only there. For a failed
  task check its result, stop it and run the same command in a terminal.
- With the server stopped, `Katalogos.exe --set-password` prepares or resets
  credentials locally, including missing or invalid `auth.json` in an otherwise
  complete installation. It creates no database. Restart after a reset.
  All browsers must sign in again.
- After interruption preserve the folder. If only password setup completed,
  verify the destination before confirming creation. Stop every process using
  the folder before inspecting `.starter-setup.lock`. Remove only a confirmed
  abandoned lock. For inconsistent markers or damaged storage, [restore a
  complete set](../UPGRADE.md). Never create markers or discard journals to force startup.
- Give the administrator the **Κωδικός αναφοράς** if shown. Search private
  `logs\application.log` under the data folder and its two older files
  (`.1` and `.2`, rotation at 1 MiB by default). Without a reference use
  the time and action. Check the server console if logging failed.
  If in doubt, verify stored records before retrying.

[License](../LICENSE) · [Developer build and release guide](https://github.com/stef-k/Phone-Catalog/blob/main/docs/configuration.md)
