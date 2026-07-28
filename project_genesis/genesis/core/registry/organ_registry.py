"""
The Organ Registry: discovers organs under ``genesis.organs`` and
``genesis.plugins``, validates them, resolves load order from their
declared dependencies, instantiates them with the shared event bus,
and attaches them. The Kernel calls this once at boot; no organ is
ever imported by name anywhere else in the framework, which is what
lets new organs be added without editing kernel.py.
"""

from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import TYPE_CHECKING

from genesis.core.security.permissions import PluginValidator
from genesis.interfaces.organ import Organ, OrganMetadata

if TYPE_CHECKING:
    from genesis.core.events.bus import EventBus


class CircularDependencyError(RuntimeError):
    """Raised when discovered organs have a dependency cycle."""

    def __init__(self, remaining: list[str]) -> None:
        super().__init__(f"Circular or unresolvable organ dependency among: {remaining}")


class OrganRegistry:
    """Discovers, validates, orders, instantiates, and attaches organs."""

    def __init__(self, bus: "EventBus") -> None:
        self._bus = bus
        self._validator = PluginValidator()
        self._organs: dict[str, Organ] = {}
        self._metadata: dict[str, OrganMetadata] = {}

    def discover_package(self, package_name: str) -> list[tuple[str, type[Organ]]]:
        """Import every submodule under ``package_name`` and collect
        the ``ORGAN_CLASS`` each one exposes. Modules without a valid
        organ class are skipped, not fatal, so one broken plugin
        cannot take down the whole discovery pass."""
        discovered: list[tuple[str, type[Organ]]] = []
        try:
            package: ModuleType = importlib.import_module(package_name)
        except ImportError:
            return discovered

        if not hasattr(package, "__path__"):
            return discovered

        for module_info in pkgutil.walk_packages(package.__path__, prefix=f"{package_name}."):
            try:
                module = importlib.import_module(module_info.name)
            except ImportError:
                continue
            try:
                self._validator.validate(module_info.name, module)
            except ValueError:
                continue
            organ_class = module.ORGAN_CLASS
            discovered.append((module_info.name, organ_class))
        return discovered

    def _resolve_order(self, classes: list[type[Organ]]) -> list[type[Organ]]:
        """Topologically sort organ classes by their declared
        ``metadata.depends_on`` names."""
        by_name = {cls.metadata.name: cls for cls in classes}
        resolved: list[type[Organ]] = []
        resolved_names: set[str] = set()
        remaining = list(classes)

        while remaining:
            progressed = False
            still_remaining = []
            for cls in remaining:
                deps = cls.metadata.depends_on
                if deps.issubset(resolved_names):
                    resolved.append(cls)
                    resolved_names.add(cls.metadata.name)
                    progressed = True
                else:
                    still_remaining.append(cls)
            remaining = still_remaining
            if not progressed:
                raise CircularDependencyError([c.metadata.name for c in remaining])

        return resolved

    def load_all(self, package_names: list[str]) -> None:
        """Discover organs from every package in ``package_names``,
        resolve dependency order, then instantiate and attach each
        one exactly once."""
        all_classes: list[type[Organ]] = []
        for package_name in package_names:
            for _module_name, organ_class in self.discover_package(package_name):
                if organ_class.metadata.name in self._metadata:
                    continue  # already loaded (e.g. discovered from two packages)
                all_classes.append(organ_class)
                self._metadata[organ_class.metadata.name] = organ_class.metadata

        for organ_class in self._resolve_order(all_classes):
            instance = organ_class(self._bus)
            instance.attach()
            self._organs[organ_class.metadata.name] = instance

    def get(self, name: str) -> Organ:
        """Return the loaded organ instance registered under ``name``."""
        return self._organs[name]

    def organ_names(self) -> list[str]:
        return sorted(self._organs.keys())

    def describe_all(self) -> dict[str, dict[str, object]]:
        return {name: organ.describe() for name, organ in self._organs.items()}
