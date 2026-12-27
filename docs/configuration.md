# Phone Catalog 2.0 development

The rewrite is in progress. This source revision serves the catalog heading
with Greek navigation, a password sign-in page and local Bootstrap assets. It has no records or editing actions yet.
Use a fresh development checkout with disposable data. Keep any installed
1.0.1 catalog and its settings in their original location.

## Run the source checks

Use Windows x64, Python 3.12 and PowerShell from the checkout root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe main.py --set-password
.\.venv\Scripts\python.exe main.py --check-config
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

With the server stopped, enter a disposable password twice when prompted
(12–1024 characters, input hidden). The configuration check needs this setup.
Keep the data directory private. It contains the administrator state in
`auth.json` and rotating diagnostics in `logs/application.log`.

Open [the directory](http://127.0.0.1:5003/) and check that the heading
reads Τηλεφωνικός Κατάλογος. Press Tab and Enter to skip to the main
content. On a narrow screen, expand Εναλλαγή πλοήγησης to see Αρχική,
Θέμα and Είσοδος. Try both themes offline.
Press Ctrl+C to stop the server. Windows CI runs the configuration and
source checks for pull requests and pushes to `feature/catalog-v2` and
`main`. This stage produces no release or deployment package.

## Settings and test data

Startup loads `core/defaults.toml`, then `app/defaults.toml`, then the
installation's `settings.toml`. Later files override individual settings.
The default installation folder is `data/` beside `main.py`. Use
`--data-dir` with an absolute path to a fresh folder to test in isolation.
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
`features.logging=true` and `features.uploads=false`. Invalid overrides
stop every command, including setup. Ordinary reads do not extend the
session. Saving session changes can renew it. An unexpired session can
survive restart. Resetting the password locally and restarting signs
everyone out.

## Network and older installations

The server listens on `127.0.0.1:5003` and leaves the browser closed.
Use `--open-browser` for one interactive run. The catalog ignores old
`KATALOGOS_*` environment variables, `password.txt`, `server.txt` and
`diadromi_basis_dedomenon.txt`. Transfer desired host and port values
explicitly under `[server]` and set a new password.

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
