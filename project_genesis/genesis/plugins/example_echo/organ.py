"""
Example Echo plugin — demonstrates that a third-party capability
placed under genesis/plugins is discovered and loaded exactly like a
built-in organ under genesis/organs, with zero changes to kernel.py or
the registry. This one genuinely works: it answers ``echo.ping`` events.
"""

from __future__ import annotations

from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


class EchoPlugin(Organ):
    """A minimal, fully working example plugin."""

    metadata = OrganMetadata(
        name="echo_plugin",
        version="1.0.0",
        description="Example third-party plugin: echoes back whatever it is sent.",
    )

    def register(self) -> None:
        self.bus.subscribe("echo.ping", self._on_ping)

    async def _on_ping(self, payload: dict[str, Any]) -> str:
        return f"echo: {payload.get('message', '')}"


ORGAN_CLASS = EchoPlugin
