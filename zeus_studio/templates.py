# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Card templates: intros, outros, title cards, quote cards, lower thirds.
Each renders a 1080x1920 still the pipeline can prepend/append as a clip,
or a transparent overlay (lower third)."""
from PIL import Image
from . import brand, captions, visuals

def _base(path, mood, motif, seed=5, glow=None):
    visuals.make_scene_image(path, mood=mood, motif=motif, seed=seed, glow_color=glow)
    return Image.open(path).convert("RGBA")

def _stamp(img):
    wm = dict(captions.CAPTION_STYLES["minimal"]); wm.update(y=0.945, size=34)
    return captions.draw_caption(img, brand.WATERMARK, wm)

def make_title_card(path, title, subtitle=None, mood="horror", motif="signal"):
    """Big show/episode title in the middle, optional subtitle."""
    img = _base(path, mood, motif)
    img = captions.draw_caption(img, title, dict(captions.CAPTION_STYLES["hormozi"],
                                                 y=0.42, size=96))
    if subtitle:
        img = captions.draw_caption(img, subtitle, dict(captions.CAPTION_STYLES["gold"],
                                                        y=0.56, size=56))
    img = captions.draw_caption(img, brand.STUDIO_NAME_AR,
                                dict(captions.CAPTION_STYLES["minimal"], y=0.08, size=44))
    _stamp(img).convert("RGB").save(path, quality=92)
    return path

def make_intro_card(path, name=None, tagline=None):
    """1.5-2s channel/show intro: signal motif + name + tagline."""
    img = _base(path, "cinematic", "signal", seed=11, glow=(255, 220, 80, 60))
    img = captions.draw_caption(img, name or brand.STUDIO_NAME_AR,
                                dict(captions.CAPTION_STYLES["gold"], y=0.55, size=88))
    img = captions.draw_caption(img, tagline or brand.TAGLINE,
                                dict(captions.CAPTION_STYLES["minimal"], y=0.66, size=42))
    _stamp(img).convert("RGB").save(path, quality=92)
    return path

def make_cta_card(path, line="تابعنا عشان تكمل", sub="الحلقة الجاية أصعب"):
    """Outro call-to-action card (distinct from the cliffhanger question card)."""
    img = _base(path, "hype", "signal", seed=21, glow=(255, 60, 120, 50))
    img = captions.draw_caption(img, line, dict(captions.CAPTION_STYLES["neon"],
                                                y=0.46, size=84))
    img = captions.draw_caption(img, sub, dict(captions.CAPTION_STYLES["minimal"],
                                               y=0.60, size=46))
    _stamp(img).convert("RGB").save(path, quality=92)
    return path

def make_quote_card(path, quote, author=None, mood="luxury"):
    img = _base(path, mood, "moon", seed=31)
    img = captions.draw_caption(img, '"', dict(captions.CAPTION_STYLES["royal"],
                                               y=0.22, size=160))
    img = captions.draw_caption(img, quote, dict(captions.CAPTION_STYLES["quote"],
                                                 y=0.44, size=60))
    if author:
        img = captions.draw_caption(img, "— " + author,
                                    dict(captions.CAPTION_STYLES["minimal"], y=0.68, size=40))
    _stamp(img).convert("RGB").save(path, quality=92)
    return path

def make_lower_third(path, name, role=None):
    """Transparent PNG overlay (1080x1920) for guest/speaker tagging."""
    img = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    img = captions.draw_caption(img, name, dict(captions.CAPTION_STYLES["podcast"],
                                                y=0.78, size=60))
    if role:
        img = captions.draw_caption(img, role, dict(captions.CAPTION_STYLES["minimal"],
                                                    y=0.85, size=40))
    img.save(path)
    return path

CARD_KINDS = {"title": make_title_card, "intro": make_intro_card,
              "cta": make_cta_card, "quote": make_quote_card,
              "lower_third": make_lower_third}

# ----------------------------------------------------------- trending batch (v0.4)
def make_coming_soon(path, text="قريبًا", sub="استنّونا"):
    img = _base(path, "cinematic", "signal", seed=41, glow=(255, 215, 0, 55))
    img = captions.draw_caption(img, text, dict(captions.CAPTION_STYLES["gold"], y=0.46, size=110))
    img = captions.draw_caption(img, sub, dict(captions.CAPTION_STYLES["minimal"], y=0.60, size=48))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_question_card(path, question, sub="جاوب في كومنت 👇"):
    img = _base(path, "mystery", "moon", seed=43)
    img = captions.draw_caption(img, question, dict(captions.CAPTION_STYLES["hormozi"], y=0.42, size=76))
    img = captions.draw_caption(img, sub, dict(captions.CAPTION_STYLES["pop"], y=0.62, size=50))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_countdown(path, number="3", sub="أيام على الحلقة الجديدة"):
    img = _base(path, "hype", "signal", seed=47, glow=(255, 60, 120, 50))
    img = captions.draw_caption(img, str(number), dict(captions.CAPTION_STYLES["fire"], y=0.42, size=300))
    img = captions.draw_caption(img, sub, dict(captions.CAPTION_STYLES["minimal"], y=0.64, size=46))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_top_card(path, title="أقوى 3 حاجات", items=None):
    img = _base(path, "cinematic", "pyramids", seed=53)
    img = captions.draw_caption(img, title, dict(captions.CAPTION_STYLES["hormozi"], y=0.22, size=72))
    for i, it in enumerate((items or ["الأولى", "التانية", "التالتة"])[:3]):
        img = captions.draw_caption(img, "%d. %s" % (i + 1, it),
                                    dict(captions.CAPTION_STYLES["facts"], y=0.38 + i * 0.11, size=52))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_vs_card(path, left, right):
    img = _base(path, "hype", "signal", seed=59, glow=(124, 77, 255, 50))
    img = captions.draw_caption(img, left, dict(captions.CAPTION_STYLES["neon"], y=0.38, size=72))
    img = captions.draw_caption(img, "ضد", dict(captions.CAPTION_STYLES["mrbeast"], y=0.50, size=64))
    img = captions.draw_caption(img, right, dict(captions.CAPTION_STYLES["fire"], y=0.62, size=72))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_announcement(path, text, sub=None):
    img = _base(path, "cinematic", "signal", seed=61)
    img = captions.draw_caption(img, "إعلان", dict(captions.CAPTION_STYLES["breaking"], y=0.20, size=60))
    img = captions.draw_caption(img, text, dict(captions.CAPTION_STYLES["hormozi"], y=0.44, size=72))
    if sub:
        img = captions.draw_caption(img, sub, dict(captions.CAPTION_STYLES["minimal"], y=0.62, size=44))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_episode_card(path, episode="1", title="العنوان"):
    img = _base(path, "horror", "moon", seed=67)
    img = captions.draw_caption(img, "الحلقة %s" % episode,
                                dict(captions.CAPTION_STYLES["news"], y=0.26, size=56))
    img = captions.draw_caption(img, title, dict(captions.CAPTION_STYLES["hormozi"], y=0.44, size=80))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_spoiler_card(path, text="تحذير: حرق للقصة"):
    img = _base(path, "horror", "eyes", seed=71, glow=(255, 0, 0, 45))
    img = captions.draw_caption(img, "⚠", dict(captions.CAPTION_STYLES["fire"], y=0.30, size=140))
    img = captions.draw_caption(img, text, dict(captions.CAPTION_STYLES["breaking"], y=0.52, size=60))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_poll_card(path, option_a, option_b):
    img = _base(path, "hype", "signal", seed=73)
    img = captions.draw_caption(img, "اختار:", dict(captions.CAPTION_STYLES["minimal"], y=0.24, size=50))
    img = captions.draw_caption(img, option_a, dict(captions.CAPTION_STYLES["facts"], y=0.42, size=62))
    img = captions.draw_caption(img, "ولا", dict(captions.CAPTION_STYLES["minimal"], y=0.53, size=44))
    img = captions.draw_caption(img, option_b, dict(captions.CAPTION_STYLES["pop"], y=0.64, size=62))
    _stamp(img).convert("RGB").save(path, quality=92); return path

def make_review_card(path, text, stars=5):
    img = _base(path, "luxury", "moon", seed=79)
    img = captions.draw_caption(img, "★" * int(stars), dict(captions.CAPTION_STYLES["gold"], y=0.28, size=90))
    img = captions.draw_caption(img, text, dict(captions.CAPTION_STYLES["quote"], y=0.50, size=56))
    _stamp(img).convert("RGB").save(path, quality=92); return path

CARD_KINDS.update({
    "coming_soon": make_coming_soon, "question": make_question_card,
    "countdown": make_countdown, "top3": make_top_card, "vs": make_vs_card,
    "announcement": make_announcement, "episode": make_episode_card,
    "spoiler": make_spoiler_card, "poll": make_poll_card, "review": make_review_card,
})
