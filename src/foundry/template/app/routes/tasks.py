"""Tasks screen."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from app.services import tasks

bp = Blueprint("tasks", __name__)


@bp.get("/tasks")
def page():
    q = request.args.get("q", "")
    status = request.args.get("status") or None
    sort = request.args.get("sort", "due")
    if status not in (None, *tasks.STATUSES):
        status = None
    if sort not in tasks.SORTS:
        sort = "due"
    return render_template(
        "pages/tasks.html",
        tasks=tasks.list_tasks(q=q, status=status, sort=sort),
        q=q,
        status=status,
        sort=sort,
        statuses=tasks.STATUSES,
    )
