"""Unit tests for genesis.core.events.bus.EventBus."""

from __future__ import annotations

import pytest

from genesis.core.events.bus import EventBus


async def test_emit_calls_subscribed_handler_and_returns_result() -> None:
    bus = EventBus()

    async def handler(payload: dict[str, object]) -> str:
        return f"got:{payload['value']}"

    bus.subscribe("thing.happened", handler)
    results = await bus.emit("thing.happened", {"value": 42})

    assert results == ["got:42"]


async def test_emit_with_no_subscribers_returns_empty_list() -> None:
    bus = EventBus()
    results = await bus.emit("nothing.subscribed", {})
    assert results == []


async def test_multiple_handlers_all_run_in_order() -> None:
    bus = EventBus()
    seen: list[str] = []

    async def first(payload: dict[str, object]) -> None:
        seen.append("first")

    async def second(payload: dict[str, object]) -> None:
        seen.append("second")

    bus.subscribe("evt", first)
    bus.subscribe("evt", second)
    await bus.emit("evt", {})

    assert seen == ["first", "second"]


async def test_wildcard_subscriber_sees_every_event() -> None:
    bus = EventBus()
    seen_events: list[str] = []

    async def wildcard(payload: dict[str, object]) -> None:
        seen_events.append(str(payload["event"]))

    bus.subscribe_all(wildcard)
    await bus.emit("a", {})
    await bus.emit("b", {})

    assert seen_events == ["a", "b"]


async def test_event_counts_and_history_are_tracked() -> None:
    bus = EventBus()
    await bus.emit("x", {"n": 1})
    await bus.emit("x", {"n": 2})
    await bus.emit("y", {})

    assert bus.event_counts == {"x": 2, "y": 1}
    assert len(bus.history) == 3
    assert bus.history[0].name == "x"


async def test_context_is_a_plain_shared_dict() -> None:
    bus = EventBus()
    bus.context["storage_backend"] = "fake-backend"
    assert bus.context["storage_backend"] == "fake-backend"
