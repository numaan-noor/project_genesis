"""
JSON file storage backend — the direct evolution of the persistence
logic that lived inside ``MemoryAbility`` in genesis_mind.py, now
decoupled behind ``StorageBackend`` so the memory organ no longer knows
or cares how its data is physically stored.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class JsonStorageBackend:
    """Stores key/value facts and an append-only log in a single JSON
    file on disk. Safe for single-process use via an internal lock."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._data: dict[str, Any] = {"items": {}, "log": []}
        self._load()

    def _load(self) -> None:
        if self._path.exists():
            try:
                self._data = json.loads(self._path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._data = {"items": {}, "log": []}
        self._data.setdefault("items", {})
        self._data.setdefault("log", [])

    def _flush(self) -> None:
        self._path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")

    def get(self, key: str) -> str | None:
        with self._lock:
            return self._data["items"].get(key)

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._data["items"][key] = value
            self._flush()

    def all_items(self) -> dict[str, str]:
        with self._lock:
            return dict(self._data["items"])

    def append_log(self, entry: dict[str, object]) -> None:
        with self._lock:
            self._data["log"].append(entry)
            # keep the on-disk log bounded so it can't grow unbounded forever
            self._data["log"] = self._data["log"][-2000:]
            self._flush()

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        with self._lock:
            log = list(self._data["log"])
            return log if limit is None else log[-limit:]
