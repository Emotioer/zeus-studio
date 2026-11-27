# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Stem separation (فصل الصوت): vocals vs music.

Primary: demucs (htdemucs) when installed - real AI separation.
Fallback: ffmpeg mid/side + bandpass vocal isolation (approximate but fast,
works everywhere): vocals live mid + 300-3400Hz, music = original minus that.
"""
import os
import subprocess

def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])

def separate(src, out_dir, mode="both"):
    """Returns {"vocals": path, "music": path, "engine": str}."""
    os.makedirs(out_dir, exist_ok=True)
    try:
        import demucs  # noqa
        _run(["python3", "-m", "demucs", "--two-stems=vocals", "-o", out_dir, src])
        base = os.path.splitext(os.path.basename(src))[0]
        d = os.path.join(out_dir, "htdemucs", base)
        return {"vocals": os.path.join(d, "vocals.wav"),
                "music": os.path.join(d, "no_vocals.wav"), "engine": "demucs"}
    except ImportError:
        pass
    vocals = os.path.join(out_dir, "vocals_approx.wav")
    music = os.path.join(out_dir, "music_approx.wav")
    # mid channel + vocal band = voice-focused; subtract it from the mix for the bed
    _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af",
          "pan=mono|c0=0.5*FL+0.5*FR,highpass=f=280,lowpass=f=3400", vocals])
    _run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", vocals, "-filter_complex",
          "[0:a][1:a]amerge=inputs=2,pan=stereo|FL=c0-c2|FR=c1-c2", music])
    return {"vocals": vocals, "music": music, "engine": "ffmpeg-midside-approx"}
