"""SQLite storage. Framework-free so services and tests can use it directly."""

from __future__ import annotations

import os
import sqlite3
import sys
import threading
from pathlib import Path

APP_SLUG = "__APP_SLUG__"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'doing', 'done')),
    due TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

_local = threading.local()
_path: Path | None = None


def default_path() -> Path:
    """Where the app keeps its data for real use (never used in check mode)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path.home() / ".local" / "share"
    return base / APP_SLUG / "app.db"


def connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init(path: Path) -> None:
    """Point the app at a database file and make sure the schema exists."""
    global _path
    close()
    path.parent.mkdir(parents=True, exist_ok=True)
    _path = path
    with connect(path) as conn:
        conn.executescript(SCHEMA)
    conn.close()


def get_db() -> sqlite3.Connection:
    """Connection for the current thread, opened on first use."""
    if _path is None:
        raise RuntimeError("Database not initialised; call db.init(path) first")
    conn = getattr(_local, "conn", None)
    if conn is None or getattr(_local, "path", None) != _path:
        conn = connect(_path)
        _local.conn, _local.path = conn, _path
    return conn


def close(_exc: BaseException | None = None) -> None:
    """Close the current thread's connection, if any."""
    conn = getattr(_local, "conn", None)
    if conn is not None:
        conn.close()
        _local.conn = None
