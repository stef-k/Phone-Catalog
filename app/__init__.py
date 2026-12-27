"""Phone Catalog application registration."""
from flask import render_template

from core.config import ConfigError
from core.locales import ENGLISH
from core.presentation import require_templates


def require_catalog_settings(values, messages):
    """Check effective settings before command side effects and route registration."""
    for section, key, required in (
        ("app", "locale", "el"),
        ("features", "authentication", True),
        ("authentication", "mode", "password"),
        ("authentication", "require_login", False),
        ("features", "logging", True),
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
    require_catalog_settings(app.config["STARTER_SETTINGS"], app.extensions["starter_messages"])
    require_templates(app, "directory.html")

    @app.get("/")
    def directory():
        return render_template("directory.html")
