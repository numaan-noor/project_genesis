"""Interface every storage backend must satisfy.

The Kernel and organs depend only on ``StorageBackend`` — never on
whether facts end up in a JSON file, SQLite, or a future
Postgres/MongoDB/Redis/vector-database driver.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class StorageBackend(Protocol):
    """Minimal key-value + append-log contract every storage driver
    (JSON, SQLite, and future network-backed drivers) must implement."""

    def get(self, key: str) -> str | None:
        """Return the stored value for ``key``, or ``None`` if absent."""
        ...

    def set(self, key: str, value: str) -> None:
        """Persist ``value`` under ``key``."""
        ...

    def all_items(self) -> dict[str, str]:
        """Return every stored key/value pair."""
        ...

    def append_log(self, entry: dict[str, object]) -> None:
        """Append a structured entry to the append-only event log."""
        ...

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        """Return the most recent ``limit`` log entries (or all, if ``None``)."""
        ...
