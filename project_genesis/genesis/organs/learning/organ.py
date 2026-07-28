"""
The Learning organ: records experience (which intents fire, and any
explicit feedback signals) and surfaces the most frequently observed
patterns. This is deliberately simple — frequency counting is a real,
working form of pattern discovery, not a placeholder for a future
model. A future organ could replace the counting strategy entirely
without any other organ noticing, since everything goes through
``LearningInterface``.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


class LearningOrgan(Organ):
    """Tracks how often each reasoning intent / feedback category
    occurs, and reports the most common ones."""

    metadata = OrganMetadata(
        name="learning",
        version="1.0.0",
        description="Experience tracking and frequency-based pattern discovery.",
    )

    def __init__(self, bus: Any) -> None:
        super().__init__(bus)
        self._experience: Counter[str] = Counter()
        self._feedback: Counter[str] = Counter()

    def register(self) -> None:
        self.bus.subscribe("learning.observe", self._on_observe)
        self.bus.subscribe("learning.feedback", self._on_feedback)

    async def _on_observe(self, payload: dict[str, Any]) -> None:
        self.record_experience(payload["category"])

    async def _on_feedback(self, payload: dict[str, Any]) -> None:
        self._feedback[payload["category"]] += 1

    def record_experience(self, category: str) -> None:
        self._experience[category] += 1

    def top_patterns(self, limit: int = 5) -> list[tuple[str, int]]:
        return self._experience.most_common(limit)

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base.update(
            {
                "total_observations": sum(self._experience.values()),
                "top_patterns": self.top_patterns(),
                "feedback_counts": dict(self._feedback),
            }
        )
        return base


ORGAN_CLASS = LearningOrgan
