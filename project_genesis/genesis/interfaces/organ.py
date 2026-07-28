"""
The Organ interface — the contract every capability module (chat,
memory, reasoning, learning, planning, reflection, vision, voice,
internet) must satisfy to be discovered and loaded by the Kernel.

The Kernel depends only on this interface, never on a concrete organ
class. New organs are added by dropping a module under genesis/organs
or genesis/plugins that exposes an ``ORGAN_CLASS`` implementing
``Organ`` — the Kernel's registry does the rest.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from genesis.core.events.bus import EventBus


@dataclass(frozen=True)
class OrganMetadata:
    """Declarative metadata a plugin discovery pass needs, without
    having to instantiate the organ first."""

    name: str
    version: str = "1.0.0"
    description: str = ""
    depends_on: frozenset[str] = field(default_factory=frozenset)


class Organ(ABC):
    """Base class for every independently pluggable Genesis capability.

    Organs never instantiate other organs directly and never call each
    other's methods directly — all cross-organ communication goes
    through the ``EventBus`` handed to ``attach``. This is what lets
    the Kernel add, remove, or replace organs without any other organ
    (or kernel.py itself) needing to change.
    """

    metadata: OrganMetadata

    def __init__(self, bus: "EventBus") -> None:
        self.bus = bus
        self._attached = False

    def attach(self) -> None:
        """Subscribe this organ's event handlers to the bus. Called
        exactly once by the registry after dependency resolution."""
        if self._attached:
            return
        self.register()
        self._attached = True

    @abstractmethod
    def register(self) -> None:
        """Subscribe event handlers via ``self.bus.subscribe(...)``.
        Must not perform I/O beyond wiring handlers."""
        raise NotImplementedError

    def describe(self) -> dict[str, object]:
        """A JSON-serializable snapshot of this organ's public state,
        used by diagnostics. Organs may override for richer detail."""
        return {
            "name": self.metadata.name,
            "version": self.metadata.version,
            "attached": self._attached,
        }
