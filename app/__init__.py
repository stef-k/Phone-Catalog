"""Phone Catalog application registration."""

from core.config import ConfigError
from core.locales import ENGLISH
from core.presentation import require_templates

from .directory import directory
from .editor import add, delete, edit
from .export import export_excel
from .recovery import http_error, preserve_head_session, protected
from .storage import validate_managed


def require_catalog_settings(values, messages):
    """Check effective settings before command side effects and route registration."""
    for section, key, required in (
        ("app", "locale", "el"),
        ("features", "authentication", True),
        ("authentication", "mode", "password"),
        ("authentication", "require_login", False),
        ("features", "logging", True),
        ("features", "database", True),
        ("database", "confirm_creation", True),
        ("features", "uploads", False),
    ):
        if values[section][key] != required:
            raise ConfigError(f"Αφαιρέστε τη ρύθμιση {section}.{key} από το settings.toml.")
    if values["logging"]["level"] not in ("INFO", "DEBUG"):
        raise ConfigError("Επιλέξτε INFO ή DEBUG για το logging.level στο settings.toml.")

    # The starter permits partial translations and fills gaps with English.
    for key, english in ENGLISH.items():
        if key.startswith(("nav.", "auth.", "form.", "confirm.", "error.")) and messages.get(key, english) == english:
            raise ConfigError(f"Επαναφέρετε το app/locales/el.toml. Λείπει η μετάφραση {key}.")


def register(app):
    """Validate recovered storage before serving. Fresh creation follows registration."""
    register_routes(app)
    database = app.extensions["starter_database"]
    if database.path.exists() or database.marker.exists():
        validate_managed(database)


def register_routes(app):
    """Register the same routes for startup and storage-free configuration checks."""
    require_catalog_settings(app.config["STARTER_SETTINGS"], app.extensions["starter_messages"])
    require_templates(app, "directory.html", "starter_login.html", "contact.html", "contact_recovery.html",
                      "components/confirm.html", "error_summary.html", "export_error.html")
    app.add_url_rule("/", view_func=protected(directory))
    app.add_url_rule("/export-to-excel", view_func=protected(export_excel))
    app.add_url_rule("/add", view_func=protected(add), methods=("GET", "POST"))
    app.add_url_rule("/edit/<raw_id>", view_func=protected(edit), methods=("GET", "POST"))
    app.add_url_rule("/delete/<raw_id>", view_func=protected(delete), methods=("POST",))
    app.after_request(preserve_head_session)
    for status in (400, 403, 404, 405, 413):
        app.register_error_handler(status, http_error)
