"""
Decision Engine: given a classified intent and the built context,
decides which of the other reasoning components (Inference Engine,
Problem Solver) handles the message, or which event to emit toward
Memory for a store/recall. This is the orchestration layer — it holds
no pattern-matching or storage logic of its own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from genesis.organs.reasoning.goal_analyzer import (
    Intent,
    _MEMORY_RECALL_RE,
    _MEMORY_STORE_RE,
)
from genesis.organs.reasoning.inference import InferenceEngine
from genesis.organs.reasoning.problem_solver import ProblemSolver, UnsupportedExpression

if TYPE_CHECKING:
    from genesis.core.events.bus import EventBus
    from genesis.organs.reasoning.context_builder import ReasoningContext


class DecisionEngine:
    """Routes a classified intent to the right handler and returns the
    final reply text."""

    def __init__(self, bus: "EventBus", creator_name: str) -> None:
        self._bus = bus
        self._inference = InferenceEngine(creator_name)
        self._solver = ProblemSolver()

    async def decide(self, intent: Intent, context: "ReasoningContext") -> str:
        text = context.text.strip()

        if intent is Intent.IDENTITY_QUESTION:
            return self._inference.identity_reply()

        if intent is Intent.GREETING:
            return self._inference.greeting_reply()

        if intent is Intent.HELP_REQUEST:
            return self._inference.help_reply()

        if intent is Intent.MEMORY_STORE:
            match = _MEMORY_STORE_RE.search(text)
            assert match is not None  # guaranteed by GoalAnalyzer classification
            key, value = match.group(1), match.group(2)
            results = await self._bus.emit("memory.remember", {"key": key, "value": value})
            return results[0] if results else "I couldn't store that."

        if intent is Intent.MEMORY_RECALL:
            match = _MEMORY_RECALL_RE.search(text)
            assert match is not None
            key = match.group(1)
            results = await self._bus.emit("memory.recall", {"key": key})
            return results[0] if results else "I don't know."

        if intent is Intent.COMPUTATION:
            try:
                value = self._solver.calculate(text)
                return f"{text} = {value}"
            except (UnsupportedExpression, ZeroDivisionError, SyntaxError):
                return "That expression doesn't look valid to me."

        # Intent.STATEMENT: no specific rule yet, but it has already been
        # logged to episodic memory by the Memory organ's user.message handler.
        return f'I heard: "{text}". I don\'t have a specific rule for that yet, but I\'ve logged it to memory.'
