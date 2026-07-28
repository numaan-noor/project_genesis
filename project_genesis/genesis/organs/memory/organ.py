"""
The Memory organ: the independent, pluggable capability that owns
working, short-term, and long-term (semantic + episodic) memory. This
is the direct evolution of ``MemoryAbility`` from genesis_mind.py,
split along the lines the architecture calls for, and now speaking to
the rest of Genesis purely through events.
"""

from __future__ import annotations

from typing import Any

from genesis.core.storage import create_backend
from genesis.interfaces.organ import Organ, OrganMetadata
from genesis.organs.memory.long_term_memory import LongTermMemory
from genesis.organs.memory.short_term_memory import ShortTermMemory
from genesis.organs.memory.working_memory import WorkingMemory


class MemoryOrgan(Organ):
    """Subscribes to memory-related events and answers them using the
    working/short-term/long-term memory tiers."""

    metadata = OrganMetadata(
        name="memory",
        version="2.0.0",
        description="Working, short-term, and long-term (semantic + episodic) memory.",
    )

    def __init__(self, bus: Any) -> None:
        super().__init__(bus)
        config = self.bus.context.get("config")
        backend = self.bus.context.get("storage_backend")
        if backend is None:
            # Fall back to a sensible default so the organ still works
            # if the Kernel didn't inject a shared backend explicitly.
            storage_path = getattr(config, "storage_path", "genesis_state.json")
            backend = create_backend("json", path=storage_path)
        self.working = WorkingMemory()
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory(backend)

    def register(self) -> None:
        self.bus.subscribe("user.message", self._on_user_message)
        self.bus.subscribe("memory.remember", self._on_remember)
        self.bus.subscribe("memory.recall", self._on_recall)
        self.bus.subscribe("memory.search", self._on_search)
        self.bus.subscribe("memory.cleanup", self._on_cleanup)
        self.bus.subscribe("memory.recent", self._on_recent)

    async def _on_user_message(self, payload: dict[str, Any]) -> None:
        text = payload["text"]
        self.short_term.add("user", text)
        self.long_term.log_event("user", text)

    async def _on_remember(self, payload: dict[str, Any]) -> str:
        key, value = payload["key"], payload["value"]
        self.long_term.remember_fact(key, value)
        return f"Got it. I'll remember that {key.strip().lower()} is {value.strip()}."

    async def _on_recall(self, payload: dict[str, Any]) -> str:
        key = payload["key"].strip().lower()
        value = self.long_term.recall_fact(key)
        if value is not None:
            return f"{key} is {value}."
        return f"I don't have anything stored about '{key}' yet."

    async def _on_search(self, payload: dict[str, Any]) -> list[str]:
        query = payload["query"]
        return self.long_term.search_facts(query) + self.long_term.search_events(query)

    async def _on_recent(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        limit = payload.get("limit")
        turns = self.short_term.recent(limit)
        return [{"role": t.role, "text": t.text, "timestamp": t.timestamp} for t in turns]

    async def _on_cleanup(self, payload: dict[str, Any]) -> int:
        max_age = payload.get("max_age_seconds", 604_800.0)  # default: 7 days
        return self.long_term.compress_old_events(max_age_seconds=max_age)

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base.update(
            {
                "facts_known": len(self.long_term.all_facts()),
                "short_term_turns": len(self.short_term),
            }
        )
        return base


ORGAN_CLASS = MemoryOrgan
