"""
Storage abstraction. The Kernel and organs depend only on
``genesis.interfaces.storage.StorageBackend`` — never on a concrete
backend. ``create_backend`` is the one place that knows the concrete
classes exist.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from genesis.core.storage.json_backend import JsonStorageBackend
from genesis.core.storage.sqlite_backend import SqliteStorageBackend
from genesis.core.storage.unavailable_backends import (
    MongoStorageBackend,
    PostgresStorageBackend,
    RedisStorageBackend,
    StorageBackendUnavailable,
)

__all__ = [
    "JsonStorageBackend",
    "SqliteStorageBackend",
    "PostgresStorageBackend",
    "MongoStorageBackend",
    "RedisStorageBackend",
    "StorageBackendUnavailable",
    "create_backend",
]


def create_backend(kind: str, **kwargs: Any) -> Any:
    """Construct a storage backend by name.

    Supported kinds: "json", "sqlite" (both work out of the box), and
    "postgres", "mongodb", "redis" (require their optional driver
    package and a reachable server — see unavailable_backends.py).
    """
    normalized = kind.strip().lower()
    if normalized == "json":
        return JsonStorageBackend(Path(kwargs["path"]))
    if normalized == "sqlite":
        return SqliteStorageBackend(Path(kwargs["path"]))
    if normalized in ("postgres", "postgresql"):
        return PostgresStorageBackend(kwargs["dsn"])
    if normalized in ("mongo", "mongodb"):
        return MongoStorageBackend(kwargs["connection_string"], kwargs.get("database", "genesis"))
    if normalized == "redis":
        return RedisStorageBackend(kwargs.get("url", "redis://localhost:6379/0"))
    raise ValueError(f"Unknown storage backend kind: {kind!r}")
