import logging
import os
import sys

from flask import Flask

from .config import Config
from .extensions import db, migrate


def create_app(overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config())
    app.config.update(overrides or {})
    app.json.sort_keys = False

    logging.basicConfig(
        stream=sys.stdout, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    logging.getLogger("app").setLevel(app.config["LOG_LEVEL"])

    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {}
        os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401  (register tables)
    from .routes import register_blueprints
    from .utils.responses import register_error_handlers

    register_blueprints(app)
    register_error_handlers(app)
    return app
