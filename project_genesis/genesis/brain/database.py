"""
A small SQLite database for the neural brain.

This is what makes the brain's "memory" durable and what makes the
database more than a transcript: every message here can be folded back
into the training corpus (see learn.py) so a later training run
literally learns from what it has talked about. The network's actual
knowledge still lives in its trained weights (data/brain/model.pt) --
retraining is how this database's contents turn into that.

Uses only Python's standard library sqlite3 module -- no server, no
external dependency, and it's a real relational database, not a JSON
blob: two tables, proper types, and a primary key.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = _REPO_ROOT / "data" / "db" / "brain_memory.db"


class BrainDatabase:
    """Stores chat history (``messages``) and explicitly taught facts
    (``facts``) in a local SQLite file."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or DEFAULT_DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL CHECK (role IN ('user', 'genesis')),
                text TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        self._conn.commit()

    # -- messages --------------------------------------------------------

    def log_message(self, role: str, text: str) -> None:
        if role not in ("user", "genesis"):
            raise ValueError(f"role must be 'user' or 'genesis', got {role!r}")
        self._conn.execute(
            "INSERT INTO messages (role, text, created_at) VALUES (?, ?, ?)",
            (role, text, time.time()),
        )
        self._conn.commit()

    def recent_messages(self, limit: int = 10) -> list[tuple[str, str]]:
        """Most recent ``limit`` messages, oldest first."""
        rows = self._conn.execute(
            "SELECT role, text FROM messages ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return list(reversed(rows))

    def all_messages(self) -> list[tuple[str, str]]:
        return self._conn.execute(
            "SELECT role, text FROM messages ORDER BY id ASC"
        ).fetchall()

    def message_count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM messages").fetchone()
        return row[0] if row else 0

    # -- facts -------------------------------------------------------------

    def remember_fact(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO facts (key, value, created_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, created_at = excluded.created_at",
            (key.strip().lower(), value.strip(), time.time()),
        )
        self._conn.commit()

    def recall_fact(self, key: str) -> str | None:
        row = self._conn.execute(
            "SELECT value FROM facts WHERE key = ?", (key.strip().lower(),)
        ).fetchone()
        return row[0] if row else None

    def all_facts(self) -> dict[str, str]:
        return dict(self._conn.execute("SELECT key, value FROM facts").fetchall())

    # -- lifecycle -----------------------------------------------------

    def close(self) -> None:
        self._conn.close()
