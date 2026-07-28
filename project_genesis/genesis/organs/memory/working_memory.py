"""
Working memory: ephemeral, in-process scratch space for whatever the
reasoning organ is thinking about *right now*. Never persisted, and
cleared as soon as the current exchange is done — this is deliberately
the least durable of the memory tiers.
"""

from __future__ import annotations

from typing import Any


class WorkingMemory:
    """A small scratchpad dict, scoped to the current exchange."""

    def __init__(self) -> None:
        self._scratch: dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self._scratch[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._scratch.get(key, default)

    def clear(self) -> None:
        self._scratch.clear()

    def snapshot(self) -> dict[str, Any]:
        return dict(self._scratch)
