# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Bridge between the bot's asyncio loop and the small HTTP API server
(run_bot.py) so phone apps can submit renders and fetch videos.

Threading: the API server runs in daemon threads; everything that touches
asyncio goes through loop.call_soon_threadsafe."""
import asyncio
import os
import threading
import time
import uuid

JOB_TTL_SECONDS = 2 * 60 * 60  # results stay downloadable for 2h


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

    # -- called from HTTP threads -------------------------------------------
    def create_job(self, topic, voice=None, fmt=None):
        self.cleanup()
        api_id = uuid.uuid4().hex[:8]
        with self.lock:
            self.jobs[api_id] = {
                "topic": topic, "voice": voice, "fmt": fmt,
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
        with self.lock:
            stale = [k for k, v in self.jobs.items() if v["ts"] < cutoff]
            for k in stale:
                out = self.jobs[k].get("out")
                if out and os.path.exists(out):
                    try:
                        os.remove(out)
                    except OSError:
                        pass
                del self.jobs[k]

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
            script, override, note = None, None, None
            if want_native:
                # register the narration lines, then wait for the agent to
                # synthesize them (it polls /api/narration/pending).
                script = make_script(topic, config.MAX_SCENES)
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
                    tts_voice, fmt, script, override)
            except Exception as exc:
                self.set_status(api_id, "failed", error=str(exc)[:300])
                return
            self.set_status(api_id, "done", out=res["out"], note=note)

        # one render at a time globally, same as the Telegram path
        asyncio.ensure_future(self.queue.submit("api_%s" % api_id, render_task))


BRIDGE = ApiBridge()
