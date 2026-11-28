# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Config from env vars only - no secrets in code."""
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
RENDER_PRESET = os.environ.get("RENDER_PRESET", "ultrafast")
RENDER_CRF = int(os.environ.get("RENDER_CRF", "26"))
MAX_SCENES = int(os.environ.get("MAX_SCENES", "5"))
# delivered-file cap. 15.5MB forced a full re-encode (and an OOM) on longer
# reels; 40MB still sends fine from Telegram and keeps the re-encode rare.
MAX_MB = float(os.environ.get("ZEUS_MAX_MB", "40"))
WORK_ROOT = os.environ.get("ZEUS_WORK", "/tmp/zeus_bot")
OUT_ROOT = os.environ.get("ZEUS_OUT", "/tmp/zeus_bot_out")

def validate():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN env var is required (export BOT_TOKEN=...)")
