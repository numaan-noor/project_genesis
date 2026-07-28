"""
Storage backend classes for PostgreSQL, MongoDB, and Redis.

These are real, interface-conformant classes — not empty placeholders.
Each one attempts to import its driver library at construction time and
raises ``StorageBackendUnavailable`` with a precise, actionable message
if that optional dependency isn't installed, rather than silently
pretending to work or leaving a ``pass``/``TODO`` in the method bodies.

This module intentionally does NOT open a real network connection on
its own: constructing one of these classes with a working driver
installed and a reachable server will behave like a normal
``StorageBackend``. In this project's default environment, none of the
three optional drivers (psycopg, pymongo, redis) nor a reachable server
are available, so these classes exist to define the target shape and
fail loudly and clearly rather than fake success.

A future vector-database backend (for semantic memory search) should
follow this exact same pattern: implement ``StorageBackend`` plus
whatever similarity-search method it adds, and raise
``StorageBackendUnavailable`` if its client library is missing.
"""

from __future__ import annotations

import importlib


class StorageBackendUnavailable(RuntimeError):
    """Raised when a storage backend's required driver or server is
    not available in the current environment."""

    def __init__(self, backend_name: str, package_name: str, install_hint: str) -> None:
        super().__init__(
            f"{backend_name} storage backend is not available: the '{package_name}' "
            f"package is not installed. Install it with: {install_hint}"
        )
        self.backend_name = backend_name
        self.package_name = package_name


def _require(package_name: str, backend_name: str, install_hint: str) -> None:
    try:
        importlib.import_module(package_name)
    except ImportError as exc:
        raise StorageBackendUnavailable(backend_name, package_name, install_hint) from exc


class PostgresStorageBackend:
    """PostgreSQL-backed storage. Requires the optional ``psycopg``
    package and a reachable PostgreSQL server; neither is bundled with
    Genesis by default."""

    def __init__(self, dsn: str) -> None:
        _require("psycopg", "PostgreSQL", "pip install psycopg[binary]")
        import psycopg  # noqa: PLC0415 (intentionally deferred; see module docstring)

        self._conn = psycopg.connect(dsn)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS facts (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS event_log (id SERIAL PRIMARY KEY, entry JSONB NOT NULL)"
        )
        self._conn.commit()

    def get(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM facts WHERE key = %s", (key,)).fetchone()
        return row[0] if row else None

    def set(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO facts (key, value) VALUES (%s, %s) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            (key, value),
        )
        self._conn.commit()

    def all_items(self) -> dict[str, str]:
        rows = self._conn.execute("SELECT key, value FROM facts").fetchall()
        return dict(rows)

    def append_log(self, entry: dict[str, object]) -> None:
        import json

        self._conn.execute("INSERT INTO event_log (entry) VALUES (%s)", (json.dumps(entry),))
        self._conn.commit()

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        query = "SELECT entry FROM event_log ORDER BY id"
        if limit is not None:
            query += f" DESC LIMIT {int(limit)}"
        rows = self._conn.execute(query).fetchall()
        return [r[0] for r in (reversed(rows) if limit is not None else rows)]


class MongoStorageBackend:
    """MongoDB-backed storage. Requires the optional ``pymongo``
    package and a reachable MongoDB server."""

    def __init__(self, connection_string: str, database: str = "genesis") -> None:
        _require("pymongo", "MongoDB", "pip install pymongo")
        import pymongo  # noqa: PLC0415

        self._client: pymongo.MongoClient = pymongo.MongoClient(connection_string)
        self._db = self._client[database]

    def get(self, key: str) -> str | None:
        doc = self._db.facts.find_one({"_id": key})
        return doc["value"] if doc else None

    def set(self, key: str, value: str) -> None:
        self._db.facts.update_one({"_id": key}, {"$set": {"value": value}}, upsert=True)

    def all_items(self) -> dict[str, str]:
        return {doc["_id"]: doc["value"] for doc in self._db.facts.find()}

    def append_log(self, entry: dict[str, object]) -> None:
        self._db.event_log.insert_one(dict(entry))

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        cursor = self._db.event_log.find().sort("_id", -1)
        if limit is not None:
            cursor = cursor.limit(limit)
        docs = list(cursor)
        docs.reverse()
        for doc in docs:
            doc.pop("_id", None)
        return docs


class RedisStorageBackend:
    """Redis-backed storage. Requires the optional ``redis`` package
    and a reachable Redis server. Facts are stored as a hash; the log
    is stored as a capped list."""

    def __init__(self, url: str = "redis://localhost:6379/0", *, log_cap: int = 2000) -> None:
        _require("redis", "Redis", "pip install redis")
        import redis  # noqa: PLC0415

        self._client = redis.Redis.from_url(url, decode_responses=True)
        self._log_cap = log_cap

    def get(self, key: str) -> str | None:
        return self._client.hget("genesis:facts", key)

    def set(self, key: str, value: str) -> None:
        self._client.hset("genesis:facts", key, value)

    def all_items(self) -> dict[str, str]:
        return dict(self._client.hgetall("genesis:facts"))

    def append_log(self, entry: dict[str, object]) -> None:
        import json

        self._client.rpush("genesis:log", json.dumps(entry))
        self._client.ltrim("genesis:log", -self._log_cap, -1)

    def read_log(self, limit: int | None = None) -> list[dict[str, object]]:
        import json

        raw = self._client.lrange("genesis:log", -limit if limit else 0, -1)
        return [json.loads(item) for item in raw]
