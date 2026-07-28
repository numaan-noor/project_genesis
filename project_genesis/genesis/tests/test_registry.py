"""Unit tests for genesis.core.registry.organ_registry.OrganRegistry."""

from __future__ import annotations

import pytest

from genesis.core.events.bus import EventBus
from genesis.core.registry.organ_registry import CircularDependencyError, OrganRegistry
from genesis.interfaces.organ import Organ, OrganMetadata


class _OrganA(Organ):
    metadata = OrganMetadata(name="a")

    def register(self) -> None:
        pass


class _OrganB(Organ):
    metadata = OrganMetadata(name="b", depends_on=frozenset({"a"}))

    def register(self) -> None:
        pass


class _OrganCircular1(Organ):
    metadata = OrganMetadata(name="circ1", depends_on=frozenset({"circ2"}))

    def register(self) -> None:
        pass


class _OrganCircular2(Organ):
    metadata = OrganMetadata(name="circ2", depends_on=frozenset({"circ1"}))

    def register(self) -> None:
        pass


def test_resolve_order_respects_dependencies() -> None:
    registry = OrganRegistry(EventBus())
    ordered = registry._resolve_order([_OrganB, _OrganA])
    assert [cls.metadata.name for cls in ordered] == ["a", "b"]


def test_resolve_order_raises_on_circular_dependency() -> None:
    registry = OrganRegistry(EventBus())
    with pytest.raises(CircularDependencyError):
        registry._resolve_order([_OrganCircular1, _OrganCircular2])


def test_real_organ_packages_are_discovered_and_loaded() -> None:
    bus = EventBus()
    from genesis.core.configuration.config import GenesisConfig

    bus.context["config"] = GenesisConfig.load()
    registry = OrganRegistry(bus)
    registry.load_all(["genesis.organs"])

    names = registry.organ_names()
    for expected in ["chat", "memory", "reasoning", "learning", "reflection", "planning", "vision", "voice", "internet"]:
        assert expected in names


def test_get_returns_the_loaded_instance() -> None:
    bus = EventBus()
    registry = OrganRegistry(bus)
    registry.load_all_classes = None  # not used; kept for readability
    registry._organs["a"] = _OrganA(bus)
    assert isinstance(registry.get("a"), _OrganA)
