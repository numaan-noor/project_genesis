"""
Security primitives for the Kernel: which capabilities an organ or
plugin is allowed to use, and validation performed before a plugin is
loaded at all.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class PermissionDenied(RuntimeError):
    """Raised when an organ requests a capability it hasn't been
    granted."""

    def __init__(self, organ_name: str, capability: str) -> None:
        super().__init__(f"Organ {organ_name!r} is not permitted to use capability {capability!r}")


@dataclass
class CapabilityGrant:
    """The set of capabilities granted to a single organ."""

    organ_name: str
    capabilities: frozenset[str] = field(default_factory=frozenset)


class PermissionManager:
    """Tracks which capabilities (e.g. "filesystem.write",
    "network.outbound", "storage.read") each organ is allowed to use,
    and enforces that at call time."""

    #: Capabilities every organ receives by default — enough to talk to
    #: the event bus and read/write its own memory, nothing more.
    _BASELINE = frozenset({"event_bus.publish", "event_bus.subscribe", "storage.read", "storage.write"})

    def __init__(self) -> None:
        self._grants: dict[str, CapabilityGrant] = {}

    def grant(self, organ_name: str, *capabilities: str) -> None:
        """Grant additional capabilities to ``organ_name``, beyond the baseline."""
        existing = self._grants.get(organ_name, CapabilityGrant(organ_name, self._BASELINE))
        combined = existing.capabilities | set(capabilities)
        self._grants[organ_name] = CapabilityGrant(organ_name, frozenset(combined))

    def capabilities_for(self, organ_name: str) -> frozenset[str]:
        """Return the full set of capabilities granted to ``organ_name``."""
        return self._grants.get(organ_name, CapabilityGrant(organ_name, self._BASELINE)).capabilities

    def check(self, organ_name: str, capability: str) -> None:
        """Raise ``PermissionDenied`` if ``organ_name`` lacks ``capability``."""
        if capability not in self.capabilities_for(organ_name):
            raise PermissionDenied(organ_name, capability)


class PluginValidator:
    """Validates a discovered plugin module before it is ever
    instantiated, so a malformed or malicious plugin cannot be loaded
    silently."""

    #: Attribute every plugin module must expose.
    REQUIRED_ATTRIBUTE = "ORGAN_CLASS"

    def validate(self, module_name: str, module: object) -> None:
        """Raise ``ValueError`` if ``module`` does not look like a
        valid Genesis organ/plugin module."""
        if not hasattr(module, self.REQUIRED_ATTRIBUTE):
            raise ValueError(
                f"Plugin module {module_name!r} does not define {self.REQUIRED_ATTRIBUTE!r}; "
                "every organ/plugin module must expose its Organ subclass under that name."
            )
        organ_class = getattr(module, self.REQUIRED_ATTRIBUTE)
        if not isinstance(organ_class, type):
            raise ValueError(f"{module_name}.{self.REQUIRED_ATTRIBUTE} must be a class, not an instance.")
