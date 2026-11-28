# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""The blocking render path, isolated so the async layer can run it in an executor.
topic -> generated story -> lightweight reel + metadata."""
import hashlib
import os

from zeus_studio import director, formats, metadata, pipeline, stories

from . import config

TEMPLATE_LABELS = {
    "storytime": "حكاية", "horror-karaoke": "رعب", "motivation": "تحفيز",
    "news-break": "أخبار", "quick-fact": "معلومة سريعة", "gaming-hype": "جيمينج",
    "doc-cinematic": "وثائقي", "podcast-clip": "بودكاست",
    "vaporwave-edit": "فيبورويف", "hormozi-ar": "بيزنس",
}

_TEMPLATE_RULES = [
    (("رعب", "مسكون", "جن", "مقبرة", "مقابر", "ghost", "haunted"), "horror-karaoke"),
    (("تحفيز", "نجاح", "طموح", "motivat",), "motivation"),
    (("خبر", "أخبار", "عاجل", "news"), "news-break"),
    (("معلومة", "حقيقة", "هل تعلم", "fact"), "quick-fact"),
    (("جيم", "لعبة", "قيمنق", "gaming"), "gaming-hype"),
    (("وثائقي", "تاريخ", "حضارة", "document"), "doc-cinematic"),
    (("بودكاست", "مقابلة", "podcast"), "podcast-clip"),
    (("فيبورويف", "aesthetic", "vaporwave"), "vaporwave-edit"),
    (("بيزنس", "فلوس", "ماركتنج", "business"), "hormozi-ar"),
]

def pick_format(topic):
    """The bot picks the best-fitting template from the topic (his ask 23:15).
    Falls back to storytime, the horror-story look the channel shipped with."""
    low = topic.lower()
    for keys, fmt in _TEMPLATE_RULES:
        if any(k in low or k in topic for k in keys):
            return fmt
    return "storytime"

def make_script(topic, max_scenes=5):
    """Deterministic story for a topic (shared by the build and the
    native-voice relay, which needs the lines before rendering starts)."""
    topic = topic.strip()
    seed = int(hashlib.md5(topic.encode()).hexdigest(), 16) % (10 ** 9)
    script = stories.generate(seed=seed)
    # weave the user's topic into the template: it becomes the setting
    script["scenes"][0]["text"] = "\u0641\u064a %s." % topic
    script["title"] = "\u062d\u0643\u0627\u064a\u0629 %s" % topic
    script["scenes"] = script["scenes"][:max_scenes]
    return script


# quality tiers: scene render size. Output is exactly this size, so the
# phone picks speed vs sharpness per render. (c) Ahmed Esmat
QUALITY = {
    "fast": {"width": 480, "height": 854, "label_ar": "سريع", "cap_mb": 14, "crf": 31},
    "standard": {"width": 720, "height": 1280, "label_ar": "عادي", "cap_mb": 24, "crf": 30},
    "high": {"width": 1080, "height": 1920, "label_ar": "عالي", "cap_mb": 40, "crf": 28},
}
DEFAULT_QUALITY = "fast"  # 720p render was killed on the free tier (test 41ced40d); fast until fixed


def norm_quality(q):
    q = (q or "").strip().lower()
    return q if q in QUALITY else DEFAULT_QUALITY


def build_reel_for_topic(topic, workdir, out_path, preset="ultrafast", crf=26,
                         max_scenes=5, tts_voice=None, fmt=None,
                         script=None, narration_override=None, quality=None,
                         style=None, sound=None):
    """Returns dict: out, size_mb, title, hashtags, hook, question."""
    topic = topic.strip()
    script = script or make_script(topic, max_scenes)
    fmt = fmt or pick_format(topic)
    cfg = dict(director.DEFAULT_CONFIG)
    cfg.update(formats.FORMATS[fmt])
    cfg.update({
        "fps": 24, "crf": max(crf, QUALITY[norm_quality(quality)]["crf"]), "preset": preset, "video_bitrate": None,
        "audio_bitrate": "96k", "target_size_mb": 16, "max_mb": min(config.MAX_MB, QUALITY[norm_quality(quality)]["cap_mb"]),
        "max_duration_s": 59, "hook_auto": True,
        # low-memory path for small instances: one encode per scene, hard cuts
        "transition": "cut", "per_scene_render": True,
        # scene size comes from the quality tier (fast/standard/high)
        "width": QUALITY[norm_quality(quality)]["width"],
        "height": QUALITY[norm_quality(quality)]["height"],
        "tts_voice": tts_voice,
        # sound kit: the template's own bed + beat cues + ducking (phase 3)
        "sound_kit": True,
        "template": (script or {}).get("template") or fmt,
        "narration_override": narration_override,
    })
    # studio picks: a locked visual style and/or another template's sound kit
    if style:
        from zeus_studio import world as _world
        if style in _world.STYLE_LOCKS:
            lock = _world.style_lock(style)
            for k in ("grade", "caption_style", "grain", "flicker", "transition"):
                if k in lock and k != "transition":
                    cfg[k] = lock[k]
    if sound:
        from zeus_studio import soundkit as _sk
        if sound in _sk.SOUND_KITS:
            cfg["template"] = sound
    import sys
    print("JOB: render start for topic=%r" % topic, file=sys.stderr, flush=True)
    res = pipeline.build_from_script(script, cfg, workdir, out_path)
    print("JOB: render done -> %s" % res["out"], file=sys.stderr, flush=True)
    meta = metadata.generate(
        " ".join(s["text"] for s in script["scenes"]),
        hook=script.get("hook"), question=script.get("question"))
    return {"out": res["out"], "size_mb": res["size_mb"], "template": TEMPLATE_LABELS.get(fmt, fmt),
            "voice_engine": res.get("voice_engine"),
            "duration": res["duration"], "title": meta["title"],
            "hashtags": meta["hashtags"], "hook": script.get("hook"),
            "question": script.get("question")}
