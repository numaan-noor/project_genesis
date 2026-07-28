"""Interface every memory implementation must satisfy.

The Kernel and other organs depend only on ``MemoryInterface``, never on
the concrete ``organs.memory.organ.MemoryOrgan`` — so the memory organ's
internal split into working/short-term/long-term/episodic/semantic
memory can change freely without breaking callers.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class MemoryInterface(Protocol):
    """Contract for storing and retrieving facts and conversation
    history, regardless of backing implementation."""

    async def remember(self, key: str, value: str) -> str:
        """Persist a fact under ``key`` and return a confirmation message."""
        ...

    async def recall(self, key: str) -> str:
        """Retrieve a previously remembered fact, or say it's unknown."""
        ...

    async def log_event(self, role: str, text: str) -> None:
        """Append an episodic memory entry (a timestamped occurrence)."""
        ...

    def search(self, query: str) -> list[str]:
        """Return facts and events whose text matches ``query``."""
        ...

    def stats(self) -> dict[str, int]:
        """Return counters (facts known, events logged, etc.) for diagnostics."""
        ...
