"""Email-based authentication for Valoric Studio.

Simple auth system with SQLite-backed user storage.
Uses bcrypt if available, falls back to SHA-256 with per-user salt.

Schema (in pb_data/data.db):
    users(id TEXT PK, email TEXT UNIQUE, password_hash TEXT,
          created_at TEXT, plan TEXT, generations_count INT)
"""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Optional

import reflex as rx

try:
    import bcrypt

    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False

from valoric_reflex.landing import (
    ACCENT,
    ACCENT_LIGHT,
    ALIVE,
    BG,
    BORDER,
    DANGER,
    GOLEM,
    R_FULL,
    R_L,
    R_M,
    SURFACE,
    SURFACE_2,
    SURFACE_3,
    TEXT,
    TEXT_DIM,
    TEXT_FAINT,
)

_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "pb_data", "data.db"
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_auth_db() -> None:
    """Create the users table if it doesn't exist, add missing columns.
    Idempotent — safe to call on every request."""
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                plan TEXT DEFAULT 'free',
                generations_count INT DEFAULT 0
            );
            """
        )
        # Add columns that may be missing from an existing PocketBase schema
        _alterAdds = [
            "password_hash TEXT NOT NULL DEFAULT ''",
            "created_at TEXT NOT NULL DEFAULT ''",
            "plan TEXT DEFAULT 'free'",
            "generations_count INT DEFAULT 0",
        ]
        for col in _alterAdds:
            try:
                c.execute(f"ALTER TABLE users ADD COLUMN {col}")
            except Exception:
                pass


# ------------------------------------------------------------------
# Password hashing
# ------------------------------------------------------------------
def _hash_password(password: str) -> str:
    """Hash a password. Uses bcrypt if available, else SHA-256 with salt."""
    if _HAS_BCRYPT:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    salt = secrets.token_hex(16)
    pw_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}:{pw_hash}"


def _verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    if _HAS_BCRYPT:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    if ":" not in password_hash:
        return False
    salt, stored_hash = password_hash.split(":", 1)
    pw_hash = hashlib.sha256((salt + password).encode()).hexdigest()
    return pw_hash == stored_hash


# ------------------------------------------------------------------
# User CRUD
# ------------------------------------------------------------------
def create_user(email: str, password: str) -> str:
    """Create a new user. Returns the user id."""
    init_auth_db()
    user_id = str(uuid.uuid4())[:12]
    now = _now()
    pw_hash = _hash_password(password)
    with _conn() as c:
        c.execute(
            "INSERT INTO users (id, email, password_hash, created_at, plan, generations_count) "
            "VALUES (?, ?, ?, ?, 'free', 0)",
            (user_id, email.lower().strip(), pw_hash, now),
        )
    return user_id


def authenticate_user(email: str, password: str) -> Optional[str]:
    """Authenticate a user. Returns user id or None."""
    init_auth_db()
    with _conn() as c:
        row = c.execute(
            "SELECT id, password_hash FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    if row and _verify_password(password, row["password_hash"]):
        return row["id"]
    return None


def get_user(user_id: str) -> Optional[dict]:
    """Get a user by id. Returns dict or None."""
    init_auth_db()
    with _conn() as c:
        row = c.execute(
            "SELECT id, email, created_at, plan, generations_count "
            "FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def increment_generations(user_id: str) -> None:
    """Increment a user's generation counter."""
    init_auth_db()
    with _conn() as c:
        c.execute(
            "UPDATE users SET generations_count = generations_count + 1 WHERE id = ?",
            (user_id,),
        )


# ------------------------------------------------------------------
# Auth state
# ------------------------------------------------------------------
class AuthState(rx.State):
    """Authentication state for Valoric Studio."""

    email: str = ""
    password: str = ""
    confirm_password: str = ""
    user_id: str = ""
    auth_error: str = ""

    def set_email(self, value: str) -> None:
        self.email = value

    def set_password(self, value: str) -> None:
        self.password = value

    def set_confirm_password(self, value: str) -> None:
        self.confirm_password = value

    def signup(self):
        """Create a new account and log in."""
        self.auth_error = ""
        if not self.email or not self.password:
            self.auth_error = "Email and password are required."
            return
        if len(self.password) < 8:
            self.auth_error = "Password must be at least 8 characters."
            return
        if self.password != self.confirm_password:
            self.auth_error = "Passwords do not match."
            return
        # Check for existing account
        with _conn() as c:
            row = c.execute(
                "SELECT id FROM users WHERE email = ?",
                (self.email.lower().strip(),),
            ).fetchone()
        if row:
            self.auth_error = "An account with this email already exists."
            return
        try:
            self.user_id = create_user(self.email, self.password)
            self.email = ""
            self.password = ""
            self.confirm_password = ""
        except Exception as e:
            self.auth_error = str(e)

    def login(self):
        """Log in with email and password."""
        self.auth_error = ""
        if not self.email or not self.password:
            self.auth_error = "Email and password are required."
            return
        user_id = authenticate_user(self.email, self.password)
        if user_id:
            self.user_id = user_id
            self.email = ""
            self.password = ""
        else:
            self.auth_error = "Invalid email or password."

    def logout(self):
        """Log out."""
        self.user_id = ""
        self.email = ""
        self.password = ""
        self.confirm_password = ""
        self.auth_error = ""

    @rx.var
    def is_authenticated(self) -> bool:
        """Whether the user is logged in."""
        return bool(self.user_id)
