"""Phone Catalog application registration."""
from flask import render_template

from core.presentation import require_templates


def register(app):
    require_templates(app, "directory.html")

    @app.get("/")
    def directory():
        return render_template("directory.html")
