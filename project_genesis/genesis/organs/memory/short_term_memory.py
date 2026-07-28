"""
Short-term memory: a small, bounded, in-process buffer of the most
recent conversation turns. Not persisted to disk — it exists to give
the reasoning organ recent context without a storage round-trip. When
an entry ages out of this buffer it is already safely in episodic
long-term memory (see long_term_memory.py), so nothing is lost.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field


@dataclass
class ConversationTurn:
    role: str
    text: str
    timestamp: float = field(default_factory=time.time)


class ShortTermMemory:
    """A capped rolling window of recent conversation turns."""

    def __init__(self, *, capacity: int = 20) -> None:
        self._buffer: deque[ConversationTurn] = deque(maxlen=capacity)

    def add(self, role: str, text: str) -> None:
        self._buffer.append(ConversationTurn(role=role, text=text))

    def recent(self, limit: int | None = None) -> list[ConversationTurn]:
        turns = list(self._buffer)
        return turns if limit is None else turns[-limit:]

    def search(self, query: str) -> list[ConversationTurn]:
        needle = query.lower()
        return [turn for turn in self._buffer if needle in turn.text.lower()]

    def __len__(self) -> int:
        return len(self._buffer)
