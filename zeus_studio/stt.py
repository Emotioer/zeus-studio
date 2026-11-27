# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Speech-to-text: video/audio -> timed words (كتابة الكلام).

Primary: faster-whisper (local, no API key, Arabic + English, word timestamps).
Model downloads once (~75MB for 'tiny', ~460MB for 'small') and is cached.
"""
import os
import subprocess

_MODEL = None

def _extract_wav(src, workdir):
    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, "stt_src.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn",
                    "-ac", "1", "-ar", "16000", wav], check=True)
    return wav

def transcribe(src, workdir, model_size="small", lang=None):
    """Returns {"segments": [{start,end,text}], "words": [{word,start,end}], "engine": str}."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"segments": [], "words": [], "engine": "unavailable",
                "error": "faster-whisper not installed: pip install faster-whisper"}
    global _MODEL
    if _MODEL is None or _MODEL[0] != model_size:
        _MODEL = (model_size, WhisperModel(model_size, device="cpu", compute_type="int8"))
    wav = _extract_wav(src, workdir)
    segments, info = _MODEL[1].transcribe(wav, language=lang, word_timestamps=True)
    segs, words = [], []
    for s in segments:
        segs.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip()})
        for w in (s.words or []):
            words.append({"word": w.word, "start": round(w.start, 3), "end": round(w.end, 3)})
    return {"segments": segs, "words": words, "engine": "faster-whisper-%s" % model_size,
            "language": info.language}
