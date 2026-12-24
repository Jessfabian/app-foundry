"""Task rules and storage. No web framework code here."""

from __future__ import annotations

from datetime import date

from app.db import get_db

STATUSES = ("todo", "doing", "done")
SORTS = {
    "due": "due IS NULL, due, id",
    "title": "title COLLATE NOCASE, id",
    "status": "CASE status WHEN 'todo' THEN 0 WHEN 'doing' THEN 1 ELSE 2 END, due IS NULL, due, id",
    "created": "created_at DESC, id DESC",
}
EDITABLE = ("title", "status", "due")
MAX_TITLE = 300


class TaskError(ValueError):
    """Input that breaks a task rule; the message is safe to show to people."""


def _clean(fields: dict) -> dict:
    cleaned = {}
    for key, value in fields.items():
        if key not in EDITABLE:
            raise TaskError(f"Unknown field: {key}")
        if key == "title":
            if not isinstance(value, str):
                raise TaskError("Title must be text")
            value = value.strip()
            if not value:
                raise TaskError("Title is required")
            if len(value) > MAX_TITLE:
                raise TaskError(f"Title must be at most {MAX_TITLE} characters")
        elif key == "status":
            if not isinstance(value, str) or value not in STATUSES:
                raise TaskError(f"Status must be one of: {', '.join(STATUSES)}")
        elif key == "due":
            value = value or None
            if value is not None:
                try:
                    date.fromisoformat(value)
                except (TypeError, ValueError):
                    raise TaskError("Due date must look like 2027-01-31") from None
        cleaned[key] = value
    return cleaned


def list_tasks(q: str = "", status: str | None = None, sort: str = "due") -> list[dict]:
    if sort not in SORTS:
        raise TaskError(f"Sort must be one of: {', '.join(SORTS)}")
    sql, params = "SELECT * FROM tasks WHERE 1 = 1", []
    if q.strip():
        sql += " AND title LIKE ? ESCAPE '\\'"
        escaped = q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        params.append(f"%{escaped}%")
    if status:
        if status not in STATUSES:
            raise TaskError(f"Status must be one of: {', '.join(STATUSES)}")
        sql += " AND status = ?"
        params.append(status)
    sql += f" ORDER BY {SORTS[sort]}"
    return [dict(row) for row in get_db().execute(sql, params)]


def get_task(id: int) -> dict | None:
    row = get_db().execute("SELECT * FROM tasks WHERE id = ?", (id,)).fetchone()
    return dict(row) if row else None


def create_task(title: str, status: str = "todo", due: str | None = None) -> dict:
    fields = _clean({"title": title, "status": status, "due": due})
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO tasks (title, status, due) VALUES (?, ?, ?)", (fields["title"], fields["status"], fields["due"])
    )
    conn.commit()
    return get_task(cursor.lastrowid)


def update_task(id: int, **fields) -> dict:
    """Change some fields of a task. Raises LookupError if it does not exist."""
    if get_task(id) is None:
        raise LookupError(f"Task {id} not found")
    cleaned = _clean(fields)
    if cleaned:
        assignments = ", ".join(f"{key} = ?" for key in cleaned)
        conn = get_db()
        conn.execute(f"UPDATE tasks SET {assignments} WHERE id = ?", (*cleaned.values(), id))
        conn.commit()
    return get_task(id)


def delete_task(id: int) -> None:
    """Remove a task. Raises LookupError if it does not exist."""
    conn = get_db()
    if conn.execute("DELETE FROM tasks WHERE id = ?", (id,)).rowcount == 0:
        raise LookupError(f"Task {id} not found")
    conn.commit()


def summary() -> dict[str, int]:
    """Task counts per status, plus `total` and `overdue` (open tasks due before today)."""
    counts = {status: 0 for status in STATUSES}
    conn = get_db()
    for row in conn.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"):
        counts[row["status"]] = row["n"]
    counts["total"] = sum(counts[s] for s in STATUSES)
    counts["overdue"] = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE status != 'done' AND due IS NOT NULL AND due < ?",
        (date.today().isoformat(),),
    ).fetchone()[0]
    return counts
