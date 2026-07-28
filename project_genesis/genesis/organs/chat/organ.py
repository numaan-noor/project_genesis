"""
The Chat organ: the conversational interface as a pluggable
capability, not as the Mind itself. It owns conversation-session
bookkeeping and delegates all actual thinking to the Reasoning organ
via the Kernel's routing — Chat never computes a reply on its own.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChatSession:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    turn_count: int = 0


from genesis.interfaces.organ import Organ, OrganMetadata  # noqa: E402


class ChatOrgan(Organ):
    """Owns conversation sessions and formats input/output. Contains no
    reasoning or memory logic — those live in their own organs."""

    metadata = OrganMetadata(
        name="chat",
        version="2.0.0",
        description="Conversation sessions, input parsing, response formatting.",
    )

    def __init__(self, bus: Any) -> None:
        super().__init__(bus)
        self._sessions: dict[str, ChatSession] = {}

    def register(self) -> None:
        self.bus.subscribe("chat.session_started", self._on_session_started)

    async def _on_session_started(self, payload: dict[str, Any]) -> None:
        session = ChatSession()
        self._sessions[session.session_id] = session

    def start_session(self) -> ChatSession:
        session = ChatSession()
        self._sessions[session.session_id] = session
        return session

    def format_input(self, raw_text: str) -> str:
        """Normalize raw user input before it reaches Reasoning."""
        return raw_text.strip()

    def format_output(self, reply: str) -> str:
        """Format a reply for display. Kept trivial today; this is the
        seam where markdown rendering, streaming chunking, or a
        persona-specific voice would be added later without touching
        Reasoning or Memory."""
        return reply

    def record_turn(self, session_id: str) -> None:
        if session_id in self._sessions:
            self._sessions[session_id].turn_count += 1

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base["active_sessions"] = len(self._sessions)
        return base


ORGAN_CLASS = ChatOrgan
