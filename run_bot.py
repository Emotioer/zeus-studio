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
                if job.get("note"):
                    payload["note"] = job["note"]
                _json_response(self, 200, payload)
            elif path == "/api/version":
                if not self._authorized():
                    return
                from bot import config
                _json_response(self, 200, {
                    "sha": os.environ.get("RENDER_GIT_COMMIT", "")[:12],
                    "max_mb": config.MAX_MB,
                    "preset": config.RENDER_PRESET,
                    "crf": config.RENDER_CRF,
                })
            elif path == "/api/templates":
                if not self._authorized():
                    return
                from zeus_studio import formats
                from bot.render_job import TEMPLATE_LABELS
                items = [{"id": "auto", "label": "✨ اختارلي أحسن قالب"}]
                items += [{"id": k, "label": TEMPLATE_LABELS.get(k, k)}
                          for k in formats.FORMATS.keys()]
                _json_response(self, 200, {"templates": items})
            elif path == "/api/studio/templates":
                if not self._authorized():
                    return
                from zeus_studio import scripting
                from bot.render_job import QUALITY as _Q, DEFAULT_QUALITY as _DQ
                _json_response(self, 200, {
                    "templates": scripting.list_templates(),
                    "qualities": [{"id": k, "label_ar": v["label_ar"],
                                   "width": v["width"], "height": v["height"]}
                                  for k, v in _Q.items()],
                    "default_quality": _DQ,
                    "limits": {"words": [scripting.MIN_WORDS, scripting.MAX_WORDS],
                               "seconds": [scripting.MIN_SECONDS, scripting.MAX_SECONDS],
                               "hook_words": scripting.HOOK_WORDS},
                })
            elif path == "/api/studio/world":
                if not self._authorized():
                    return
                from zeus_studio import world
                _json_response(self, 200, world.catalogue())
            elif path == "/api/studio/sound":
                if not self._authorized():
                    return
                from zeus_studio import soundkit, scripting
                tpl = parse_qs(urlparse(self.path).query).get("template", [""])[0]
                if tpl:
                    kit = soundkit.kit_for(tpl)
                    _json_response(self, 200, {"template": tpl, "kit": kit})
                else:
                    _json_response(self, 200, {"kits": [
                        {"template": t["id"], "name_ar": t["name_ar"],
                         "kit": soundkit.kit_for(t["id"])} for t in scripting.TEMPLATES]})
            elif path == "/api/studio/series":
                if not self._authorized():
                    return
                from bot import config
                from zeus_studio import world
                store = world.load_store(os.path.join(config.OUT_ROOT,
                                                      "studio_worlds.json"))
                items = [{"series_id": w.get("series_id"),
                          "title_ar": w.get("title_ar"),
                          "style": w.get("style"),
                          "parts": len(w.get("parts") or []),
                          "cast": w.get("cast"), "places": w.get("places")}
                         for w in store.values()]
                _json_response(self, 200, {"series": items})
            elif path == "/api/voices":
                if not self._authorized():
                    return
                from bot import voices
                from bot.native_relay import NATIVE_VOICE_ID
                items = [{"id": NATIVE_VOICE_ID,
                          "label": "فارا 🎙 (صوت طبيعي، بيتسجّل خصيصًا)"}]
                items += [{"id": v, "label": l} for v, l in voices.MENU]
                _json_response(self, 200, {"voices": items})
            elif path == "/api/videos/list":
                if not self._authorized():
                    return
                items = []
                for h in BRIDGE.videos():
                    items.append({
                        "id": h["id"], "topic": h["topic"],
                        "template": h["template"],
                        "template_label": h["template_label"],
                        "voice": h["voice"], "voice_label": h["voice_label"],
                        "ts": h["ts"], "has_thumb": bool(h.get("thumb")),
                    })
                _json_response(self, 200, {"videos": items})
            elif path == "/api/thumb":
                if not self._authorized():
                    return
                api_id = parse_qs(urlparse(self.path).query).get("id", [""])[0]
                h = BRIDGE.history_entry(api_id)
                if h is None or not h.get("thumb") or not os.path.exists(h["thumb"]):
                    _json_response(self, 404, {"error": "no thumb"})
                    return
                size = os.path.getsize(h["thumb"])
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(size))
                self.end_headers()
                with open(h["thumb"], "rb") as f:
                    self.wfile.write(f.read())
            elif path == "/api/narration/pending":
                if not self._authorized():
                    return
                from bot.native_relay import RELAY
                RELAY.cleanup()
                _json_response(self, 200, {"requests": RELAY.pending()})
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
            path = urlparse(self.path).path
            if path not in ("/api/render", "/api/narration/result",
                            "/api/studio/validate", "/api/studio/script",
                            "/api/studio/world", "/api/studio/sound",
                            "/api/studio/series/plan", "/api/studio/series/commit"):
                body = "not found".encode()
                self.send_response(404)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not self._authorized():
                return
            if path == "/api/narration/result":
                from bot.native_relay import RELAY
                q = parse_qs(urlparse(self.path).query)
                req_id = q.get("req", [""])[0]
                try:
                    idx = int(q.get("i", ["-1"])[0])
                except ValueError:
                    idx = -1
                length = int(self.headers.get("Content-Length", "0"))
                data = self.rfile.read(min(length, 20 * 1024 * 1024))
                if not data or not RELAY.save_result(req_id, idx, data):
                    _json_response(self, 404, {"error": "unknown request/line"})
                    return
                _json_response(self, 200, {"ok": True})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(min(length, 131072)) or b"{}")
            except (ValueError, json.JSONDecodeError):
                _json_response(self, 400, {"error": "bad json"})
                return
            if path == "/api/studio/world":
                from bot import config
                from zeus_studio import world as _w
                store_path = os.path.join(config.OUT_ROOT, "studio_worlds.json")
                store = _w.load_store(store_path)
                action = (payload.get("action") or "new").strip()
                series_id = (payload.get("series_id") or "").strip()
                if action == "new" or not series_id:
                    series_id = series_id or ("s%d" % (len(store) + 1))
                    store[series_id] = _w.new_world(
                        series_id, payload.get("title_ar") or "مسلسل جديد",
                        style=payload.get("style") or "noir-night",
                        cast=payload.get("cast"), place_ids=payload.get("places"),
                        seed=payload.get("seed"))
                else:
                    cur = store.get(series_id) or _w.new_world(series_id, "مسلسل")
                    for k in ("title_ar", "style", "cast", "places", "timeline"):
                        if payload.get(k) is not None:
                            cur[k] = payload[k]
                    if payload.get("style"):
                        cur["style_lock"] = _w.style_lock(payload["style"])
                    store[series_id] = cur
                _w.save_store(store_path, store)
                _json_response(self, 200, {"world": store[series_id]})
                return
            if path in ("/api/studio/series/plan", "/api/studio/series/commit"):
                from bot import config
                from zeus_studio import series_manager as _sm, world as _w
                store_path = os.path.join(config.OUT_ROOT, "studio_worlds.json")
                store = _w.load_store(store_path)
                sid = (payload.get("series_id") or "").strip()
                w = store.get(sid)
                if not w:
                    _json_response(self, 404, {"error": "unknown series"})
                    return
                if path.endswith("plan"):
                    plan = _sm.plan_next(w, payload.get("template") or "series-part",
                                         seed=payload.get("seed"))
                    if plan is None:
                        _json_response(self, 400, {"error": "could not build a part"})
                        return
                    _json_response(self, 200, plan)
                    return
                script = payload.get("script")
                if not isinstance(script, dict):
                    _json_response(self, 400, {"error": "script required"})
                    return
                store[sid] = _sm.commit_part(w, script, payload.get("part"))
                _w.save_store(store_path, store)
                _json_response(self, 200, {"world": store[sid],
                                           "playlist": _sm.playlist(store[sid]),
                                           "summary_ar": _sm.series_summary_ar(store[sid])})
                return
            if path == "/api/studio/sound":
                from zeus_studio import soundkit
                script = payload.get("script") or {}
                if not isinstance(script, dict) or not script.get("scenes"):
                    _json_response(self, 400, {"error": "script with scenes required"})
                    return
                plan = soundkit.build_plan(script, payload.get("template"),
                                           payload.get("durations"))
                _json_response(self, 200, {"plan": plan,
                                           "text_ar": soundkit.plan_text(plan)})
                return
            if path == "/api/studio/validate":
                from zeus_studio import validator
                script = payload.get("script") or {}
                if not isinstance(script, dict):
                    _json_response(self, 400, {"error": "script must be an object"})
                    return
                _json_response(self, 200, validator.validate(
                    script, payload.get("template")))
                return
            if path == "/api/studio/script":
                from zeus_studio import storycraft
                tpl = (payload.get("template") or "horror-tale").strip()
                script = storycraft.compose_with_hook(
                    tpl, payload.get("hook"), seed=payload.get("seed"))
                series_id = (payload.get("series_id") or "").strip()
                if script is not None and series_id:
                    from bot import config
                    from zeus_studio import world as _w
                    store = _w.load_store(os.path.join(config.OUT_ROOT,
                                                       "studio_worlds.json"))
                    w = store.get(series_id)
                    if w:
                        script = _w.apply_world(script, w)
                        recap = _w.recap_line(w, int(payload.get("part") or len(w.get("parts") or []) + 1))
                        if recap:
                            # keep the hook in the first 8 words: the recap is
                            # carried as a card/caption, not spoken first
                            script["recap_ar"] = recap
                if script is None:
                    _json_response(self, 400, {
                        "error": "template unknown or banks too thin",
                        "template": tpl})
                    return
                _json_response(self, 200, {"script": script})
                return
            topic = (payload.get("topic") or "").strip()
            script = payload.get("script")
            if isinstance(script, dict):
                from zeus_studio import validator
                report = validator.validate(script, payload.get("template"))
                if not report["ok"]:
                    _json_response(self, 400, {"error": report["summary_ar"],
                                               "report": report})
                    return
                topic = (topic or script.get("title") or "").strip() or "حكاية"
            if not topic:
                _json_response(self, 400, {"error": "topic required"})
                return
            template = payload.get("template") or payload.get("format") or None
            if template in ("auto", ""):
                template = None  # server picks the best-fitting one
            if isinstance(script, dict):
                # a full script carries its own look; never feed a story
                # template id into the format table
                from zeus_studio import formats as _fmts, scripting as _scr
                if template and template not in _fmts.FORMATS:
                    tpl = _scr.get(template)
                    template = (tpl or {}).get("format") or script.get("format")
                template = template or script.get("format")
            if not isinstance(script, dict) and template:
                # a studio story-template id with no script: compose one that
                # follows that template's shape, then render it
                from zeus_studio import formats as _fmts2, scripting as _scr2, storycraft as _sc2
                if template not in _fmts2.FORMATS and _scr2.get(template):
                    script = _sc2.compose(template, seed=payload.get("seed"))
                    if isinstance(script, dict):
                        template = (_scr2.get(template) or {}).get("format") or script.get("format")
            voice = payload.get("voice") or None
            if voice in ("default", ""):
                voice = None
            api_id = BRIDGE.create_job(topic, voice=voice, fmt=template,
                                       script=script if isinstance(script, dict) else None,
                                       quality=payload.get("quality"),
                                       style=payload.get("style") or None,
                                       sound=payload.get("sound") or None)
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
