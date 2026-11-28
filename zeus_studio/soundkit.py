# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""طقم الصوت: the sound kit. Not polish - the reel's spine.

Every template owns a kit: which bed runs under it, which hit lands on the
turn, where the silence goes before the sting, and how far the bed ducks under
the voice. The plan is computed from the script's beats and the real narration
durations, so cues land on the story, not on a guess.
"""
import os
import subprocess

import numpy as np

from . import audio, scripting, validator

SR = audio.SR

# Per-template kit. "cue" maps a beat id -> (sfx, gain, lead) where lead is how
# many seconds before the beat the sound should start (risers lead in, hits land on).
SOUND_KITS = {
    "horror-tale": {
        "bed": "drone", "bed_gain": 0.20, "duck": 0.45,
        "cue": {"hook": ("riser", 0.55, 1.6), "escalation": ("creak", 0.5, 0.0),
                "proof": ("heartbeat", 0.45, 0.0), "turn": ("boom", 0.85, 0.0),
                "ending": ("stab", 0.5, 0.0)},
        "silence_before": {"turn": 0.55},
        "tail": 1.2,
    },
    "series-part": {
        "bed": "drone", "bed_gain": 0.18, "duck": 0.45,
        "cue": {"recap": ("whoosh", 0.35, 0.0), "hook": ("riser", 0.5, 1.4),
                "turn": ("boom", 0.8, 0.0), "cliff": ("heartbeat", 0.5, 0.0)},
        "silence_before": {"cliff": 0.6},
        "tail": 1.0,
    },
    "shock-fact": {
        "bed": None, "bed_gain": 0.0, "duck": 0.0,
        "cue": {"claim": ("boom", 0.6, 0.0), "facts": ("tick", 0.35, 0.0),
                "twist": ("stab", 0.7, 0.0), "close": ("whoosh", 0.4, 0.0)},
        "silence_before": {"twist": 0.4},
        "tail": 0.6,
    },
    "before-after": {
        "bed": "drone", "bed_gain": 0.14, "duck": 0.5,
        "cue": {"before": ("drone", 0.25, 0.0), "bridge": ("riser", 0.4, 1.2),
                "after": ("boom", 0.5, 0.0), "lesson": ("stab", 0.35, 0.0)},
        "silence_before": {"bridge": 0.35},
        "tail": 0.8,
    },
    "mini-investigation": {
        "bed": "drone", "bed_gain": 0.16, "duck": 0.45,
        "cue": {"question": ("whoosh", 0.4, 0.0), "clues": ("tick", 0.4, 0.0),
                "reveal": ("boom", 0.85, 0.0), "open": ("heartbeat", 0.4, 0.0)},
        "silence_before": {"reveal": 0.7},
        "tail": 1.0,
    },
    "folklore": {
        "bed": "drone", "bed_gain": 0.18, "duck": 0.45,
        "cue": {"place": ("drone", 0.3, 0.0), "rule": ("creak", 0.45, 0.0),
                "broken": ("heartbeat", 0.5, 0.0), "consequence": ("boom", 0.8, 0.0),
                "warning": ("stab", 0.45, 0.0)},
        "silence_before": {"consequence": 0.6},
        "tail": 1.0,
    },
    "last-message": {
        "bed": "drone", "bed_gain": 0.15, "duck": 0.5,
        "cue": {"address": ("whoosh", 0.3, 0.0), "message": ("creak", 0.45, 0.0),
                "evidence": ("heartbeat", 0.5, 0.0), "warning": ("boom", 0.8, 0.0),
                "open": ("stab", 0.4, 0.0)},
        "silence_before": {"warning": 0.6},
        "tail": 1.0,
    },
}

# Reel formats (the app's template picker) map onto a story template's kit.
FORMAT_TO_TEMPLATE = {
    "horror-karaoke": "horror-tale", "storytime": "series-part",
    "quick-fact": "shock-fact", "news-break": "shock-fact",
    "gaming-hype": "shock-fact", "hormozi-ar": "shock-fact",
    "motivation": "before-after", "podcast-clip": "before-after",
    "doc-cinematic": "mini-investigation", "vaporwave-edit": "last-message",
}

# Extra recipes the kits need, synthesized once with the rest of the library.
EXTRA_RECIPES = ("creak",)


def _synth_creak(path, dur=0.9):
    """A door creak: slow pitch drift plus filtered noise."""
    t = np.linspace(0, dur, int(SR * dur))
    f = 90 + 60 * np.sin(np.pi * t / dur)
    x = 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR)
    n = np.random.randn(len(t))
    k = np.ones(220) / 220
    x += 0.5 * np.convolve(n, k, "same") * np.sin(np.pi * t / dur) ** 2
    audio._w(path, x * 0.8)


def ensure_library(sfx_dir):
    """All kit sounds, including the extras, in one folder."""
    lib = audio.ensure_library(sfx_dir)
    for name in EXTRA_RECIPES:
        p = os.path.join(sfx_dir, name + ".wav")
        if not os.path.exists(p):
            _synth_creak(p)
        lib[name] = p
    return lib


def kit_for(template_id):
    tid = template_id or ""
    if tid not in SOUND_KITS:
        tid = FORMAT_TO_TEMPLATE.get(tid, "horror-tale")
    return dict(SOUND_KITS.get(tid) or SOUND_KITS["horror-tale"])


def build_plan(script, template_id=None, durations=None):
    """Cue sheet: when every sound fires, in seconds from the first frame.

    durations: real narration length per scene (seconds). Without it the plan
    uses the validator's estimate, so the sheet is still usable offline.
    """
    tpl_id = template_id or script.get("template") or "horror-tale"
    tpl = scripting.get(tpl_id) or scripting.get(FORMAT_TO_TEMPLATE.get(tpl_id, ""))
    if tpl:
        tpl_id = tpl["id"]
    kit = kit_for(tpl_id)
    scenes = script.get("scenes") or []
    if not scenes:
        return {"template": tpl_id, "cues": [], "total": 0.0, "bed": kit.get("bed")}

    if durations and len(durations) == len(scenes):
        durs = [float(d) for d in durations]
    else:
        per = scripting.WORDS_PER_SECOND
        durs = [max(1.4, len(validator.words(s.get("text", ""))) / per
                    + scripting.LINE_PAUSE) for s in scenes]

    plan_beats = scripting.beat_plan(tpl, len(scenes)) if tpl else \
        ["scene%d" % i for i in range(len(scenes))]

    cues, t, seen = [], 0.0, set()
    starts = []
    for i, (s, d) in enumerate(zip(scenes, durs)):
        starts.append(t)
        beat = plan_beats[i] if i < len(plan_beats) else None
        spec = kit["cue"].get(beat) if beat else None
        if spec and beat not in seen:
            seen.add(beat)
            sfx, gain, lead = spec
            silence = kit.get("silence_before", {}).get(beat, 0.0)
            at = max(0.0, t - lead)
            cues.append({"at": round(at, 3), "sfx": sfx, "gain": gain,
                         "beat": beat, "scene": i,
                         "silence": round(silence, 3)})
        t += d
    total = round(t + kit.get("tail", 0.8), 3)
    return {"template": tpl_id, "bed": kit.get("bed"),
            "bed_gain": kit.get("bed_gain", 0.0), "duck": kit.get("duck", 0.0),
            "cues": cues, "scene_starts": [round(x, 3) for x in starts],
            "scene_durs": [round(d, 3) for d in durs], "total": total}


def duck_curve(plan, points=120):
    """Music gain over time: low under the voice, back up between lines.

    Returns [(seconds, gain_multiplier)] sampled across the reel.
    """
    total = max(0.1, plan.get("total") or 0.1)
    duck = plan.get("duck") or 0.0
    starts = plan.get("scene_starts") or [0.0]
    durs = plan.get("scene_durs") or [total]
    out = []
    for i in range(points):
        t = total * i / (points - 1)
        gain = 1.0
        for s, d in zip(starts, durs):
            if s <= t <= s + d:
                # ramped in/out so the bed does not pump
                edge = min(t - s, s + d - t)
                ramp = min(1.0, max(0.0, edge / 0.25))
                gain = 1.0 - duck * ramp
                break
        out.append((round(t, 3), round(gain, 3)))
    return out


def render_track(plan, sfx_dir, out_path, music_gain=1.0):
    """Mix the cue sheet (and the ducked bed) into one WAV.

    This is the offline proof path: the pipeline can take the track as its
    sound bed instead of firing sounds one by one.
    """
    total = max(0.5, plan.get("total") or 0.5)
    n = int(SR * (total + 0.2))
    track = np.zeros(n, dtype=np.float32)

    bed = plan.get("bed")
    if bed:
        bed_path = os.path.join(sfx_dir, bed + ".wav")
        if os.path.exists(bed_path):
            sr, x = audio.load_wav(bed_path)
            if sr != SR:
                idx = (np.arange(int(len(x) * SR / sr)) * sr / SR).astype(int)
                x = x[np.clip(idx, 0, len(x) - 1)]
            reps = int(np.ceil(n / max(1, len(x))))
            x = np.tile(x, reps)[:n]
            curve = duck_curve(plan)
            gain = np.interp(np.linspace(0, total, n), [c[0] for c in curve],
                             [c[1] for c in curve]).astype(np.float32)
            track += x * gain * float(plan.get("bed_gain") or 0.2) * music_gain

    for cue in plan.get("cues") or []:
        p = os.path.join(sfx_dir, cue["sfx"] + ".wav")
        if not os.path.exists(p):
            continue
        sr, x = audio.load_wav(p)
        start = int(max(0.0, cue["at"] - cue.get("silence", 0.0)) * SR)
        end = min(n, start + len(x))
        if end <= start:
            continue
        track[start:end] += x[:end - start] * float(cue["gain"])
        if cue.get("silence"):
            # hold the bed down through the gap before the sting
            s0 = int(max(0.0, cue["at"] - cue["silence"]) * SR)
            s1 = int(cue["at"] * SR)
            track[s0:s1] *= 0.15

    peak = float(np.max(np.abs(track))) or 1.0
    if peak > 0.98:
        track *= 0.98 / peak
    audio._w(out_path, track)
    return out_path


def plan_text(plan):
    """Human-readable cue sheet (Arabic) for the app's sound picker."""
    if not plan.get("cues"):
        return "مفيش مؤثرات في الخطة."
    lines = []
    for c in plan["cues"]:
        lines.append("%.1fث: %s (على %s)" % (c["at"], c["sfx"], c["beat"]))
    return " / ".join(lines)


def duration(path):
    return audio.duration(path)
