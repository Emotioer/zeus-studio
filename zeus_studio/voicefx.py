# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Horror voice FX for narration (مؤثر صوت الرعب).
ffmpeg filter chains applied to the narration wav. Presets:
- deep: lower pitch, heavier chest (الطبقة التقيلة)
- whisper: breathy, close, unsettling (الهمس)
- demon: very low pitch + room echo (الشيطاني)"""
import subprocess

PRESETS = {
    "deep":    "asetrate=44100*0.85,aresample=44100,atempo=1.176,bass=g=5",
    "whisper": "highpass=f=250,tremolo=f=5.5:d=0.6,aecho=0.8:0.7:30|50:0.3|0.2",
    "demon":   "asetrate=44100*0.72,aresample=44100,atempo=1.39,bass=g=8,aecho=0.8:0.8:60:0.35",
}

def apply_fx(in_wav, out_wav, preset="deep"):
    if preset not in PRESETS:
        raise ValueError("unknown voice fx preset: %s (have: %s)" % (preset, ", ".join(PRESETS)))
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", in_wav,
                        "-af", PRESETS[preset], out_wav], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("voicefx failed: %s" % r.stderr[-500:])
    return out_wav
