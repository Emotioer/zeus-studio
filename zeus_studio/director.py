# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""The Director: describe the reel in words (Arabic or English), get a config.

Example:
  "اعملي ريل رعب، كابشن كاريوكي، زووم على الإيقاع، شاكة خفيفة وعلامة أحمد"
becomes a full ReelConfig. Every studio feature is reachable from a sentence.
"""
from . import captions, signature

DEFAULT_CONFIG = dict(
    mood=None,
    grade="cinematic",
    caption_style="karaoke",
    captions_on=True,
    caption_lang="ar",          # ar | en (en uses the yellow aswat_subs preset)
    beat_sync=True,             # punch-in/zoom on audio beats
    punch_in=True,
    transition="fade",
    transition_dur=0.4,
    shake=False,
    grain=7,
    flicker=False,
    music="drone",
    music_volume=0.22,
    sfx=["boom", "riser"],
    keyword_sfx=True,
    kenburns="in",
    watermark=None,            # defaults to brand.WATERMARK when None
    channel_name=None,         # no channel branding unless the user names one
    cliffhanger=True,
    fps=30,
    crf=22,
    max_mb=15.5,
)

_STYLE_WORDS = {}
for _name in captions.CAPTION_STYLES:
    _STYLE_WORDS[_name] = _name
_STYLE_WORDS.update({
    "هورموزي": "hormozi", "مستر بيست": "mrbeast", "كاريوكي": "karaoke",
    "سينمائي": "cinematic", "بودكاست": "podcast", "دهبي": "gold",
    "ذهب": "gold", "بسيط": "minimal", "بوب": "pop", "شبح": "ghost",
    "اشباح": "ghost", "أشباح": "ghost", "قديم": "vhs", "شريط": "vhs",
})

def parse_request(text):
    """Words -> config. Returns (config, applied_notes)."""
    cfg = dict(DEFAULT_CONFIG)
    notes = []
    t = (text or "").lower()

    cfg, mood = signature.apply_mood(cfg, t)
    if mood:
        notes.append("المزاج: %s (جهّز الدرجة والكابشن والمؤثرات كلها)" % mood)

    for word, style in _STYLE_WORDS.items():
        if word in t:
            cfg["caption_style"] = style
            notes.append("ستايل الكابشن: %s" % style)
            break

    if "انجليزي" in t or "english" in t or "إنجليزي" in t:
        cfg["caption_lang"] = "en"
        cfg["caption_style"] = "aswat_subs"
        notes.append("ترجمة إنجليزي صفرا (ستايل القناة)")
    if "بدون كابشن" in t or "no captions" in t:
        cfg["captions_on"] = False
        notes.append("بدون كابشن")
    if "شاكة" in t or "shake" in t or "اهتزاز" in t:
        cfg["shake"] = True
        notes.append("شاكة خفيفة")
    if "على الإيقاع" in t or "beat" in t:
        cfg["beat_sync"] = True; cfg["punch_in"] = True
        notes.append("قصّ وزووم على الإيقاع")
    if "بدون زووم" in t:
        cfg["punch_in"] = False
    if "جرين" in t or "grain" in t:
        cfg["grain"] = 9
        notes.append("فيلم جرين أوضح")
    if "بدون تشويق" in t or "no cliffhanger" in t:
        cfg["cliffhanger"] = False
    if "بدون علامة" in t or "no watermark" in t:
        cfg["watermark"] = None
    if "بدون موسيقى" in t or "no music" in t:
        cfg["music"] = None
    return cfg, notes
