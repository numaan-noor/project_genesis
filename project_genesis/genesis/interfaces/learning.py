"""Interface every learning implementation must satisfy."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LearningInterface(Protocol):
    """Contract for recording experience and surfacing discovered
    patterns, independent of the storage or algorithm used."""

    def record_experience(self, category: str) -> None:
        """Record one occurrence of ``category`` (e.g. an intent name)."""
        ...

    def top_patterns(self, limit: int = 5) -> list[tuple[str, int]]:
        """Return the most frequently observed categories, most first."""
        ...
