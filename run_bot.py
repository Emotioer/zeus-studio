#!/usr/bin/env python3
# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Entry point: BOT_TOKEN=... python3 run_bot.py

Hosts like Render need the service to bind $PORT; a tiny health server
answers on it while the bot polls Telegram in the main thread."""
import os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _start_health_server():
    port = int(os.environ.get("PORT", "8080"))

    class Health(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write("zeus bot alive".encode())

        def log_message(self, *a):
            pass

    threading.Thread(target=HTTPServer(("0.0.0.0", port), Health).serve_forever,
                     daemon=True).start()


if __name__ == "__main__":
    _start_health_server()
    from bot.app import main
    main()
