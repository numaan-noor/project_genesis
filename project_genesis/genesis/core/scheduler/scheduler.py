"""
The Scheduler: runs periodic background jobs — heartbeat, reflection
cycles, memory cleanup, and any other recurring job an organ registers
— on top of asyncio, without any organ needing its own timer loop.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Awaitable, Callable

logger = logging.getLogger("genesis.scheduler")

Job = Callable[[], Awaitable[None]]


@dataclass
class ScheduledJob:
    name: str
    interval_seconds: float
    job: Job


class Scheduler:
    """Runs a set of named async jobs on independent fixed intervals.

    A failing job is logged and rescheduled rather than allowed to
    crash the whole scheduler — one broken periodic task (e.g. a buggy
    reflection cycle) should never stop the heartbeat.
    """

    def __init__(self) -> None:
        self._jobs: dict[str, ScheduledJob] = {}
        self._tasks: list[asyncio.Task[None]] = []
        self._running = False

    def add_job(self, name: str, interval_seconds: float, job: Job) -> None:
        """Register a job to run every ``interval_seconds`` once started."""
        self._jobs[name] = ScheduledJob(name=name, interval_seconds=interval_seconds, job=job)

    async def _run_job_loop(self, scheduled: ScheduledJob) -> None:
        while self._running:
            try:
                await asyncio.sleep(scheduled.interval_seconds)
                if not self._running:
                    break
                await scheduled.job()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 - a broken job must not kill the scheduler
                logger.exception("Scheduled job %r raised an exception", scheduled.name)

    def start(self) -> None:
        """Start every registered job as an independent asyncio task."""
        if self._running:
            return
        self._running = True
        for scheduled in self._jobs.values():
            task = asyncio.ensure_future(self._run_job_loop(scheduled))
            self._tasks.append(task)

    async def stop(self) -> None:
        """Cancel every running job task and wait for clean shutdown."""
        self._running = False
        for task in self._tasks:
            task.cancel()
        for task in self._tasks:
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._tasks.clear()

    def job_names(self) -> list[str]:
        return sorted(self._jobs.keys())
