"""Unit tests for genesis.organs.reasoning.organ.ReasoningOrgan and its
sub-components."""

from __future__ import annotations

import pytest

from genesis.core.configuration.config import GenesisConfig
from genesis.core.events.bus import EventBus
from genesis.organs.memory.organ import MemoryOrgan
from genesis.organs.reasoning.goal_analyzer import GoalAnalyzer, Intent
from genesis.organs.reasoning.organ import ReasoningOrgan
from genesis.organs.reasoning.problem_solver import ProblemSolver, UnsupportedExpression


def _make_reasoning_organ(tmp_path) -> ReasoningOrgan:
    bus = EventBus()
    config = GenesisConfig.load()
    config.storage_path = str(tmp_path / "state.json")
    bus.context["config"] = config
    memory = MemoryOrgan(bus)
    memory.attach()
    reasoning = ReasoningOrgan(bus)
    reasoning.attach()
    return reasoning


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("who created you", Intent.IDENTITY_QUESTION),
        ("hello", Intent.GREETING),
        ("help", Intent.HELP_REQUEST),
        ("remember X is Y", Intent.MEMORY_STORE),
        ("who is X", Intent.MEMORY_RECALL),
        ("2 + 2", Intent.COMPUTATION),
        ("tell me a story", Intent.STATEMENT),
    ],
)
def test_goal_analyzer_classifies_correctly(text: str, expected: Intent) -> None:
    assert GoalAnalyzer().classify(text) is expected


def test_problem_solver_evaluates_arithmetic() -> None:
    assert ProblemSolver().calculate("12 * (4 + 1)") == 60


def test_problem_solver_rejects_unsupported_expression() -> None:
    with pytest.raises((UnsupportedExpression, SyntaxError)):
        ProblemSolver().calculate("__import__('os')")


async def test_reasoning_organ_answers_identity_question(tmp_path) -> None:
    reasoning = _make_reasoning_organ(tmp_path)
    reply = await reasoning.generate_reply("who created you")
    assert "Numaan" in reply


async def test_reasoning_organ_remember_then_recall(tmp_path) -> None:
    reasoning = _make_reasoning_organ(tmp_path)
    await reasoning.generate_reply("remember Numaan is my creator")
    reply = await reasoning.generate_reply("who is Numaan")
    assert reply == "numaan is my creator."


async def test_reasoning_organ_computation(tmp_path) -> None:
    reasoning = _make_reasoning_organ(tmp_path)
    reply = await reasoning.generate_reply("12 * (4 + 1)")
    assert reply == "12 * (4 + 1) = 60"
