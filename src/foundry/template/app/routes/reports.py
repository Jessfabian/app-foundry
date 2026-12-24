"""Reports screen."""

from __future__ import annotations

from flask import Blueprint, render_template

from app.services import tasks

bp = Blueprint("reports", __name__)


@bp.get("/reports")
def page():
    return render_template("pages/reports.html", summary=tasks.summary())
