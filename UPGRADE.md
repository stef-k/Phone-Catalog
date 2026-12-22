# Phone Catalog 1.0.1

This maintenance version does not migrate or replace the database. Short name and phone number are required; full title, location and comments are optional.

## Upgrade on Windows

1. Stop the old catalog server (or scheduled task). Make a backup of the entire existing deployment and database. Do not copy a live SQLite database.
2. Extract the new ZIP into a **new folder**. Do not run it before setting up the existing database and administrator password.
3. Keep your existing database path, server configuration and administrator password. Copy the existing configuration files (`diadromi_basis_dedomenon.txt`, `server.txt`, `password.txt`) into the new folder as applicable, or keep the existing environment variables. If the database was next to the executable, copy the stopped, backed-up database into the new folder, including its matching WAL file if one exists. If it is at an external path, keep that path and do not duplicate or overwrite it.
4. Start `run.cmd` and confirm the catalog loads. For scheduled service, update the task to point to the new `run-scheduled.cmd` after verification. Reconnect as administrator; prior sessions are invalidated on restart by default.
5. The release intentionally does not distribute a database, credentials, or deployment-specific configuration. To roll back, stop the new server and restore the old deployment without discarding changes made since the upgrade.

The app accepts `KATALOGOS_DB_PATH`, `KATALOGOS_ADMIN_PASSWORD`, `KATALOGOS_HOST` and `KATALOGOS_PORT` as before. Optionally set a securely generated `KATALOGOS_SECRET_KEY` for stable sessions across process restarts. Do not reuse the previous fixed placeholder. Without the variable a fresh random signing key is generated at startup.

## Changes

- Allow optional fields to be blank during creation and editing.
- Validate mandatory fields on the server and preserve submitted values after errors.
- Report missing/deleted entries accurately.
- Protect mutating requests with a session-specific CSRF token; deletion and logout use POST.
- Show a visible wrong-password error, use a random session key by default, close database connections and fail safely if the catalog is unavailable.
- Search only data columns, respond to pasted input, and keep exported strings as literal text.
