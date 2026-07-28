"""
Goal Analyzer: classifies an incoming message into a coarse intent
category before the Decision Engine picks a concrete handler. This is
the first, cheap triage step — later stages (Inference Engine, Problem
Solver) do the detailed pattern matching.
"""

from __future__ import annotations

import enum
import re


class Intent(enum.Enum):
    IDENTITY_QUESTION = "identity_question"
    GREETING = "greeting"
    HELP_REQUEST = "help_request"
    MEMORY_STORE = "memory_store"
    MEMORY_RECALL = "memory_recall"
    COMPUTATION = "computation"
    STATEMENT = "statement"


_IDENTITY_RE = re.compile(r"who (made|created|built) you|who is your creator", re.IGNORECASE)
_GREETING_RE = re.compile(r"^(hi|hello|hey|good (morning|evening|afternoon))\b", re.IGNORECASE)
_MEMORY_STORE_RE = re.compile(r"remember (?:that )?(.+?) is (.+)", re.IGNORECASE)
_MEMORY_RECALL_RE = re.compile(r"(?:what is|who is|do you know)\s+(.+?)\??$", re.IGNORECASE)
_MATH_RE = re.compile(r"^[\d\s+\-*/().%]+$")


class GoalAnalyzer:
    """Classifies raw text into an ``Intent`` for the decision engine."""

    def classify(self, text: str) -> Intent:
        stripped = text.strip()

        if _IDENTITY_RE.search(stripped):
            return Intent.IDENTITY_QUESTION
        if _GREETING_RE.match(stripped):
            return Intent.GREETING
        if stripped.lower() in {"help", "what can you do", "capabilities"}:
            return Intent.HELP_REQUEST
        if _MEMORY_STORE_RE.search(stripped):
            return Intent.MEMORY_STORE
        if _MEMORY_RECALL_RE.search(stripped):
            return Intent.MEMORY_RECALL
        if _MATH_RE.match(stripped) and any(ch.isdigit() for ch in stripped):
            return Intent.COMPUTATION
        return Intent.STATEMENT


__all__ = ["Intent", "GoalAnalyzer", "_MEMORY_STORE_RE", "_MEMORY_RECALL_RE"]
