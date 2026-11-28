# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Bridge between the bot's asyncio loop and the small HTTP API server
(run_bot.py) so phone apps can submit renders and fetch videos.

Threading: the API server runs in daemon threads; everything that touches
asyncio goes through loop.call_soon_threadsafe."""
import asyncio
import json
import os
import threading
import time
import uuid

JOB_TTL_SECONDS = 2 * 60 * 60       # status polling window for one render
HISTORY_TTL_SECONDS = 7 * 24 * 3600  # videos stay browsable for a week
HISTORY_MAX = 50                     # ~2.4MB each, ~120MB worst case


class ApiBridge:
    def __init__(self):
        self.loop = None    # bot's asyncio loop, set in post_init
        self.queue = None   # RenderQueue, set in post_init
        self.lock = threading.Lock()
        self.jobs = {}      # api_id -> dict(topic, voice, fmt, status, out, error, ts)

    def ready(self):
        return self.loop is not None and self.queue is not None

    def attach(self, loop, queue):
        self.loop = loop
        self.queue = queue
        from . import config
        os.makedirs(config.OUT_ROOT, exist_ok=True)
        self.registry_path = os.path.join(config.OUT_ROOT, "api_registry.json")
        try:
            with open(self.registry_path) as f:
                self.history = [h for h in json.load(f)
                                if h.get("out") and os.path.exists(h["out"])]
        except (OSError, ValueError):
            self.history = []

    def _save_history(self):
        if not self.registry_path:
            return
        try:
            with open(self.registry_path, "w") as f:
                json.dump(self.history, f, ensure_ascii=False)
        except OSError:
            pass

    def add_history(self, entry):
        with self.lock:
            self.history.insert(0, entry)
        self._save_history()

    def videos(self):
        """Browsable completed renders (newest first)."""
        self.cleanup()
        with self.lock:
            return [dict(h) for h in self.history]

    def history_entry(self, api_id):
        with self.lock:
            for h in self.history:
                if h["id"] == api_id:
                    return dict(h)
        return None

    # -- called from HTTP threads -------------------------------------------
    def create_job(self, topic, voice=None, fmt=None, script=None, quality=None,
                   style=None, sound=None):
        self.cleanup()
        api_id = uuid.uuid4().hex[:8]
        with self.lock:
            self.jobs[api_id] = {
                "topic": topic, "voice": voice, "fmt": fmt, "script": script,
                "quality": quality, "style": style, "sound": sound,
                "status": "queued", "out": None, "error": None,
                "note": None, "ts": time.time(),
            }
        return api_id

    def get_job(self, api_id):
        self.cleanup()
        with self.lock:
            return dict(self.jobs[api_id]) if api_id in self.jobs else None

    def set_status(self, api_id, status, out=None, error=None, note=None):
        with self.lock:
            job = self.jobs.get(api_id)
            if job is None:
                return
            job["status"] = status
            if out is not None:
                job["out"] = out
            if error is not None:
                job["error"] = error
            if note is not None:
                job["note"] = note

    def submit(self, api_id):
        """Thread-safe handoff into the bot loop."""
        self.loop.call_soon_threadsafe(self._submit_in_loop, api_id)

    def cleanup(self):
        cutoff = time.time() - JOB_TTL_SECONDS
        hist_cutoff = time.time() - HISTORY_TTL_SECONDS
        with self.lock:
            owned = {h["out"] for h in self.history}
            stale = [k for k, v in self.jobs.items() if v["ts"] < cutoff]
            for k in stale:
                out = self.jobs[k].get("out")
                if out and out not in owned and os.path.exists(out):
                    try:
                        os.remove(out)
                    except OSError:
                        pass
                del self.jobs[k]
            keep, drop = [], []
            for h in self.history:
                (keep if h["ts"] >= hist_cutoff else drop).append(h)
            keep, extra = keep[:HISTORY_MAX], keep[HISTORY_MAX:]
            drop += extra
            self.history = keep
            for h in drop:
                for p in (h.get("out"), h.get("thumb")):
                    if p and os.path.exists(p):
                        try:
                            os.remove(p)
                        except OSError:
                            pass
            if drop:
                self._save_history()

    # -- inside the bot loop -------------------------------------------------
    def _submit_in_loop(self, api_id):
        from . import config
        from .native_relay import RELAY, NATIVE_VOICE_ID, DEFAULT_TIMEOUT_S
        from .render_job import build_reel_for_topic, make_script, pick_format

        with self.lock:
            job = self.jobs.get(api_id)
            if job is None:
                return
            topic, voice, fmt = job["topic"], job["voice"], job["fmt"]
            given_script = job.get("script")
            quality = job.get("quality")
            style, sound = job.get("style"), job.get("sound")
        fmt = fmt or pick_format(topic)
        want_native = voice == NATIVE_VOICE_ID
        tts_voice = None if want_native else voice

        async def render_task(_cid):
            workdir = os.path.join(config.WORK_ROOT, "api_%s" % api_id)
            out_path = os.path.join(config.OUT_ROOT, "api_%s.mp4" % api_id)
            os.makedirs(workdir, exist_ok=True)
            os.makedirs(config.OUT_ROOT, exist_ok=True)
            self.set_status(api_id, "rendering")
            loop = asyncio.get_running_loop()
            script, override, note = given_script, None, None
            if want_native:
                # register the narration lines, then wait for the agent to
                # synthesize them (it polls /api/narration/pending).
                script = given_script or make_script(topic, config.MAX_SCENES)
                texts = [s["text"] for s in script["scenes"]]
                req_id = RELAY.request_batch(texts, config.OUT_ROOT)
                self.set_status(api_id, "narrating")
                deadline = asyncio.get_running_loop().time() + DEFAULT_TIMEOUT_S
                while asyncio.get_running_loop().time() < deadline:
                    override = RELAY.batch_done(req_id)
                    if override is not None:
                        break
                    await asyncio.sleep(5)
                if override is None:
                    note = "native voice timed out; fell back to the free voice"
                RELAY.drop(req_id)
            self.set_status(api_id, "rendering")
            try:
                res = await loop.run_in_executor(
                    None, build_reel_for_topic, topic, workdir, out_path,
                    config.RENDER_PRESET, config.RENDER_CRF, config.MAX_SCENES,
                    tts_voice, fmt, script, override, quality,
                    style, sound)
            except Exception as exc:
                self.set_status(api_id, "failed", error=str(exc)[:300])
                return
            self.set_status(api_id, "done", out=res["out"], note=note)
            try:
                thumb = await loop.run_in_executor(None, _make_thumb,
                                                   res["out"], api_id)
            except Exception:
                thumb = None
            from .voices import MENU as _MENU
            from .voices import DEFAULT_VOICE as _DV
            from .render_job import TEMPLATE_LABELS as _TL
            _labels = dict(_MENU)
            _vid = voice or _DV
            self.add_history({
                "id": api_id, "topic": topic,
                "template": fmt, "template_label": _TL.get(fmt, fmt),
                "voice": _vid,
                "voice_label": "فارا 🎙" if want_native
                               else _labels.get(_vid, _vid),
                "ts": time.time(), "out": res["out"], "thumb": thumb,
            })

        # one render at a time globally, same as the Telegram path
        asyncio.ensure_future(self.queue.submit("api_%s" % api_id, render_task))


def _make_thumb(video_path, api_id):
    """Small JPEG of the first half-second; the app shows it in the list."""
    import subprocess
    thumb = os.path.join(os.path.dirname(video_path),
                         "thumb_%s.jpg" % api_id)
    subprocess.run(
        ["ffmpeg", "-y", "-ss", "0.5", "-i", video_path,
         "-frames:v", "1", "-vf", "scale=240:428", thumb],
        capture_output=True, timeout=60)
    return thumb if os.path.exists(thumb) and os.path.getsize(thumb) else None


BRIDGE = ApiBridge()
