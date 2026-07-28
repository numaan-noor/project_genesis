"""
Inference Engine: pure text-pattern reasoning for the intents that
don't need memory lookups or computation — identity, greetings, and
help. Kept separate from the Decision Engine so new inference rules
can be added without touching orchestration logic.
"""

from __future__ import annotations


class InferenceEngine:
    """Answers the simple, self-contained intents directly."""

    def __init__(self, creator_name: str) -> None:
        self._creator_name = creator_name

    def identity_reply(self) -> str:
        return f"I am Genesis. I was created by {self._creator_name}, my creator."

    def greeting_reply(self) -> str:
        return "Hello. I'm Genesis. What can I help you think through?"

    def help_reply(self) -> str:
        return (
            "I can hold a conversation, remember facts you teach me "
            "(e.g. 'remember Numaan is my creator'), recall them later "
            "(e.g. 'who is Numaan?'), and evaluate arithmetic expressions "
            "(e.g. '12 * (4 + 1)')."
        )
