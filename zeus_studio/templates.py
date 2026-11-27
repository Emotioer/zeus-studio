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
