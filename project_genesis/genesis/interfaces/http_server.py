"""
HTTP interface for the Kernel.

This is the evolved replacement for the top-level genesis_server.py
prototype: instead of bridging the browser visualization directly to
``GenesisMind``, it bridges to the full ``GenesisKernel`` — organs,
event bus, scheduler, and all. The legacy genesis_server.py /
genesis_mind.py pair is left completely untouched for backward
compatibility; this module is the new, equivalent path through the
production architecture.

Run:
    python -m genesis.interfaces.http_server

Then open the printed URL. The same genesis_brain_3d.html visualization
now reflects the real GenesisKernel's replies and memory.
"""

from __future__ import annotations

import asyncio
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from genesis.kernel import GenesisKernel

HTML_FILE = Path(__file__).parent / "genesis_brain_3d.html"


def _status_for_visualization(kernel: GenesisKernel) -> dict:
    """Reshape GenesisKernel.status() into the flat
    {identity: {instance_id}, facts_known} shape genesis_brain_3d.html
    expects — the same shape the legacy genesis_server.py returns."""
    full_status = kernel.status()
    memory_details = full_status["organ_details"].get("memory", {})
    return {
        "identity": {"instance_id": kernel.identity["instance_id"]},
        "facts_known": memory_details.get("facts_known", 0),
    }


def _make_handler(kernel: GenesisKernel) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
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

        def do_GET(self) -> None:  # noqa: N802
            if self.path in ("/", "/index.html"):
                self._send_html(200, HTML_FILE.read_text(encoding="utf-8"))
                return
            if self.path == "/api/status":
                self._send_json(200, _status_for_visualization(kernel))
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

            reply = asyncio.run(kernel.think(text))
            self._send_json(200, {"reply": reply, "status": _status_for_visualization(kernel)})

        def log_message(self, format_str: str, *args: object) -> None:  # noqa: A002
            print(f"[genesis-http] {self.address_string()} - {format_str % args}")

    return Handler


def main() -> None:
    kernel = GenesisKernel()
    kernel.boot()

    host, port = kernel.config.http_host, kernel.config.http_port
    server = ThreadingHTTPServer((host, port), _make_handler(kernel))
    display_host = "localhost" if host == "0.0.0.0" else host
    url = f"http://{display_host}:{port}"
    print("=" * 50)
    print("  GENESIS (production kernel) is alive.")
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
