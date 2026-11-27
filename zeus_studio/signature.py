# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Signature features - invented for Zeus Studio.

1. HookMeter (مقياس الخطّاف): scores the first 3 seconds of a reel 0-100 and
   tells you, in plain Arabic, why a viewer would stay or swipe away.
2. MoodPalette (باليتة المزاج): ONE word (رعب / حماس / فخم / سينمائي) sets the
   whole reel: color grade, caption style, SFX set, transitions, music bed.
3. Cliffhanger Engine (محرك التشويق): auto end-card with a hook question,
   heartbeat SFX, and a cut-to-black timed for retention.
"""
import os
import numpy as np
from PIL import Image
from . import audio, captions, visuals

# ---------------------------------------------------------------- 1. HookMeter
def hook_meter(video_or_audio_path, cuts_per_10s=None, caption_in_first3=True,
               sfx_in_first3=True):
    """Analyze the first 3 seconds. Returns (score 0-100, [notes in Arabic])."""
    t, env = audio.energy_envelope(video_or_audio_path)
    first = env[t <= 3.0]
    score, notes = 50, []
    if len(first) == 0:
        return 0, ["مفيش صوت أصلًا في أول ٣ ثواني - المشاهد هيعدّي على طول"]
    peak = float(first.max())
    if peak > 0.25:
        score += 20; notes.append("افتتاحية صوتها عالي - بتمسك الودن ✓")
    elif peak > 0.12:
        score += 8; notes.append("الصوت كويس بس ممكن أعلى في أول ثانية")
    else:
        score -= 15; notes.append("الافتتاحية هادية أوي - ابدأ بضربة صوت أو جملة صادمة")
    if first[:20].mean() > 0.5 * peak:
        score += 10; notes.append("مفيش مقدمة فاضية - الصوت بيبدأ على طول ✓")
    else:
        notes.append("في سكوت في البداية - قصّه، أول ٣٠٠ ميلي ثانية أهم حاجة")
    if caption_in_first3:
        score += 8; notes.append("في كابشن في أول ٣ ثواني ✓")
    else:
        score -= 8; notes.append("حط كابشن/خطاف مكتوب من أول فريم")
    if sfx_in_first3:
        score += 7; notes.append("في مؤثر صوتي في الافتتاحية ✓")
    if cuts_per_10s is not None:
        if cuts_per_10s >= 3:
            score += 5; notes.append("إيقاع القص سريع كفاية ✓")
        else:
            notes.append("زوّد قصّة أو زووم كل ٢-٣ ثواني")
    return max(0, min(100, score)), notes

# --------------------------------------------------------------- 2. MoodPalette
MOOD_PALETTES = {
    "horror": dict(  # رعب
        grade="horror", caption_style="ghost", sfx=["drone", "heartbeat", "stab", "boom"],
        transition="fade", transition_dur=0.5, shake=True, grain=9, flicker=True,
        music="drone", kenburns="in", ar_words=["رعب", "خوف", "مظلم", " horror"],
    ),
    "hype": dict(  # حماس
        grade="hype", caption_style="pop", sfx=["riser", "boom", "whoosh"],
        transition="fade", transition_dur=0.25, shake=False, grain=5, flicker=False,
        music="drone", kenburns="in", ar_words=["حماس", "سريع", "ترند"],
    ),
    "cinematic": dict(  # سينمائي
        grade="cinematic", caption_style="cinematic", sfx=["riser", "boom"],
        transition="fade", transition_dur=0.6, shake=False, grain=6, flicker=False,
        music="drone", kenburns="in", ar_words=["سينما", "سينمائي", "هادي"],
    ),
    "luxury": dict(  # فخم
        grade="luxury", caption_style="gold", sfx=["boom", "tick"],
        transition="fade", transition_dur=0.5, shake=False, grain=4, flicker=False,
        music="drone", kenburns="out", ar_words=["فخم", "ذهب", "راقي"],
    ),
}

def apply_mood(config, mood_word):
    """One word sets everything. Returns updated config + palette used."""
    mw = (mood_word or "").strip().lower()
    for name, pal in MOOD_PALETTES.items():
        if name in mw or any(w.strip() and w.strip() in mw for w in pal["ar_words"]):
            for k, v in pal.items():
                if k != "ar_words":
                    config[k] = v
            return config, name
    return config, None

# ---------------------------------------------------------- 3. Cliffhanger Engine
def make_end_card(path, question, channel=None,
                  watermark=None, size=(1080, 1920)):
    """Dark end card: hook question big, channel name, follow line, © line."""
    visuals.make_scene_image(path + ".bg.png", W=size[0], H=size[1],
                             mood="horror", motif="signal", seed=99,
                             glow_color=(120, 20, 20, 50))
    from . import brand as _brand
    watermark = watermark or _brand.WATERMARK
    k = size[0] / 1080.0  # font sizes below were tuned for 1080-wide cards
    img = Image.open(path + ".bg.png").convert("RGBA")
    img = captions.draw_caption(img, question,
                                dict(captions.CAPTION_STYLES["ghost"], y=0.52, size=round(78 * k)))
    if channel:
        img = captions.draw_caption(img, channel, {
            **captions.CAPTION_STYLES["hormozi"], "size": round(74 * k), "y": 0.20,
            "color": "#FFE600", "accent": "#FFE600"})
    else:
        img = captions.draw_caption(img, _brand.STUDIO_NAME_AR, {
            **captions.CAPTION_STYLES["hormozi"], "size": round(64 * k), "y": 0.20,
            "color": "#FFE600", "accent": "#FFE600"})
    follow = dict(captions.CAPTION_STYLES["minimal"])
    follow["y"] = 0.70; follow["size"] = round(46 * k)
    img = captions.draw_caption(img, "تابعنا… الحلقة الجاية أصعب", follow)
    img = captions.draw_caption(img, watermark, {
        **captions.CAPTION_STYLES["minimal"], "size": round(34 * k), "y": 0.94})
    img.convert("RGB").save(path, quality=92)
    os.remove(path + ".bg.png")
    return path

def cliffhanger_audio(workdir):
    """Heartbeat then sudden silence - the retention cut."""
    lib = audio.ensure_library(os.path.join(workdir, "sfx"))
    return lib["heartbeat"]
