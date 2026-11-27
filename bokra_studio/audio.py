# Bokra Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Audio engine: synthesized SFX library, music beds, beat/pause analysis.

All SFX are synthesized locally with numpy - no downloads, no licensing issues.
Keyword hooks: map any caption keyword to an SFX name; the pipeline fires it
when the keyword appears on screen.
"""
import os
import subprocess
import numpy as np

SR = 44100

def _w(path, x):
    from scipy.io import wavfile
    x = np.clip(x, -1, 1)
    wavfile.write(path, SR, (x * 32767).astype(np.int16))

def _env(n, attack=0.01, release=0.3):
    e = np.ones(n)
    a = max(1, int(attack * SR)); r = max(1, int(release * SR))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def synth_boom(path, dur=1.4):
    t = np.linspace(0, dur, int(SR * dur))
    f = 120 * np.exp(-t * 3.2) + 28
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.4)
    x += 0.5 * np.random.randn(len(t)) * np.exp(-t * 18)  # impact noise
    _w(path, x * 0.9)

def synth_riser(path, dur=2.0):
    t = np.linspace(0, dur, int(SR * dur))
    f = 180 + 1400 * (t / dur) ** 2
    x = 0.4 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    n = np.random.randn(len(t))
    k = np.ones(40) / 40
    x += 0.25 * np.convolve(n, k, "same") * (t / dur)
    _w(path, x * _env(len(t), 0.4, 0.05) * 0.8)

def synth_whoosh(path, dur=0.7):
    n = int(SR * dur)
    t = np.arange(n) / SR
    # noise resampled slower->faster = pitch sweeps up; bell envelope
    idx = (np.cumsum(0.55 + 1.8 * np.sin(np.pi * t / dur) ** 2)).astype(int)
    idx = np.clip(idx, 0, n - 1)
    src = np.random.randn(n * 3)
    x = src[idx % len(src)]
    k = np.ones(30) / 30
    x = np.convolve(x, k, "same")
    _w(path, x * np.sin(np.pi * t / dur) ** 1.5 * 0.8)

def synth_glitch(path, dur=0.5):
    n = int(SR * dur)
    x = np.zeros(n)
    for _ in range(14):
        s = np.random.randint(0, n - 800)
        f = np.random.choice([220, 440, 880, 1760])
        ln = np.random.randint(120, 800)
        x[s:s+ln] = 0.5 * np.sign(np.sin(2 * np.pi * f * np.arange(ln) / SR))
    _w(path, x * 0.5)

def synth_heartbeat(path, dur=1.6):
    t = np.linspace(0, dur, int(SR * dur))
    x = np.zeros(len(t))
    for beat_t in (0.0, 0.28, 0.85, 1.13):
        i = t - beat_t
        m = (i > 0) & (i < 0.22)
        x[m] += np.sin(2 * np.pi * 55 * i[m]) * np.exp(-i[m] * 22)
    _w(path, x * 1.2)

def synth_stab(path, dur=0.9):
    t = np.linspace(0, dur, int(SR * dur))
    x = sum(np.sin(2 * np.pi * f * t) for f in (466, 493, 622)) / 3
    _w(path, x * _env(len(t), 0.005, 0.7) * 0.7)

def synth_drone(path, dur=30.0, dark=True):
    t = np.linspace(0, dur, int(SR * dur))
    base = 55 if dark else 110
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * t)
    x = (np.sin(2 * np.pi * base * t) * 0.5
         + np.sin(2 * np.pi * base * 1.5 * t) * 0.25
         + np.sin(2 * np.pi * base * 2.02 * t) * 0.12)
    n = np.random.randn(len(t))
    k = np.ones(900) / 900
    x += 0.12 * np.convolve(n, k, "same")
    _w(path, x * (0.35 + 0.65 * lfo) * _env(len(t), 2.0, 3.0) * 0.5)

def synth_tick(path, dur=0.12):
    t = np.linspace(0, dur, int(SR * dur))
    x = np.sin(2 * np.pi * 2000 * t) * np.exp(-t * 60)
    _w(path, x * 0.6)

SFX_RECIPES = {
    "boom": synth_boom, "riser": synth_riser, "whoosh": synth_whoosh,
    "glitch": synth_glitch, "heartbeat": synth_heartbeat, "stab": synth_stab,
    "drone": synth_drone, "tick": synth_tick,
}

# Keyword -> SFX. Fires when the keyword shows in a caption or scene beat.
KEYWORD_SFX = {
    "باب": "whoosh", "door": "whoosh",
    "قلب": "heartbeat", "heart": "heartbeat",
    "نص الليل": "heartbeat", "midnight": "heartbeat",
    "أصوات من بكرة": "boom", "bokra": "boom",
    "اسمع": "riser", "listen": "riser",
    "موت": "stab", "death": "stab", "بيموت": "stab",
    "بووم": "boom", "boom": "boom",
}

def ensure_library(sfx_dir):
    os.makedirs(sfx_dir, exist_ok=True)
    made = {}
    for name, fn in SFX_RECIPES.items():
        p = os.path.join(sfx_dir, name + ".wav")
        if not os.path.exists(p):
            fn(p)
        made[name] = p
    return made

def load_wav(path):
    from scipy.io import wavfile
    sr, x = wavfile.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return sr, x.astype(np.float32) / (32767 if x.dtype == np.int16 else 1.0)

def energy_envelope(path, win_ms=25):
    sr, x = load_wav(path)
    w = max(1, int(sr * win_ms / 1000))
    n = len(x) // w
    env = np.sqrt((x[:n * w].reshape(n, w) ** 2).mean(axis=1))
    t = (np.arange(n) * w) / sr
    return t, env

def detect_beats(path, min_gap=0.28, sensitivity=1.35):
    """Onset-ish beats from energy peaks. Returns list of times (seconds)."""
    from scipy.signal import find_peaks
    t, env = energy_envelope(path)
    if len(env) < 4:
        return []
    thr = env.mean() * sensitivity
    peaks, _ = find_peaks(env, height=thr, distance=int(min_gap / 0.025))
    return [round(float(t[p]), 3) for p in peaks]

def detect_pauses(path, floor_ratio=0.25, min_len=0.35):
    """Silent/low spans: list of (start, end)."""
    t, env = energy_envelope(path)
    if len(env) == 0:
        return []
    floor = env.mean() * floor_ratio
    out, start = [], None
    for i, v in enumerate(env):
        if v < floor and start is None:
            start = t[i]
        elif v >= floor and start is not None:
            if t[i] - start >= min_len:
                out.append((round(float(start), 3), round(float(t[i]), 3)))
            start = None
    return out

def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())
