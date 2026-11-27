# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Native-voice relay: the bot hands narration lines to Instinct's agent,
which synthesizes them with its natural voice and POSTs the audio back.

Flow: render task registers a batch (one entry per scene) -> the agent polls
/api/narration/pending, synthesizes each line, POSTs /api/narration/result
per line -> the bot waits until the batch is complete (or times out and
falls back to the free edge-tts voice)."""
import os
import threading
import time
import uuid

NATIVE_VOICE_ID = "native"          # the voice id the app/bot API accepts
DEFAULT_TIMEOUT_S = int(os.environ.get("ZEUS_NATIVE_TIMEOUT_S", "480"))
_AUDIO_DIR = None                    # set on first use (config.OUT_ROOT)


class NativeRelay:
    def __init__(self):
        self.lock = threading.Lock()
        self.batches = {}   # req_id -> {"texts": [...], "audio": {idx: path}, "ts": float}

    def request_batch(self, texts, out_dir):
        req_id = uuid.uuid4().hex[:10]
        with self.lock:
            self.batches[req_id] = {"texts": list(texts), "audio": {},
                                    "ts": time.time(), "dir": out_dir}
        return req_id

    def pending(self):
        """What the agent polls: incomplete batches with their missing lines."""
        out = []
        with self.lock:
            for req_id, b in self.batches.items():
                missing = [i for i in range(len(b["texts"])) if i not in b["audio"]]
                if missing:
                    out.append({"id": req_id,
                                "lines": [{"i": i, "text": b["texts"][i]}
                                          for i in missing]})
        return out

    def save_result(self, req_id, idx, data):
        with self.lock:
            b = self.batches.get(req_id)
            if b is None or not (0 <= idx < len(b["texts"])):
                return False
            path = os.path.join(b["dir"], "native_%s_%02d.mp3" % (req_id, idx))
            with open(path, "wb") as f:
                f.write(data)
            b["audio"][idx] = path
            return True

    def batch_done(self, req_id):
        with self.lock:
            b = self.batches.get(req_id)
            if b is None:
                return None
            if len(b["audio"]) < len(b["texts"]):
                return None
            return {i: b["audio"][i] for i in range(len(b["texts"]))}

    def drop(self, req_id):
        with self.lock:
            self.batches.pop(req_id, None)

    def cleanup(self):
        cutoff = time.time() - 2 * 3600
        with self.lock:
            stale = [k for k, v in self.batches.items() if v["ts"] < cutoff]
            for k in stale:
                del self.batches[k]


RELAY = NativeRelay()
