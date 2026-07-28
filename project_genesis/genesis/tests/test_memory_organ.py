"""Unit tests for genesis.organs.memory.organ.MemoryOrgan."""

from __future__ import annotations

import pytest

from genesis.core.configuration.config import GenesisConfig
from genesis.core.events.bus import EventBus
from genesis.organs.memory.organ import MemoryOrgan


def _make_memory_organ(tmp_path) -> MemoryOrgan:
    bus = EventBus()
    config = GenesisConfig.load()
    config.storage_path = str(tmp_path / "state.json")
    bus.context["config"] = config
    organ = MemoryOrgan(bus)
    organ.attach()
    return organ


async def test_remember_then_recall_round_trip(tmp_path) -> None:
    organ = _make_memory_organ(tmp_path)
    remember_reply = await organ.bus.emit("memory.remember", {"key": "Numaan", "value": "my creator"})
    assert "numaan is my creator" in remember_reply[0].lower()

    recall_reply = await organ.bus.emit("memory.recall", {"key": "Numaan"})
    assert recall_reply[0] == "numaan is my creator."


async def test_recall_unknown_key_says_so(tmp_path) -> None:
    organ = _make_memory_organ(tmp_path)
    reply = await organ.bus.emit("memory.recall", {"key": "unknown-thing"})
    assert "don't have anything stored" in reply[0]


async def test_user_message_is_logged_to_short_term_and_episodic(tmp_path) -> None:
    organ = _make_memory_organ(tmp_path)
    await organ.bus.emit("user.message", {"text": "hello there"})
    assert len(organ.short_term) == 1
    events = organ.long_term.recent_events()
    assert any(e["text"] == "hello there" for e in events)


async def test_memory_persists_across_organ_instances(tmp_path) -> None:
    organ1 = _make_memory_organ(tmp_path)
    await organ1.bus.emit("memory.remember", {"key": "fact", "value": "value1"})

    bus2 = EventBus()
    config2 = GenesisConfig.load()
    config2.storage_path = organ1.bus.context["config"].storage_path
    bus2.context["config"] = config2
    organ2 = MemoryOrgan(bus2)
    organ2.attach()

    recall = await organ2.bus.emit("memory.recall", {"key": "fact"})
    assert recall[0] == "fact is value1."


async def test_search_finds_facts_and_events(tmp_path) -> None:
    organ = _make_memory_organ(tmp_path)
    await organ.bus.emit("memory.remember", {"key": "topic", "value": "rockets"})
    results = await organ.bus.emit("memory.search", {"query": "rocket"})
    assert any("rockets" in r for r in results[0])
