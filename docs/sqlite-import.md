# Move a legacy catalog into a new installation

Use this offline procedure for a stopped 1.0.1 SQLite catalog or **verified**
output from the [standalone Access converter](../migration/README.md)
or the original Python script. Rehearse with disposable copies first.
For managed 2.0 backups use [restore](windows-operation.md#rehearse-restore-and-upgrade)
with matching configuration and markers instead.

## Prepare a complete source

1. Stop both catalog versions, scheduled tasks and all other writers.
   Back up the entire old deployment and any external database. Leave
   the originals untouched.
2. Locate the old database. In 1.0.1, check `KATALOGOS_DB_PATH` first,
   then `DATABASE_PATH` in `diadromi_basis_dedomenon.txt`, then
   `katalogos.sqlite` beside the old executable.
3. For SQLite, copy the stopped main file **and all its matching sidecars**
   (`-wal`, `-shm`, `-journal` if present) together to a private, writable,
   local staging folder. Keep their names. Check the set against the original.
   A missing WAL can silently lose recent records even when integrity checks
   pass. Never copy a live main file alone. SQLite may update working
   sidecars in either folder during import.
4. For Access, follow the [bilingual migration guide](../migration/README.md).
   Use a copy of the closed MDB. Check for unique integer
   IDs with no NULLs before conversion. SQLite can silently assign missing
   IDs. Use only a successful conversion in a fresh folder and compare count,
   complete ID set and all five fields by ID against Access before proceeding.
   Discard failed output. The import command reads only the resulting SQLite
   file and requires no Access driver.

## Initialize and import

From the checkout root in PowerShell, use the [source environment](configuration.md).
Choose a separate, new local data directory. Keep both paths absolute and
avoid symbolic links, network drives and aliases.

```powershell
.\.venv\Scripts\python.exe main.py --data-dir "C:\Catalog Test\New"
```

Check the proposed empty database path, approve with `y` or `yes`, and set
a new administrator password. Keep the installation on loopback. Once it
starts, press Ctrl+C and confirm shutdown. Do not copy old credentials,
settings or the old database into this folder.

```powershell
.\.venv\Scripts\python.exe main.py --import-sqlite "C:\Catalog Test\Stage\katalogos.sqlite" --data-dir "C:\Catalog Test\New"
$LASTEXITCODE
```

Use exactly these two options once each in either order. The packaged
command uses `Katalogos.exe` in place of `.\.venv\Scripts\python.exe main.py`.
Import runs without prompts, setup or a server. It validates both databases,
the initialized destination and the exact six-column schema. It requires a
legacy source with zero application ID and version and an empty destination.
It copies signed IDs and text or NULL unchanged, verifies every row by ID
and checks integrity before committing. A valid empty source imports zero
rows. A populated destination always stops the command.

## Check the result before cutover

- **Exit 0** reports the committed row count and full destination path.
  Check both. Reopen using the first command and verify the imported records
  against the source. Stop again and create a verified backup before enabling
  access or scheduling.

  ```powershell
  .\.venv\Scripts\python.exe main.py --backup --data-dir "C:\Catalog Test\New" --non-interactive
  ```

  Check for exit 0 and a new snapshot in `New\backups`. Preserve the matching
  settings, credentials, markers and application alongside it privately.
- **Exit 2 or interruption** means stop and inspect. Errors before commit
  roll back. If confirmation was lost the import may already have committed.
  Inspect the destination count, IDs and fields before retrying. Never
  empty or overwrite a database to retry. Check folder permissions, the
  configured filename and locks. Follow the [setup recovery instructions](configuration.md)
  for an abandoned lock. For unreadable, incomplete or inconsistent inputs,
  start with a verified complete backup in a fresh staging folder.
- **Rollback** before new writes means stopping 2.0 and returning to the
  preserved old deployment. After new writes, keep both databases and
  reconcile changes before reverting. Never overwrite either copy.
