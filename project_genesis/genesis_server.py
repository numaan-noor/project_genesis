"""
Genesis Server
==============

This is the connective tissue between the real Mind (genesis_mind.py) and
the 3D browser visualization (genesis_brain_3d.html). It is a small,
dependency-free local HTTP server, using only Python's standard library.

Run:
    python genesis_server.py

Then open the printed URL in a browser. Every reply the visualization
shows, and every fact it remembers, now comes from the actual
GenesisMind kernel running in this process — the visualization is a
real-time window into the Mind, not a simulation of it.

Endpoints
---------
GET  /                shortcut for /genesis_brain_3d.html
GET  /genesis_brain_3d.html   serves the visualization page
GET  /api/status       current kernel identity + memory stats, as JSON
POST /api/think        body: {"text": "..."} -> {"reply": "...", "status": {...}}
"""

from __future__ import annotations

import asyncio
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import os

from genesis_mind import GenesisMind

# 0.0.0.0 (not "localhost") so the port is reachable from outside the
# process -- required when this runs inside a Docker container.
# Override with GENESIS_HOST / GENESIS_PORT env vars if needed.
HOST = os.environ.get("GENESIS_HOST", "0.0.0.0")
PORT = int(os.environ.get("GENESIS_PORT", "8765"))
HTML_FILE = Path(__file__).parent / "genesis_brain_3d.html"

# One Mind instance, shared for the life of the server process, so memory
# persists across every request in this session (and to disk via genesis_mind.py).
mind = GenesisMind()


class GenesisRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status_code: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (stdlib naming convention)
        if self.path in ("/", "/genesis_brain_3d.html", "/index.html"):
            if not HTML_FILE.exists():
                self._send_html(500, "<h1>genesis_brain_3d.html not found next to genesis_server.py</h1>")
                return
            self._send_html(200, HTML_FILE.read_text(encoding="utf-8"))
            return

        if self.path == "/api/status":
            self._send_json(200, mind.status())
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/think":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length else b"{}"

        try:
            data = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Request body must be valid JSON."})
            return

        text = str(data.get("text", "")).strip()
        if not text:
            self._send_json(400, {"error": "Missing required field 'text'."})
            return

        # This is the real call into the Mind. The reply below is generated
        # entirely by genesis_mind.py's Kernel + Memory + Reasoning abilities.
        reply = asyncio.run(mind.think(text))
        self._send_json(200, {"reply": reply, "status": mind.status()})

    def log_message(self, format_str: str, *args: object) -> None:  # noqa: A002
        print(f"[genesis] {self.address_string()} - {format_str % args}")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), GenesisRequestHandler)
    display_host = "localhost" if HOST == "0.0.0.0" else HOST
    url = f"http://{display_host}:{PORT}"
    print("=" * 50)
    print("  GENESIS is alive.")
    print(f"  Open {url} in your browser.")
    print("  Press Ctrl+C to stop.")
    print("=" * 50)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Genesis.")
        server.shutdown()


if __name__ == "__main__":
    main()
