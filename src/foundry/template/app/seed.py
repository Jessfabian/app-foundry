"""Demo data for each check scenario.

One function per scenario. Every screen adds its rows to every scenario,
above the `# foundry:seed:end` line, so `foundry check` sees each screen
empty, with one row, with many rows and with messy data.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

SCENARIOS = ("empty", "one", "many", "messy")

_BASE_DAY = date(2027, 1, 4)
_STATUSES = ("todo", "doing", "done")
_VERBS = ("Review", "Draft", "Update", "Plan", "Check", "Prepare", "Send", "Organise")
_NOUNS = ("budget", "roadmap", "invoice", "onboarding notes", "team survey", "release notes", "contract", "agenda")


def _add_tasks(conn: sqlite3.Connection, rows: list[tuple[str, str, str | None]]) -> None:
    conn.executemany("INSERT INTO tasks (title, status, due) VALUES (?, ?, ?)", rows)


def seed_empty(conn: sqlite3.Connection) -> None:
    pass
    # foundry:seed:end


def seed_one(conn: sqlite3.Connection) -> None:
    _add_tasks(conn, [("Plan the first week", "todo", _BASE_DAY.isoformat())])
    # foundry:seed:end


def seed_many(conn: sqlite3.Connection) -> None:
    _add_tasks(
        conn,
        [
            (
                f"{_VERBS[i % len(_VERBS)]} {_NOUNS[(i // len(_VERBS)) % len(_NOUNS)]} #{i + 1}",
                _STATUSES[i % len(_STATUSES)],
                (_BASE_DAY + timedelta(days=i % 90)).isoformat() if i % 7 else None,
            )
            for i in range(1200)
        ],
    )
    # foundry:seed:end


def seed_messy(conn: sqlite3.Connection) -> None:
    long_title = ("Follow up with the regional office about the quarterly figures and " * 6)[:300]
    rows: list[tuple[str, str, str | None]] = [
        (long_title, "todo", None),
        ("<script>alert('x')</script> imported from spreadsheet", "doing", None),
        ("🚀 Launch day 🎉 — prep slides ✅", "todo", _BASE_DAY.isoformat()),
        ("Überprüfung der Verträge · 契約の確認 · مراجعة العقود", "done", None),
        ("x", "todo", "1999-12-31"),
        ("Supercalifragilisticexpialidocious_without_any_spaces_at_all_" * 3, "doing", None),
    ]
    rows += [(f"{long_title[: 290]} {i:03d}", _STATUSES[i % 3], None) for i in range(24)]
    _add_tasks(conn, rows)
    # foundry:seed:end


_SEEDERS = {"empty": seed_empty, "one": seed_one, "many": seed_many, "messy": seed_messy}


def apply(conn: sqlite3.Connection, name: str) -> None:
    """Fill a fresh database with the rows for scenario `name`."""
    if name not in _SEEDERS:
        raise ValueError(f"Unknown scenario {name!r}; choose one of: {', '.join(SCENARIOS)}")
    _SEEDERS[name](conn)
    conn.commit()
