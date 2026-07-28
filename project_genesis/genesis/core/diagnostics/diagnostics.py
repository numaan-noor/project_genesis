"""
Diagnostics for the running Kernel: resource usage, heartbeat health,
loaded organs/plugins, and event throughput. Uses only the standard
library (``resource``, ``time``, ``os``) so diagnostics work with zero
extra dependencies.
"""

from __future__ import annotations

import os
import resource
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from genesis.core.events.bus import EventBus
    from genesis.core.lifecycle import LifecycleManager
    from genesis.core.registry.organ_registry import OrganRegistry


@dataclass
class HeartbeatRecord:
    """One recorded heartbeat, used to detect a stalled Kernel."""

    timestamp: float = field(default_factory=time.time)


class Diagnostics:
    """Collects a point-in-time snapshot of Kernel health."""

    def __init__(
        self,
        *,
        lifecycle: "LifecycleManager",
        bus: "EventBus",
        registry: "OrganRegistry",
    ) -> None:
        self._lifecycle = lifecycle
        self._bus = bus
        self._registry = registry
        self._booted_at = time.time()
        self._last_heartbeat: HeartbeatRecord | None = None
        self._error_count = 0

    def record_heartbeat(self) -> None:
        self._last_heartbeat = HeartbeatRecord()

    def record_error(self) -> None:
        self._error_count += 1

    def snapshot(self) -> dict[str, object]:
        """Return a JSON-serializable diagnostics snapshot."""
        usage = resource.getrusage(resource.RUSAGE_SELF)
        # ru_maxrss is kilobytes on Linux, bytes on macOS; normalize to MB best-effort.
        peak_rss_mb = usage.ru_maxrss / 1024 if os.uname().sysname == "Linux" else usage.ru_maxrss / (1024 * 1024)

        return {
            "uptime_seconds": round(time.time() - self._booted_at, 2),
            "lifecycle_state": self._lifecycle.state.value,
            "cpu_time_seconds": round(usage.ru_utime + usage.ru_stime, 3),
            "peak_memory_mb": round(peak_rss_mb, 2),
            "last_heartbeat_seconds_ago": (
                round(time.time() - self._last_heartbeat.timestamp, 2) if self._last_heartbeat else None
            ),
            "active_organs": self._registry.organ_names(),
            "event_counts": self._bus.event_counts,
            "recorded_errors": self._error_count,
        }
