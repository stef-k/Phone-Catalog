# Operate one Windows catalog

Use these instructions with the 2.0 Windows package. For source checks,
replace `Katalogos.exe` with `python main.py` from the checkout. The CMD
launchers require the packaged executable. To move a 1.0.1 database or
an Access copy, follow [legacy import](sqlite-import.md) instead of the
managed restore procedure below.

## Choose a private data folder

Both launchers use `data\` beside `Katalogos.exe`, even when run by
different accounts or from another working folder. With a read-only
program folder, create a private writable local directory and pass its
absolute path to **every** command, including both launchers. These
examples use Command Prompt in the extracted program folder.

```bat
run.cmd --data-dir "C:\Office Data\Κατάλογος"
```

Complete setup interactively. Check the printed database path before
approving creation. Για δημιουργία κενής βάσης πληκτρολογήστε μόνο
`y` ή `yes`. Τα `ν` και `ναι` ακυρώνουν τη δημιουργία.
Set the administrator password twice. The console prints the active
folder and URL. Verify the directory and sign in before scheduling.
See [settings and password recovery](configuration.md#password-setup-and-recovery)
for interrupted setup, abandoned locks and exit code 2.

## Start and stop

- Double-click `run.cmd` for the default folder. It opens the local URL
  once after successful setup and pauses on failure. If no browser opens,
  use the printed URL yourself. The default is `http://127.0.0.1:5003/`.
  When listening on all IPv4 interfaces the browser still uses loopback.
- Direct `Katalogos.exe` uses `[server]` setting `open_browser` (default
  `false`). Set it to `true` for automatic opening. Direct `--open-browser`
  or `--no-browser` overrides that setting for one run.
- `run-scheduled.cmd` passes `--scheduled`. This is equivalent to serving
  with `--non-interactive`. Both require completed setup and suppress the
  browser even if enabled in settings. Neither accepts `--open-browser`.
  Use the executable directly for maintenance. `--scheduled` is for
  serving only.
- Closing the browser leaves the server running. In the server console
  press Ctrl+C to stop. Verify that the port no longer responds before
  switching to scheduled operation or restarting. A busy port stops
  startup. Run only one server per folder, even on different ports.

Both launchers return the child exit code. If the executable is missing,
extract the complete package again into a fresh program folder. Preserve
the old data. On startup failures check the console, the task result and
[private diagnostics](configuration.md). Early failures may have no log.

## Configure Task Scheduler manually

If an old task starts CMD, finish edits, freeze writes and take a verified
backup. Note the listener PID as in step 4, then disable and end the old
task. Windows may leave the child server running after ending CMD. Follow
steps 5–6 to verify shutdown before changing the existing action. Keep
`run-scheduled.cmd` for scripts. Scheduler must control the server directly.

1. Use a standard local account with **Log on as a batch job**, read and
   execute access to the program and **Modify** permission on the private
   data directory. Restrict data access to operating accounts and
   administrators. Keep passwords out of command arguments.
2. In Task Scheduler choose **Create Task**, **Run whether user is logged
   on or not**, and an **At startup** trigger. Use **Start a program**
   with the absolute path to `Katalogos.exe` as **Program/script** and
   the program folder as **Start in**. Set **Add arguments** to `--scheduled`.
   For an external data folder use `--scheduled --data-dir "C:\Office Data\Κατάλογος"`
   with the same absolute path as the desktop. Update the action after a move.
3. Allow manual starts, disable the execution time limit, and select
   **Do not start a new instance**. This only prevents duplicate starts
   of this task. Stop any desktop server first.
4. Run the task. Confirm the expected `Katalogos.exe` process and directory
   response, including a known record. Run it again and verify there is
   still one server. Finish all edits, freeze writes, take a verified backup
   and note the listener PID for the configured port in Resource Monitor.
5. Disable and end the task. Wait up to 45 seconds. If the listener remains,
   confirm the known entry and recheck the same port and PID. In Task
   Manager → **Details**, check **User name** and **Image path name** against
   the task account and this installation. Only if all checks match and
   writes remain stopped, use **End task** on that PID. This is a forced
   stop. If identity is uncertain, keep the task disabled and investigate.
6. Confirm the process and listener are gone before maintenance or restart.
   Enable and start only the direct executable task, then recheck the directory. If a run
   fails, stop it before reproducing the exact unattended command in a terminal.

## Back up and verify

To take an online business snapshot, run

```bat
Katalogos.exe --backup --data-dir "C:\Office Data\Κατάλογος" --non-interactive
```

Require exit 0 and a new `backups\<stem>-<UTC>-<suffix>.sqlite` at the
printed path. The command starts no server. For a daily backup use a
separate task under the same account with overlapping runs disabled.
After a missed run, error or missing output, keep the last good set,
check the path, free space and permissions, then retry. No automatic
pruning takes place. Monitor space and protect full sets off the host.

Separately save the matching program package, `settings.toml`, `auth.json`,
`.initialized`, `.auth-initialized` and `.database-initialized`. Include
the snapshot with these private files. A database alone cannot restore
the installation. Keep settings and credentials stable while collecting
the set.

## Rehearse restore and upgrade

1. In a **new empty private folder**, restore the matching settings,
   credentials and three markers. Copy the verified snapshot under
   `database.filename` (normally `katalogos.sqlite`). Leave old journals
   behind. Never run `--import-sqlite` on a managed backup.
2. On that copy only, set loopback and an unused port. If using
   `secure_cookie = true`, test via HTTPS or temporarily set it to
   `false` on the isolated loopback copy. Start the new package against
   that folder. Startup checks identity, schema and integrity. Verify
   directory, sign-in, exact IDs and all field values against the recovery
   point. Use a database comparison for exact NULL and line-ending checks.
3. Download Excel and verify the complete directory. Known unsupported
   source values may give a documented 422 with no download. Verify exact
   data in that case and exercise a compatible export separately. Stop on
   any unexplained error or mismatch.
4. For final cutover stop both tasks and all writers. Preserve the whole
   old installation. Make a **fresh** verified set including the latest
   rows. Restore that set into a new empty data path, leaving the rehearsal
   copy separate. Repeat the checks against the stopped source, including
   a record added after rehearsal if applicable.
5. With the new server stopped, rotate the restored password locally with
   `Katalogos.exe --set-password` and the same data override. This
   invalidates restored signing state. Switch both launcher and task paths
   together, including external data arguments. Restore the intended
   settings and verify login over the intended connection, including HTTPS
   where configured, before admitting users.

If verification fails before new writes, stop the new instance and return
to the untouched old program and data together. After new writes, preserve
both installations and reconcile every accepted change before reverting.
Never run old binaries against migrated data.
