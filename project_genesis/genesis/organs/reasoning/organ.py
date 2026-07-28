"""
The Reasoning organ: the independent, pluggable capability that turns
input text into a reply. This is the direct evolution of
``ReasoningAbility`` from genesis_mind.py, split into Context Builder,
Goal Analyzer, Inference Engine, Problem Solver, and Decision Engine —
each a separate module, orchestrated here.
"""

from __future__ import annotations

from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata
from genesis.organs.reasoning.context_builder import ContextBuilder
from genesis.organs.reasoning.decision_engine import DecisionEngine
from genesis.organs.reasoning.goal_analyzer import GoalAnalyzer


class ReasoningOrgan(Organ):
    """Generates replies by classifying intent and delegating to the
    right internal component, then reporting the observed intent to
    the Learning organ for pattern tracking."""

    metadata = OrganMetadata(
        name="reasoning",
        version="2.0.0",
        description="Context building, goal analysis, inference, and decision making.",
        depends_on=frozenset({"memory"}),
    )

    def __init__(self, bus: Any) -> None:
        super().__init__(bus)
        config = self.bus.context.get("config")
        creator_name = getattr(config, "creator_name", "Numaan")
        self._context_builder = ContextBuilder(bus)
        self._goal_analyzer = GoalAnalyzer()
        self._decision_engine = DecisionEngine(bus, creator_name)

    def register(self) -> None:
        # Reasoning has no passive subscriptions of its own; the Kernel
        # invokes generate_reply() directly as part of message routing,
        # mirroring genesis_mind.py's GenesisMind.think().
        return

    async def generate_reply(self, text: str) -> str:
        context = await self._context_builder.build(text)
        intent = self._goal_analyzer.classify(text)
        reply = await self._decision_engine.decide(intent, context)
        await self.bus.emit("learning.observe", {"category": intent.value})
        return reply


ORGAN_CLASS = ReasoningOrgan
