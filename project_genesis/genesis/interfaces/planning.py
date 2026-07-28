"""Interface every planning implementation must satisfy."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class PlanningInterface(Protocol):
    """Contract for decomposing a goal into an ordered list of steps."""

    def decompose(self, goal: str) -> list[str]:
        """Split ``goal`` into an ordered list of smaller steps."""
        ...
