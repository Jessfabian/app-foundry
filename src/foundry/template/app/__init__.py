"""__APP_NAME__ — Flask application factory."""

from __future__ import annotations

import atexit
import os
import signal
import sys
import tempfile
import threading
import time
from pathlib import Path

from flask import Flask, redirect, url_for

from app import db, seed

APP_NAME = "__APP_NAME__"
APP_SLUG = "__APP_SLUG__"
STALE_SECONDS = 24 * 60 * 60


def _flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes")


def _temp_database(scenario: str) -> Path:
    """A throwaway database filled with a check scenario; deleted when the process exits."""
    folder = Path(tempfile.gettempdir()) / "foundry-check"
    folder.mkdir(exist_ok=True)
    for stale in folder.glob("*.db"):  # left behind by killed processes
        try:
            if time.time() - stale.stat().st_mtime > STALE_SECONDS:
                stale.unlink()
        except OSError:  # removed by another run, or still open on Windows
            pass
    handle, name = tempfile.mkstemp(prefix=f"{scenario}-", suffix=".db", dir=folder)
    os.close(handle)
    path = Path(name)
    atexit.register(path.unlink, missing_ok=True)
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so atexit runs when `check` stops us
    db.init(path)
    conn = db.connect(path)
    try:
        seed.apply(conn, scenario)
    finally:
        conn.close()
    return path


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        APP_NAME=APP_NAME,
        APP_SLUG=APP_SLUG,
        FOUNDRY_CHECK=_flag("FOUNDRY_CHECK"),
        FOUNDRY_SCENARIO=os.environ.get("FOUNDRY_SCENARIO", "one"),
        STATIC_DEMO=_flag("FOUNDRY_STATIC_EXPORT"),
        DATABASE=None,
    )
    app.config.update(config or {})

    if app.config["DATABASE"]:
        db.init(Path(app.config["DATABASE"]))
    elif app.config["FOUNDRY_CHECK"]:
        app.config["DATABASE"] = str(_temp_database(app.config["FOUNDRY_SCENARIO"]))
    else:
        path = db.default_path()
        db.init(path)
        app.config["DATABASE"] = str(path)
    app.teardown_appcontext(db.close)

    @app.context_processor
    def _globals() -> dict:
        return {
            "app_name": app.config["APP_NAME"],
            "app_slug": app.config["APP_SLUG"],
            "static_demo": app.config["STATIC_DEMO"],
        }

    @app.get("/")
    def index():
        return redirect(url_for("tasks.page"))

    # foundry:blueprints
    from app.routes.api import bp as api_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.tasks import bp as tasks_bp

    app.register_blueprint(api_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(tasks_bp)
    # foundry:blueprints:end

    return app
