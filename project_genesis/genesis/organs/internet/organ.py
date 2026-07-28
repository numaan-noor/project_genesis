"""
The Internet organ.

Unlike Vision and Voice, a basic HTTP client is genuinely implementable
with the standard library alone, so this organ provides one for real.
Browser automation (JS rendering) and web search (needs a search
provider/API key) are not implemented for the same reason as Vision/
Voice: they need infrastructure this project doesn't have configured,
so those methods raise ``NotImplementedError`` honestly rather than
faking results.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from genesis.interfaces.organ import Organ, OrganMetadata


@dataclass
class HttpResponse:
    status_code: int
    body: str


class InternetOrgan(Organ):
    """Provides a real HTTP client; browser and search remain
    unimplemented and say so explicitly."""

    metadata = OrganMetadata(
        name="internet",
        version="0.2.0",
        description="HTTP client (implemented); browser and search (not yet implemented).",
    )

    def register(self) -> None:
        self.bus.subscribe("internet.fetch", self._on_fetch)

    async def _on_fetch(self, payload: dict[str, Any]) -> dict[str, object]:
        response = self.fetch(payload["url"], timeout_seconds=payload.get("timeout_seconds", 10.0))
        return {"status_code": response.status_code, "body": response.body}

    def fetch(self, url: str, *, timeout_seconds: float = 10.0) -> HttpResponse:
        """Perform a real HTTP GET request and return the response."""
        request = urllib.request.Request(url, headers={"User-Agent": "Genesis/2.0"})
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as response:  # noqa: S310
                body = response.read().decode("utf-8", errors="replace")
                return HttpResponse(status_code=response.status, body=body)
        except urllib.error.HTTPError as exc:
            return HttpResponse(status_code=exc.code, body=str(exc))

    def browse(self, url: str) -> None:
        raise NotImplementedError(
            "Browser automation is registered but not yet implemented: it needs a "
            "JavaScript-capable rendering engine not bundled with Genesis."
        )

    def search(self, query: str) -> None:
        raise NotImplementedError(
            "Web search is registered but not yet implemented: it needs a "
            "configured search provider/API key that isn't set up here."
        )

    def describe(self) -> dict[str, object]:
        base = super().describe()
        base["implemented_capabilities"] = ["fetch"]
        base["unimplemented_capabilities"] = ["browse", "search"]
        return base


ORGAN_CLASS = InternetOrgan
