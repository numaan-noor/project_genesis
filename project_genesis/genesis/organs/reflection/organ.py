"""
The Reflection organ: periodically reviews recent episodic memory and
the Learning organ's observed patterns, and produces a short summary —
"what happened, what came up most, anything worth noting." Triggered
by the Scheduler on a fixed interval (see genesis/kernel.py), not by
user messages.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


@dataclass
class ReflectionSummary:
    generated_at: float = field(default_factory=time.time)
    events_reviewed: int = 0
    top_patterns: list[tuple[str, int]] = field(default_factory=list)
    note: str = ""


class ReflectionOrgan(Organ):
    """Runs periodic reflection cycles over recent memory and learning
    data, keeping a short history of past summaries."""

    metadata = OrganMetadata(
        name="reflection",
        version="1.0.0",
        description="Periodic review of recent conversations, patterns, and goals.",
        depends_on=frozenset({"memory", "learning"}),
    )

    def __init__(self, bus: Any) -> None:
        super().__init__(bus)
        self._summaries: list[ReflectionSummary] = []

    def register(self) -> None:
        self.bus.subscribe("reflection.run", self._on_run)

    async def _on_run(self, payload: dict[str, Any]) -> ReflectionSummary:
        return await self.run_cycle()

    async def run_cycle(self) -> ReflectionSummary:
        """Perform one reflection cycle: pull recent episodic events
        and the Learning organ's top patterns, and record a summary."""
        recent_results = await self.bus.emit("memory.recent", {"limit": 50})
        recent_events = recent_results[0] if recent_results and recent_results[0] is not None else []

        learning_organ = self.bus.context.get("registry_lookup", lambda _name: None)("learning")
        top_patterns = learning_organ.top_patterns() if learning_organ is not None else []

        note = (
            f"Reviewed {len(recent_events)} recent event(s); "
            f"most common intent: {top_patterns[0][0] if top_patterns else 'none yet'}."
        )
        summary = ReflectionSummary(
            events_reviewed=len(recent_events),
            top_patterns=top_patterns,
            note=note,
        )
        self._summaries.append(summary)
        self._summaries = self._summaries[-100:]
        return summary

    def latest(self) -> ReflectionSummary | None:
        return self._summaries[-1] if self._summaries else None

    def describe(self) -> dict[str, object]:
        base = super().describe()
        latest = self.latest()
        base["cycles_run"] = len(self._summaries)
        base["latest_note"] = latest.note if latest else None
        return base


ORGAN_CLASS = ReflectionOrgan
