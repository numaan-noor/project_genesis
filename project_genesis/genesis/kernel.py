"""
The Genesis Kernel.

This is the only permanent core of the framework. It owns lifecycle,
the event bus, configuration, storage backend selection, security,
diagnostics, the scheduler, and organ/plugin discovery and loading —
nothing else. Every capability (chat, memory, reasoning, learning,
planning, reflection, vision, voice, internet) lives in an organ under
``genesis.organs`` or ``genesis.plugins``, discovered automatically at
boot. This file should almost never need to change when a new organ is
added.
"""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any

from genesis.core.configuration.config import GenesisConfig
from genesis.core.diagnostics.diagnostics import Diagnostics
from genesis.core.events.bus import EventBus
from genesis.core.lifecycle import LifecycleManager, LifecycleState
from genesis.core.registry.organ_registry import OrganRegistry
from genesis.core.scheduler.scheduler import Scheduler
from genesis.core.security.permissions import PermissionManager
from genesis.core.storage import create_backend

#: Packages the registry scans for organs at boot. Adding a new organ
#: package here is the only case that ever touches this file; adding a
#: new organ *module* inside an existing package requires no edit here.
_ORGAN_PACKAGES = ["genesis.organs", "genesis.plugins"]


class GenesisKernel:
    """The Kernel: identity, lifecycle, event bus, and organ loading."""

    def __init__(self, config: GenesisConfig | None = None) -> None:
        self.config = config or GenesisConfig.load()
        self.identity: dict[str, Any] = {
            "name": "Genesis",
            "creator": self.config.creator_name,
            "instance_id": str(uuid.uuid4()),
            "booted_at": time.time(),
        }

        self.lifecycle = LifecycleManager()  # starts in BOOT
        self.bus = EventBus()
        self.security = PermissionManager()
        self.registry = OrganRegistry(self.bus)
        self.diagnostics = Diagnostics(lifecycle=self.lifecycle, bus=self.bus, registry=self.registry)
        self.scheduler = Scheduler()

        self.storage_backend = create_backend(
            self.config.storage_backend, **self._storage_backend_kwargs()
        )

        # Dependency injection: organs read shared infrastructure from
        # the bus's context rather than the Kernel importing organs or
        # organs importing each other.
        self.bus.context.update(
            {
                "config": self.config,
                "storage_backend": self.storage_backend,
                "security": self.security,
                "registry_lookup": self.registry.get,
            }
        )

    def _storage_backend_kwargs(self) -> dict[str, Any]:
        """Map the configured storage_backend kind to the constructor
        kwargs it actually needs. json/sqlite take a file ``path``;
        postgres/mongo/redis take a connection string instead -- reusing
        ``path=`` for all of them (the previous behavior) made every
        non-default backend fail with a confusing KeyError."""
        kind = self.config.storage_backend.strip().lower()
        if kind in ("json", "sqlite"):
            return {"path": Path(self.config.storage_path)}
        if kind in ("postgres", "postgresql"):
            return {"dsn": self.config.storage_dsn}
        if kind in ("mongo", "mongodb"):
            return {"connection_string": self.config.storage_dsn, "database": self.config.storage_database}
        if kind == "redis":
            return {"url": self.config.storage_dsn or "redis://localhost:6379/0"}
        # Unknown kind: fall through with path= so create_backend's own
        # ValueError("Unknown storage backend kind") is what surfaces.
        return {"path": Path(self.config.storage_path)}

    def boot(self) -> None:
        """Run the synchronous part of the boot sequence: initialize,
        discover/load organs, and become ready. Deliberately does NOT
        start the scheduler, so this is safe to call outside a running
        event loop (e.g. in tests or before ``asyncio.run`` begins).
        Call ``activate_scheduler`` afterward, from within a running
        event loop, to start heartbeat/reflection/cleanup jobs."""
        self.lifecycle.transition_to(LifecycleState.INITIALIZING)
        self.registry.load_all(_ORGAN_PACKAGES)
        self.lifecycle.transition_to(LifecycleState.READY)

    def activate_scheduler(self) -> None:
        """Register and start background jobs. Must be called from
        within a running asyncio event loop (e.g. inside an async
        function under ``asyncio.run``)."""
        self._schedule_background_jobs()
        self.scheduler.start()

    def _schedule_background_jobs(self) -> None:
        async def heartbeat() -> None:
            self.diagnostics.record_heartbeat()

        async def reflection_cycle() -> None:
            if "reflection" in self.registry.organ_names():
                await self.bus.emit("reflection.run", {})

        async def memory_cleanup() -> None:
            await self.bus.emit("memory.cleanup", {"max_age_seconds": 604_800.0})

        self.scheduler.add_job("heartbeat", self.config.heartbeat_interval_seconds, heartbeat)
        self.scheduler.add_job(
            "reflection", self.config.reflection_interval_seconds, reflection_cycle
        )
        self.scheduler.add_job(
            "memory_cleanup", self.config.memory_cleanup_interval_seconds, memory_cleanup
        )

    async def think(self, text: str) -> str:
        """Route a piece of input text through Genesis and return a
        reply. This is the one method any interface (chat, HTTP,
        voice, ...) needs to call — the direct evolution of
        ``GenesisMind.think`` from genesis_mind.py."""
        previous_state = self.lifecycle.state
        if previous_state is LifecycleState.READY:
            self.lifecycle.transition_to(LifecycleState.WORKING)

        await self.bus.emit("user.message", {"text": text})
        reasoning = self.registry.get("reasoning")
        reply: str = await reasoning.generate_reply(text)  # type: ignore[attr-defined]

        if self.lifecycle.state is LifecycleState.WORKING:
            self.lifecycle.transition_to(LifecycleState.READY)
        return reply

    async def shutdown(self) -> None:
        """Gracefully stop the scheduler and transition to SHUTDOWN."""
        await self.scheduler.stop()
        if self.lifecycle.state is not LifecycleState.SHUTDOWN:
            # SHUTDOWN is reachable from READY/WORKING/IDLE/SLEEPING/RECOVERY;
            # fall back through READY if we're in an unexpected state.
            if self.lifecycle.state not in (
                LifecycleState.READY,
                LifecycleState.WORKING,
                LifecycleState.IDLE,
                LifecycleState.SLEEPING,
                LifecycleState.RECOVERY,
            ):
                self.lifecycle.transition_to(LifecycleState.READY)
            self.lifecycle.transition_to(LifecycleState.SHUTDOWN)

    def status(self) -> dict[str, Any]:
        """A JSON-serializable snapshot of Kernel + organ state."""
        return {
            "identity": self.identity,
            "lifecycle_state": self.lifecycle.state.value,
            "organs": self.registry.organ_names(),
            "organ_details": self.registry.describe_all(),
            "diagnostics": self.diagnostics.snapshot(),
        }
