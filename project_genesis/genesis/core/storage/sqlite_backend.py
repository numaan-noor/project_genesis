"""
SQLite storage backend. Fully functional using only the standard
library's ``sqlite3`` module — no external dependency required.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path


class SqliteStorageBackend:
    """Stores key/value facts in a ``facts`` table and an append-only
    log in an ``event_log`` table, in a local SQLite database file."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS facts (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS event_log (id INTEGER PRIMARY KEY AUTOINCREMENT, entry TEXT NOT NULL)"
        )
        self._conn.commit()

    def get(self, key: str) -> str | None:
        with self._lock:
            row = self._conn.execute("SELECT value FROM facts WHERE key = ?", (key,)).fetchone()
            return row[0] if row else None

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO facts (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
            self._conn.commit()

    def all_items(self) -> dict[str, str]:
        with self._lock:
            rows = self._conn.execute("SELECT key, value FROM facts").fetchall()
            return dict(rows)

    def append_log(self, entry: dict[str, object]) -> None:
        with self._lock:
            self._conn.execute("INSERT INTO event_log (entry) VALUES (?)", (json.dumps(entry),))
            self._conn.commit()

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        with self._lock:
            if limit is None:
                rows = self._conn.execute("SELECT entry FROM event_log ORDER BY id").fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT entry FROM event_log ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
                rows.reverse()
            return [json.loads(r[0]) for r in rows]

    def close(self) -> None:
        with self._lock:
            self._conn.close()
