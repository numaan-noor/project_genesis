"""Unit tests for the JSON and SQLite storage backends."""

from __future__ import annotations

import pytest

from genesis.core.storage.json_backend import JsonStorageBackend
from genesis.core.storage.sqlite_backend import SqliteStorageBackend
from genesis.core.storage.unavailable_backends import (
    RedisStorageBackend,
    StorageBackendUnavailable,
)


@pytest.mark.parametrize("backend_factory", ["json", "sqlite"])
def test_set_and_get_round_trip(tmp_path, backend_factory: str) -> None:
    if backend_factory == "json":
        backend = JsonStorageBackend(tmp_path / "state.json")
    else:
        backend = SqliteStorageBackend(tmp_path / "state.db")

    backend.set("key1", "value1")
    assert backend.get("key1") == "value1"
    assert backend.get("missing") is None


@pytest.mark.parametrize("backend_factory", ["json", "sqlite"])
def test_all_items_returns_everything_stored(tmp_path, backend_factory: str) -> None:
    if backend_factory == "json":
        backend = JsonStorageBackend(tmp_path / "state.json")
    else:
        backend = SqliteStorageBackend(tmp_path / "state.db")

    backend.set("a", "1")
    backend.set("b", "2")
    assert backend.all_items() == {"a": "1", "b": "2"}


@pytest.mark.parametrize("backend_factory", ["json", "sqlite"])
def test_append_and_read_log(tmp_path, backend_factory: str) -> None:
    if backend_factory == "json":
        backend = JsonStorageBackend(tmp_path / "state.json")
    else:
        backend = SqliteStorageBackend(tmp_path / "state.db")

    backend.append_log({"role": "user", "text": "hi"})
    backend.append_log({"role": "user", "text": "again"})
    log = backend.read_log()
    assert [entry["text"] for entry in log] == ["hi", "again"]
    assert backend.read_log(limit=1)[0]["text"] == "again"


def test_json_backend_persists_across_instances(tmp_path) -> None:
    path = tmp_path / "state.json"
    JsonStorageBackend(path).set("k", "v")
    reloaded = JsonStorageBackend(path)
    assert reloaded.get("k") == "v"


def test_sqlite_backend_persists_across_instances(tmp_path) -> None:
    path = tmp_path / "state.db"
    SqliteStorageBackend(path).set("k", "v")
    reloaded = SqliteStorageBackend(path)
    assert reloaded.get("k") == "v"


def test_redis_backend_raises_clear_error_when_driver_missing() -> None:
    with pytest.raises(StorageBackendUnavailable):
        RedisStorageBackend()
