"""
Lifecycle state machine for the Genesis Kernel.

Defines the full set of states a running Genesis instance can occupy and
the legal transitions between them. The Kernel is the only object
permitted to trigger a transition; organs observe lifecycle changes via
the ``lifecycle.changed`` event rather than mutating state directly.
"""

from __future__ import annotations

import enum
import time
from dataclasses import dataclass, field


class LifecycleState(enum.Enum):
    """Every state a Genesis Kernel instance can be in."""

    BOOT = "boot"
    INITIALIZING = "initializing"
    READY = "ready"
    WORKING = "working"
    IDLE = "idle"
    SLEEPING = "sleeping"
    SHUTDOWN = "shutdown"
    RECOVERY = "recovery"


# Legal transitions: current state -> allowed next states.
_TRANSITIONS: dict[LifecycleState, frozenset[LifecycleState]] = {
    LifecycleState.BOOT: frozenset({LifecycleState.INITIALIZING, LifecycleState.RECOVERY}),
    LifecycleState.INITIALIZING: frozenset({LifecycleState.READY, LifecycleState.RECOVERY}),
    LifecycleState.READY: frozenset(
        {LifecycleState.WORKING, LifecycleState.IDLE, LifecycleState.SHUTDOWN, LifecycleState.RECOVERY}
    ),
    LifecycleState.WORKING: frozenset(
        {LifecycleState.READY, LifecycleState.IDLE, LifecycleState.RECOVERY, LifecycleState.SHUTDOWN}
    ),
    LifecycleState.IDLE: frozenset(
        {LifecycleState.WORKING, LifecycleState.SLEEPING, LifecycleState.SHUTDOWN, LifecycleState.RECOVERY}
    ),
    LifecycleState.SLEEPING: frozenset({LifecycleState.IDLE, LifecycleState.SHUTDOWN, LifecycleState.RECOVERY}),
    LifecycleState.RECOVERY: frozenset({LifecycleState.INITIALIZING, LifecycleState.SHUTDOWN}),
    LifecycleState.SHUTDOWN: frozenset(),
}


class IllegalLifecycleTransition(RuntimeError):
    """Raised when an attempted state transition is not permitted."""

    def __init__(self, current: LifecycleState, requested: LifecycleState) -> None:
        super().__init__(
            f"Cannot transition from {current.value!r} to {requested.value!r}; "
            f"allowed next states are {sorted(s.value for s in _TRANSITIONS[current])}"
        )
        self.current = current
        self.requested = requested


@dataclass
class LifecycleTransitionRecord:
    """A single recorded lifecycle transition, for diagnostics/history."""

    previous: LifecycleState
    current: LifecycleState
    timestamp: float = field(default_factory=time.time)


class LifecycleManager:
    """Owns the current lifecycle state and enforces legal transitions."""

    def __init__(self) -> None:
        self._state: LifecycleState = LifecycleState.BOOT
        self._history: list[LifecycleTransitionRecord] = []

    @property
    def state(self) -> LifecycleState:
        return self._state

    @property
    def history(self) -> tuple[LifecycleTransitionRecord, ...]:
        return tuple(self._history)

    def transition_to(self, next_state: LifecycleState) -> LifecycleTransitionRecord:
        """Move to ``next_state`` if the transition is legal, else raise."""
        if next_state not in _TRANSITIONS[self._state]:
            raise IllegalLifecycleTransition(self._state, next_state)
        record = LifecycleTransitionRecord(previous=self._state, current=next_state)
        self._state = next_state
        self._history.append(record)
        return record
