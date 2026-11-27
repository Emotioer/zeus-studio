# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Voiceover adapters. Egyptian Arabic first.

Adapter order:
1. `tools speak` - when running inside Instinct's main-agent environment
   (native voices, best Egyptian Arabic delivery).
2. gTTS - cloud fallback, Arabic voice (works anywhere with internet).
3. `silent` - writes a tone-less placeholder and flags it, so the pipeline
   never crashes; the reel still builds with captions + music.
"""
import os
import subprocess

DEFAULT_VOICE = "Algenib"   # the natural Egyptian voice used for the channel

EDGE_DEFAULT = "ar-EG-ShakirNeural"   # his pick (23:19): free Microsoft neural Egyptian male
EDGE_RATE = "-4%"   # tuned for natural storytelling delivery
EDGE_PITCH = "+0Hz"

def _edge_speak(text, out_path, voice):
    """Free neural Arabic voices (edge-tts). Returns the saved mp3 path."""
    import asyncio
    from edge_tts import Communicate
    # the service returns NoAudioReceived on runs of dots; collapse them
    clean = text.replace("...", ".").replace("..", ".").replace("…", ".")
    mp3 = out_path if out_path.endswith(".mp3") else out_path + ".mp3"
    async def _go():
        await Communicate(clean, voice, rate=EDGE_RATE, pitch=EDGE_PITCH).save(mp3)
    asyncio.run(_go())
    if not os.path.exists(mp3) or os.path.getsize(mp3) == 0:
        raise RuntimeError("edge-tts produced no audio")
    return mp3

def speak(text, out_path, lang="ar", voice=None, style=None, edge_voice=None):
    """Returns (audio_path, engine_used).

    Order: Instinct `tools speak` (sandbox), edge-tts free neural voices
    (production on the bot host), gTTS fallback, silence placeholder.
    """
    voice = voice or DEFAULT_VOICE
    tools_cli = _which("tools")
    if tools_cli:
        try:
            cmd = [tools_cli, "speak", "--text", text, "--output", out_path]
            if voice:
                cmd += ["--voice", voice]
            if style:
                cmd += ["--style", style]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and os.path.exists(out_path):
                return out_path, "tools-speak"
        except Exception:
            pass
    edge = edge_voice or EDGE_DEFAULT
    try:
        return _edge_speak(text, out_path, edge), "edge-tts"
    except Exception:
        pass
    try:
        from gtts import gTTS
        mp3 = out_path if out_path.endswith(".mp3") else out_path + ".mp3"
        gTTS(text, lang=lang).save(mp3)
        return mp3, "gtts"
    except Exception:
        pass
    # last resort: 1s per 10 chars of soft noise so timing still works
    import numpy as np
    from scipy.io import wavfile
    dur = max(1.2, len(text) / 12.0)
    x = np.random.randn(int(44100 * dur)) * 0.001
    wavfile.write(out_path if out_path.endswith(".wav") else out_path + ".wav",
                  44100, x.astype(np.float32))
    return out_path, "placeholder-silence"

def _which(name):
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(d, name)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None
