"""SQLite persistence for projects and event logs.

Each project is a self-contained event log. The database is a single file
(valoric.db) in the project root. This is the persistence kernel that lets
the workbench support 1000s of projects — each one a frozen ledger on disk.

Schema:
    projects(id, name, created_at, updated_at)
    events(project_id, seq, event_json, created_at)

The event log is the source of truth. The folded document is a pure
reconstruction from the log — so persistence is just append + read.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "valoric.db")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create the schema if it doesn't exist. Idempotent."""
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                seq INTEGER NOT NULL,
                event_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_events_project_seq
                ON events(project_id, seq);
            """
        )


# ------------------------------------------------------------------
# Project CRUD
# ------------------------------------------------------------------
def create_project(name: str) -> str:
    """Create a new project. Returns the project id."""
    pid = str(uuid.uuid4())[:12]
    now = _now()
    with _conn() as c:
        c.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (pid, name, now, now),
        )
    return pid


def list_projects() -> list[dict]:
    """List all projects, newest first. Uses rowid as tiebreaker for same-second projects."""
    with _conn() as c:
        rows = c.execute(
            "SELECT id, name, created_at, updated_at FROM projects ORDER BY updated_at DESC, rowid DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_project(project_id: str) -> dict | None:
    """Get one project by id."""
    with _conn() as c:
        row = c.execute(
            "SELECT id, name, created_at, updated_at FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
    return dict(row) if row else None


def rename_project(project_id: str, name: str) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE projects SET name = ?, updated_at = ? WHERE id = ?",
            (name, _now(), project_id),
        )


def delete_project(project_id: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM events WHERE project_id = ?", (project_id,))
        c.execute("DELETE FROM projects WHERE id = ?", (project_id,))


# ------------------------------------------------------------------
# Generated layout saving (for generative UI subsystem)
# ------------------------------------------------------------------
def _init_gen_table() -> None:
    """Ensure the generated_projects table exists."""
    with _conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS generated_projects (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                title TEXT NOT NULL,
                prompt TEXT,
                layout_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def save_generated_project(
    title: str, prompt: str, layout_json: str, user_id: str = ""
) -> str:
    """Save a generated layout. Returns the project id."""
    _init_gen_table()
    pid = str(uuid.uuid4())[:12]
    with _conn() as c:
        c.execute(
            "INSERT INTO generated_projects (id, user_id, title, prompt, layout_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, user_id, title, prompt, layout_json, _now()),
        )
    return pid


def list_generated_projects(user_id: str = "") -> list[dict]:
    """List generated projects, newest first."""
    _init_gen_table()
    with _conn() as c:
        if user_id:
            rows = c.execute(
                "SELECT id, user_id, title, prompt, created_at FROM generated_projects WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        else:
            rows = c.execute(
                "SELECT id, user_id, title, prompt, created_at FROM generated_projects ORDER BY created_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def get_generated_project(project_id: str) -> dict | None:
    """Get one generated project by id."""
    _init_gen_table()
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM generated_projects WHERE id = ?", (project_id,)
        ).fetchone()
    return dict(row) if row else None


def delete_generated_project(project_id: str) -> None:
    """Delete a generated project."""
    _init_gen_table()
    with _conn() as c:
        c.execute("DELETE FROM generated_projects WHERE id = ?", (project_id,))


def touch_project(project_id: str) -> None:
    """Update the project's updated_at timestamp."""
    with _conn() as c:
        c.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (_now(), project_id),
        )


# ------------------------------------------------------------------
# Event log persistence
# ------------------------------------------------------------------
def append_event(project_id: str, event: dict) -> int:
    """Append one event to a project's log. Returns the seq number."""
    seq = 0
    with _conn() as c:
        row = c.execute(
            "SELECT COALESCE(MAX(seq), -1) + 1 FROM events WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        seq = row[0] if row else 0
        c.execute(
            "INSERT INTO events (project_id, seq, event_json, created_at) VALUES (?, ?, ?, ?)",
            (project_id, seq, json.dumps(event), _now()),
        )
    return seq


def load_events(project_id: str) -> list[dict]:
    """Load all events for a project in seq order."""
    with _conn() as c:
        rows = c.execute(
            "SELECT event_json FROM events WHERE project_id = ? ORDER BY seq",
            (project_id,),
        ).fetchall()
    return [json.loads(r["event_json"]) for r in rows]


def clear_events(project_id: str) -> None:
    """Delete all events for a project (used by new_project/reset)."""
    with _conn() as c:
        c.execute("DELETE FROM events WHERE project_id = ?", (project_id,))


def event_count(project_id: str) -> int:
    with _conn() as c:
        row = c.execute(
            "SELECT COUNT(*) FROM events WHERE project_id = ?",
            (project_id,),
        ).fetchone()
    return row[0] if row else 0


# ------------------------------------------------------------------
# Bootstrap
# ------------------------------------------------------------------
def ensure_default_project() -> tuple[str, str]:
    """If no projects exist, create a default one. Returns (id, name)."""
    init_db()
    projects = list_projects()
    if projects:
        return projects[0]["id"], projects[0]["name"]
    pid = create_project("My First Project")
    return pid, "My First Project"
