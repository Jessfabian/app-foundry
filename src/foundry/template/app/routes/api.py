"""JSON API used by the screens for changes."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.services import tasks

bp = Blueprint("api", __name__, url_prefix="/api")


def _error(message: str, status: int):
    return jsonify({"error": message}), status


def _body() -> dict | None:
    """The request's JSON object, or None if the body is missing or not an object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


@bp.get("/tasks")
def list_tasks():
    try:
        items = tasks.list_tasks(
            q=request.args.get("q", ""),
            status=request.args.get("status") or None,
            sort=request.args.get("sort", "due"),
        )
    except tasks.TaskError as exc:
        return _error(str(exc), 400)
    return jsonify(items)


@bp.post("/tasks")
def create_task():
    data = _body()
    if data is None:
        return _error("Send the task as a JSON object", 400)
    try:
        task = tasks.create_task(
            title=data.get("title", ""), status=data.get("status", "todo"), due=data.get("due")
        )
    except tasks.TaskError as exc:
        return _error(str(exc), 400)
    return jsonify(task), 201


@bp.patch("/tasks/<int:id>")
def update_task(id: int):
    fields = _body()
    if fields is None:
        return _error("Send the changes as a JSON object", 400)
    if "id" in fields:
        return _error("Unknown field: id", 400)
    try:
        task = tasks.update_task(id, **fields)
    except LookupError as exc:
        return _error(str(exc), 404)
    except tasks.TaskError as exc:
        return _error(str(exc), 400)
    return jsonify(task)


@bp.delete("/tasks/<int:id>")
def delete_task(id: int):
    try:
        tasks.delete_task(id)
    except LookupError as exc:
        return _error(str(exc), 404)
    return "", 204
