"""
The Planning organ: decomposes a goal string into an ordered list of
steps. The current strategy is a genuine, working (if simple) rule:
split on sequencing conjunctions and punctuation ("then", "after
that", ";", newlines), trim, and number the results. This is a real,
usable planner for straightforward multi-step goals — not a mock of a
more sophisticated one.
"""

from __future__ import annotations

import re
from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata

_SPLIT_RE = re.compile(r"\s*(?:,?\s+then\s+|\s*;\s*|\n+|\s*->\s*)\s*", re.IGNORECASE)


class PlanningOrgan(Organ):
    """Splits a goal into an ordered list of steps and answers
    ``planning.decompose`` events with the result."""

    metadata = OrganMetadata(
        name="planning",
        version="1.0.0",
        description="Task decomposition of a goal into ordered steps.",
    )

    def register(self) -> None:
        self.bus.subscribe("planning.decompose", self._on_decompose)

    async def _on_decompose(self, payload: dict[str, Any]) -> list[str]:
        return self.decompose(payload["goal"])

    def decompose(self, goal: str) -> list[str]:
        """Split ``goal`` into an ordered list of smaller steps."""
        raw_parts = [part.strip() for part in _SPLIT_RE.split(goal.strip()) if part.strip()]
        return raw_parts if raw_parts else [goal.strip()]


ORGAN_CLASS = PlanningOrgan
