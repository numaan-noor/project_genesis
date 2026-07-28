"""Integration tests for genesis.kernel.GenesisKernel."""

from __future__ import annotations

import pytest

from genesis.core.configuration.config import GenesisConfig
from genesis.core.lifecycle import LifecycleState
from genesis.kernel import GenesisKernel


def _make_kernel(tmp_path) -> GenesisKernel:
    config = GenesisConfig.load()
    config.storage_path = str(tmp_path / "state.json")
    return GenesisKernel(config)


def test_boot_discovers_all_expected_organs(tmp_path) -> None:
    kernel = _make_kernel(tmp_path)
    kernel.boot()
    names = kernel.registry.organ_names()
    for expected in ["chat", "memory", "reasoning", "learning", "reflection", "planning", "vision", "voice", "internet", "echo_plugin"]:
        assert expected in names
    assert kernel.lifecycle.state is LifecycleState.READY


async def test_think_round_trips_through_reasoning_and_memory(tmp_path) -> None:
    kernel = _make_kernel(tmp_path)
    kernel.boot()

    remember_reply = await kernel.think("remember Numaan is my creator")
    assert "numaan is my creator" in remember_reply.lower()

    recall_reply = await kernel.think("who is Numaan")
    assert recall_reply == "numaan is my creator."

    await kernel.shutdown()


async def test_think_returns_to_ready_after_working(tmp_path) -> None:
    kernel = _make_kernel(tmp_path)
    kernel.boot()
    await kernel.think("hello")
    assert kernel.lifecycle.state is LifecycleState.READY
    await kernel.shutdown()


async def test_shutdown_transitions_to_shutdown_state(tmp_path) -> None:
    kernel = _make_kernel(tmp_path)
    kernel.boot()
    await kernel.shutdown()
    assert kernel.lifecycle.state is LifecycleState.SHUTDOWN


async def test_activate_scheduler_starts_and_stops_cleanly(tmp_path) -> None:
    kernel = _make_kernel(tmp_path)
    kernel.boot()
    kernel.activate_scheduler()
    assert kernel.scheduler.job_names() == ["heartbeat", "memory_cleanup", "reflection"]
    await kernel.shutdown()


def test_status_is_json_serializable(tmp_path) -> None:
    import json

    kernel = _make_kernel(tmp_path)
    kernel.boot()
    json.dumps(kernel.status())  # must not raise
