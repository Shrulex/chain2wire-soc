"""Minimal internal-only HTTP sinkhole for synthetic exfiltration fixtures."""
from __future__ import annotations

import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


MAX_BODY_BYTES = 4096


class SinkholeHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        event = {
            "peer_ip": self.client_address[0],
            "peer_port": self.client_address[1],
        }
        print("SINKHOLE_CONNECTION " + json.dumps(event, sort_keys=True), flush=True)

    def log_message(self, _format: str, *_args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path != "/healthz":
            self.send_error(404)
            return
        body = b"ok"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/upload":
            self.send_error(404)
            return
        try:
            body_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(400)
            return
        if body_length < 0 or body_length > MAX_BODY_BYTES:
            self.send_error(413)
            return

        body = self.rfile.read(body_length)
        if len(body) != body_length:
            self.send_error(400)
            return

        event = {
            "path": self.path,
            "bytes_received": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
        print("SINKHOLE_EVENT " + json.dumps(event, sort_keys=True), flush=True)
        response = b"recorded"
        self.send_response(200)
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8765), SinkholeHandler)
    server.daemon_threads = True
    print("SINKHOLE_READY", flush=True)
    server.serve_forever(poll_interval=0.2)


if __name__ == "__main__":
    main()
