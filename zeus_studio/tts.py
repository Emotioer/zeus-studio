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

def speak(text, out_path, lang="ar", voice=None, style=None):
    """Returns (audio_path, engine_used).

    DEFAULT narration path is Instinct's native `tools speak` with the
    Algenib voice. gTTS is the offline fallback only (sounds robotic).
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
