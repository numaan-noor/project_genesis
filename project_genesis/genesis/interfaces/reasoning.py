"""Interface every reasoning implementation must satisfy."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class ReasoningInterface(Protocol):
    """Contract for turning input text into a reply, regardless of
    whether the implementation is rule-based, statistical, or (in a
    future organ) model-backed."""

    async def generate_reply(self, text: str) -> str:
        """Produce a reply for ``text``, delegating to memory/planning
        via the event bus as needed."""
        ...
