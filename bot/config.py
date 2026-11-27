# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Config from env vars only - no secrets in code."""
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
RENDER_PRESET = os.environ.get("RENDER_PRESET", "ultrafast")
RENDER_CRF = int(os.environ.get("RENDER_CRF", "26"))
MAX_SCENES = int(os.environ.get("MAX_SCENES", "5"))
WORK_ROOT = os.environ.get("ZEUS_WORK", "/tmp/zeus_bot")
OUT_ROOT = os.environ.get("ZEUS_OUT", "/tmp/zeus_bot_out")

def validate():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN env var is required (export BOT_TOKEN=...)")
