"""
The Event Bus — the only channel organs are permitted to communicate
through. This evolves the ``EventBus`` originally defined in
genesis_mind.py: same publish/subscribe contract, plus a bounded event
log (for diagnostics/reflection) and wildcard subscriptions.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

EventHandler = Callable[[dict[str, Any]], Awaitable[Any]]


@dataclass
class EventRecord:
    """A single emitted event, kept for diagnostics and reflection."""

    name: str
    payload: dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    handler_count: int = 0


class EventBus:
    """Async publish/subscribe event bus.

    Organs subscribe handlers to named events. ``emit`` awaits every
    subscribed handler in registration order and returns their results,
    so the bus can act either as pure broadcast (results ignored) or as
    a request/response channel (first non-None result used).
    """

    def __init__(self, *, history_size: int = 500) -> None:
        self._subscribers: dict[str, list[EventHandler]] = {}
        self._wildcard_subscribers: list[EventHandler] = []
        self._history: deque[EventRecord] = deque(maxlen=history_size)
        self._event_counts: dict[str, int] = {}
        #: Shared infrastructure objects (storage backend, config, ...)
        #: injected by the Kernel before organs are loaded. This is the
        #: Kernel's dependency-injection mechanism: organs read what
        #: they need from here instead of instantiating each other.
        self.context: dict[str, Any] = {}

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        """Subscribe ``handler`` to ``event_name``."""
        self._subscribers.setdefault(event_name, []).append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        """Subscribe ``handler`` to every event emitted on this bus."""
        self._wildcard_subscribers.append(handler)

    async def emit(self, event_name: str, payload: dict[str, Any]) -> list[Any]:
        """Emit ``event_name`` with ``payload`` to every subscriber."""
        handlers = self._subscribers.get(event_name, [])
        results: list[Any] = []
        for handler in handlers:
            results.append(await handler(payload))
        for wildcard_handler in self._wildcard_subscribers:
            await wildcard_handler({"event": event_name, "payload": payload})

        self._event_counts[event_name] = self._event_counts.get(event_name, 0) + 1
        self._history.append(EventRecord(name=event_name, payload=payload, handler_count=len(handlers)))
        return results

    @property
    def event_counts(self) -> dict[str, int]:
        """Total emissions per event name, for diagnostics."""
        return dict(self._event_counts)

    @property
    def history(self) -> tuple[EventRecord, ...]:
        """The most recent emitted events, oldest first."""
        return tuple(self._history)
