"""
The Voice organ.

Real speech recognition and speech generation need either an external
model/API or platform-specific audio I/O libraries not available in
this environment. As with Vision, this organ is fully wired into the
Kernel's lifecycle and diagnostics, and honestly raises
``NotImplementedError`` from its capability methods instead of faking
audio processing.
"""

from __future__ import annotations

from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


class VoiceOrgan(Organ):
    """Placeholder-free, honestly-unimplemented voice capability."""

    metadata = OrganMetadata(
        name="voice",
        version="0.1.0",
        description="Speech recognition, speech generation, wake word (not yet implemented).",
    )

    def register(self) -> None:
        self.bus.subscribe("voice.transcribe", self._on_transcribe)
        self.bus.subscribe("voice.speak", self._on_speak)

    async def _on_transcribe(self, payload: dict[str, Any]) -> None:
        self.transcribe(payload.get("audio_path", ""))

    async def _on_speak(self, payload: dict[str, Any]) -> None:
        self.speak(payload.get("text", ""))

    def transcribe(self, audio_path: str) -> str:
        raise NotImplementedError(
            "Voice transcription is registered but not yet implemented: it needs "
            "either an external speech model or native audio I/O not available here."
        )

    def speak(self, text: str) -> None:
        raise NotImplementedError(
            "Speech generation is registered but not yet implemented: it needs "
            "either an external speech model or native audio I/O not available here."
        )

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base["implemented"] = False
        return base


ORGAN_CLASS = VoiceOrgan
