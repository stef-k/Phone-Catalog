"""Run Phone Catalog from source or the Windows package."""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from app import register_routes, require_catalog_settings
from app.legacy_import import import_sqlite
from app.storage import check_installation, check_location, validate_managed
from core.bootstrap import create_app
from core.config import ConfigError, example_text, load_settings
from core.console import announce
from core.server import run
from core.security import prompt_password
from core.database import Database
from core.setup import reserve_setup


def _parse_args(argv):
    argv = sys.argv[1:] if argv is None else argv
    importing = any(arg.partition("=")[0] == "--import-sqlite" for arg in argv)
    parser = argparse.ArgumentParser(description="Phone Catalog", allow_abbrev=False, add_help=not importing)
    parser.add_argument("--import-sqlite", action="append", type=Path, help="Import a stopped legacy copy offline")
    if importing:
        parser.add_argument("--data-dir", action="append", type=Path, required=True)
        args = parser.parse_args(argv)
        if (len(args.import_sqlite) != 1 or len(args.data_dir) != 1
                or not args.import_sqlite[0].is_absolute() or not args.data_dir[0].is_absolute()):
            parser.error("Χρησιμοποιήστε μία φορά κάθε επιλογή με απόλυτη διαδρομή.")
        return args

    parser.add_argument("--data-dir", type=Path, help="Absolute path for settings and persistent data")
    parser.add_argument("--non-interactive", action="store_true", help="Suppress prompts and browser launch")
    parser.add_argument("--scheduled", action="store_true", help="Serve unattended from Task Scheduler")
    browser = parser.add_mutually_exclusive_group()
    browser.add_argument("--open-browser", action="store_const", const=True,
                         help="Open the browser for this server run only (interactive only)")
    browser.add_argument("--no-browser", dest="open_browser", action="store_const", const=False,
                         help="Skip browser launch for this server run only")
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument("--check-config", action="store_true", help="Validate startup without creating files or starting server")
    commands.add_argument("--set-password", action="store_true", help="Set or rotate the password locally while the server is stopped")
    commands.add_argument("--backup", action="store_true", help="Back up the catalog database")
    args = parser.parse_args(argv)
    maintenance = args.check_config or args.set_password or args.backup
    if args.scheduled and maintenance:
        parser.error("--scheduled is only available when starting the server")
    args.non_interactive = args.non_interactive or args.scheduled
    if args.open_browser is not None and maintenance:
        parser.error("--open-browser and --no-browser are only available when starting the server")
    if args.non_interactive and args.open_browser:
        parser.error("--open-browser conflicts with --non-interactive or --scheduled")
    if args.non_interactive and args.set_password:
        parser.error("--set-password requires interactive input")
    return args


def main(argv: list[str] | None = None) -> int:
    # Redirected Windows output may use a legacy code page, unlike a modern
    # console. Report paths safely without a UnicodeEncodeError.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not getattr(stream, "closed", False):
            stream.reconfigure(errors="backslashreplace")
    args = _parse_args(argv)
    if args.import_sqlite:
        return import_sqlite(args.import_sqlite[0], args.data_dir[0])
    try:
        program_dir = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
        settings = load_settings(data_dir=args.data_dir or program_dir / "data")
        check_location(settings, None if args.data_dir else program_dir)
    except (ConfigError, OSError) as exc:
        announce(f"Διατηρήστε τα αρχεία. Ελέγξτε το settings.toml και τα δικαιώματα του φακέλου δεδομένων. {exc}", error=True)
        return 2
    try:
        require_catalog_settings(settings.values, settings.messages)
        if args.set_password:
            with reserve_setup(settings, password_only=True):
                check_installation(settings, password_only=True)
                prompt_password(settings)
            announce("Password set. Restart the server to apply it and invalidate prior sessions.")
        elif args.backup:
            check_installation(settings)
            database = Database(settings)
            validate_managed(database)
            announce(f"Verified business backup: {database.backup()}")
        elif args.check_config:
            example_text(settings.defaults, root=settings.resource_dir)
            create_app(settings, check_only=True, register=register_routes)
            announce("Configuration and routes are valid.")
        else:
            check_installation(settings)
            run(settings, allow_prompt=not args.non_interactive, open_browser=args.open_browser)
    except (ConfigError, OSError, sqlite3.Error) as exc:
        cause = getattr(exc, "sqlite_errorname", "SQLite") if isinstance(exc, sqlite3.Error) else str(exc)
        if args.backup:
            announce(f"Το αντίγραφο ασφαλείας απέτυχε: {cause}\n"
                     "Κρατήστε το προηγούμενο αντίγραφο. Ελέγξτε τη διαδρομή, τον χώρο και τα δικαιώματα.",
                     error=True)
            return 2
        announce(f"Η εκκίνηση απέτυχε: {cause}\n"
                 "Διατηρήστε τα αρχεία. Ελέγξτε τη θύρα και τον φάκελο δεδομένων πριν δοκιμάσετε ξανά. "
                 "Επαναφέρετε πλήρες επαληθευμένο αντίγραφο ή επιλέξτε νέο εγγράψιμο φάκελο με --data-dir.",
                 error=True)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
