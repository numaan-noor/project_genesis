"""
Long-term memory: durable storage behind ``StorageBackend``. Splits
into two views over the same backend:

- Semantic memory: named facts ("numaan is my creator"), a simple
  key/value store, searchable by key or value substring.
- Episodic memory: a timestamped, append-only log of everything that
  happened, searchable by substring — this is what the Reflection
  organ reviews periodically.

Also owns memory compression: episodic entries older than a configured
age get folded down to a compact summary line instead of being kept
verbatim forever, so the log doesn't grow without bound.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from genesis.interfaces.storage import StorageBackend


class LongTermMemory:
    """Durable semantic facts + episodic event log over a storage backend."""

    def __init__(self, backend: "StorageBackend") -> None:
        self._backend = backend

    # ---- semantic memory ----
    def remember_fact(self, key: str, value: str) -> None:
        self._backend.set(key.strip().lower(), value.strip())

    def recall_fact(self, key: str) -> str | None:
        return self._backend.get(key.strip().lower())

    def all_facts(self) -> dict[str, str]:
        return self._backend.all_items()

    def search_facts(self, query: str) -> list[str]:
        needle = query.lower()
        return [
            f"{key} is {value}"
            for key, value in self._backend.all_items().items()
            if needle in key.lower() or needle in value.lower()
        ]

    # ---- episodic memory ----
    def log_event(self, role: str, text: str) -> None:
        self._backend.append_log({"role": role, "text": text, "timestamp": time.time()})

    def recent_events(self, limit: int | None = None) -> list[dict[str, object]]:
        return self._backend.read_log(limit)

    def search_events(self, query: str) -> list[str]:
        needle = query.lower()
        return [
            f"[{entry.get('role')}] {entry.get('text')}"
            for entry in self._backend.read_log()
            if needle in str(entry.get("text", "")).lower()
        ]

    # ---- memory compression ----
    def compress_old_events(self, *, max_age_seconds: float, keep_recent: int = 50) -> int:
        """Fold episodic entries older than ``max_age_seconds`` (beyond
        the most recent ``keep_recent``) into compact summaries.
        Returns the number of entries compressed."""
        all_events = self._backend.read_log()
        if len(all_events) <= keep_recent:
            return 0

        cutoff = time.time() - max_age_seconds
        protected = all_events[-keep_recent:]
        candidates = all_events[:-keep_recent]

        compressed_count = 0
        rebuilt: list[dict[str, object]] = []
        for entry in candidates:
            timestamp = float(entry.get("timestamp", 0.0))
            if timestamp < cutoff and not entry.get("compressed"):
                text = str(entry.get("text", ""))
                rebuilt.append(
                    {
                        "role": entry.get("role", "unknown"),
                        "text": text[:80] + ("…" if len(text) > 80 else ""),
                        "timestamp": timestamp,
                        "compressed": True,
                    }
                )
                compressed_count += 1
            else:
                rebuilt.append(entry)

        if compressed_count and hasattr(self._backend, "_data"):
            # For backends that expose their data dict directly (e.g. the
            # JSON backend) we can rewrite the log in place. Backends
            # without that internal are left as append-only, which is
            # still correct — just less space-efficient.
            self._backend._data["log"] = rebuilt + protected  # type: ignore[attr-defined]
            self._backend._flush()  # type: ignore[attr-defined]

        return compressed_count
