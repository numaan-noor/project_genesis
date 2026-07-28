"""
Problem Solver: the one piece of reasoning capable of actual
computation. Currently handles arithmetic via a sandboxed AST
evaluator (no external libraries, no ``eval``) — the direct evolution
of ``safe_calculate`` from genesis_mind.py.
"""

from __future__ import annotations

import ast
import operator
from typing import Callable

_ALLOWED_OPERATORS: dict[type, Callable[..., float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}


class UnsupportedExpression(ValueError):
    """Raised when an expression uses anything outside the allowed
    arithmetic operator set."""


class ProblemSolver:
    """Evaluates simple arithmetic expressions safely."""

    def _eval_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return self._eval_node(node.body)
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](
                self._eval_node(node.left), self._eval_node(node.right)
            )
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
            return _ALLOWED_OPERATORS[type(node.op)](self._eval_node(node.operand))
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        raise UnsupportedExpression(f"Unsupported expression node: {type(node).__name__}")

    def calculate(self, expression: str) -> float:
        """Evaluate a numeric expression, raising ``UnsupportedExpression``
        or ``ZeroDivisionError``/``SyntaxError`` on invalid input."""
        tree = ast.parse(expression, mode="eval")
        return self._eval_node(tree)
