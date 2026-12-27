# Phone Catalog 2.0 development

The rewrite is in progress. This source revision serves the catalog heading
with the local Bootstrap layout. It has no records or editing actions yet.
Use a fresh development checkout with disposable data. Keep any installed
1.0.1 catalog and its settings in their original location.

## Run the source checks

Use Windows x64, Python 3.12 and PowerShell from the checkout root.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe main.py --check-config
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

Open [the directory](http://127.0.0.1:5003/) and check that the heading
reads Τηλεφωνικός Κατάλογος and the theme selector works offline.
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
