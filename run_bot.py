#!/usr/bin/env python3
# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Entry point: BOT_TOKEN=... python3 run_bot.py

Hosts like Render need the service to bind $PORT; the HTTP server on it
serves health checks plus a tiny JSON API for the Zeus Studio phone app:

  GET  /                      -> health ("zeus bot alive")
  POST /api/render            -> {"id": ...}     body {"topic": "...", "voice"?, "format"?}
  GET  /api/status?id=...     -> {"status": "queued|rendering|done|failed", "error"?}
  GET  /api/video?id=...      -> the mp4 (once status is done)

API requests need the shared-secret header X-Zeus-Key matching env
ZEUS_API_KEY; without that env var the API stays off (health still answers).
Renders go through the same one-at-a-time queue as Telegram requests."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.api_bridge import BRIDGE


def _json_response(handler, code, payload):
    body = json.dumps(payload, ensure_ascii=False).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _start_http_server():
    port = int(os.environ.get("PORT", "8080"))

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _authorized(self):
            key = os.environ.get("ZEUS_API_KEY")
            if not key:
                _json_response(self, 503, {"error": "api disabled"})
                return False
            if self.headers.get("X-Zeus-Key") != key:
                _json_response(self, 403, {"error": "bad key"})
                return False
            if not BRIDGE.ready():
                _json_response(self, 503, {"error": "bot starting, try again"})
                return False
            return True

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/":
                body = "zeus bot alive".encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/status":
                if not self._authorized():
                    return
                api_id = parse_qs(urlparse(self.path).query).get("id", [""])[0]
                job = BRIDGE.get_job(api_id)
                if job is None:
                    _json_response(self, 404, {"error": "unknown id"})
                    return
                payload = {"status": job["status"]}
                if job["error"]:
                    payload["error"] = job["error"]
                _json_response(self, 200, payload)
            elif path == "/api/video":
                if not self._authorized():
                    return
                api_id = parse_qs(urlparse(self.path).query).get("id", [""])[0]
                job = BRIDGE.get_job(api_id)
                if job is None or job["status"] != "done" or not job["out"] \
                        or not os.path.exists(job["out"]):
                    _json_response(self, 404, {"error": "video not ready"})
                    return
                size = os.path.getsize(job["out"])
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(size))
                self.end_headers()
                with open(job["out"], "rb") as f:
                    while True:
                        chunk = f.read(65536)
                        if not chunk:
                            break
                        try:
                            self.wfile.write(chunk)
                        except (BrokenPipeError, ConnectionResetError):
                            break
            else:
                body = "not found".encode()
                self.send_response(404)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def do_POST(self):
            if urlparse(self.path).path != "/api/render":
                body = "not found".encode()
                self.send_response(404)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not self._authorized():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(min(length, 4096)) or b"{}")
            except (ValueError, json.JSONDecodeError):
                _json_response(self, 400, {"error": "bad json"})
                return
            topic = (payload.get("topic") or "").strip()
            if not topic:
                _json_response(self, 400, {"error": "topic required"})
                return
            api_id = BRIDGE.create_job(
                topic,
                voice=(payload.get("voice") or None),
                fmt=(payload.get("format") or None))
            BRIDGE.submit(api_id)
            _json_response(self, 200, {"id": api_id})

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


if __name__ == "__main__":
    _start_http_server()
    from bot.app import main
    main()
