"""
Context Builder: assembles the small amount of recent context (past
conversation turns) that the Decision Engine and Inference Engine may
use, by asking the Memory organ for it over the event bus rather than
reading Memory internals directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from genesis.core.events.bus import EventBus


@dataclass
class ReasoningContext:
    """A snapshot of recent conversation, ready for the decision engine."""

    text: str
    recent_turns: list[dict[str, Any]]


class ContextBuilder:
    """Builds a ``ReasoningContext`` for a single incoming message."""

    def __init__(self, bus: "EventBus") -> None:
        self._bus = bus

    async def build(self, text: str) -> ReasoningContext:
        results = await self._bus.emit("memory.recent", {"limit": 5})
        recent_turns = results[0] if results and results[0] is not None else []
        return ReasoningContext(text=text, recent_turns=recent_turns)
