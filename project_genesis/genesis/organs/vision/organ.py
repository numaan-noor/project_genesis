"""
The Vision organ.

Real image processing, OCR, object detection, and scene analysis need
either an external model/API (which this project's own ground rules
forbid integrating — no OpenAI/Claude/Gemini/etc.) or a substantial
native computer-vision stack that isn't feasible to fabricate here.

Rather than fake capability with a stub that silently returns made-up
results, this organ is fully wired into the Kernel — it registers,
appears in diagnostics, and responds to its event — but its actual
capability method raises ``NotImplementedError`` with a clear message.
This keeps the architecture honest: Genesis reports accurately on what
it can and cannot yet do.
"""

from __future__ import annotations

from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


class VisionOrgan(Organ):
    """Placeholder-free, honestly-unimplemented vision capability."""

    metadata = OrganMetadata(
        name="vision",
        version="0.1.0",
        description="Image processing, OCR, object detection, scene analysis (not yet implemented).",
    )

    def register(self) -> None:
        self.bus.subscribe("vision.analyze_image", self._on_analyze_image)

    async def _on_analyze_image(self, payload: dict[str, Any]) -> None:
        self.analyze_image(payload.get("image_path", ""))

    def analyze_image(self, image_path: str) -> None:
        raise NotImplementedError(
            "Vision is registered but not yet implemented: it needs either an "
            "external vision model (disallowed by this project's rules) or a "
            "native computer-vision pipeline that hasn't been built yet."
        )

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base["implemented"] = False
        return base


ORGAN_CLASS = VisionOrgan
