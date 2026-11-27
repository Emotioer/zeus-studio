# Bokra Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Caption style gallery + renderer.

Every style is a reusable preset (dict). Rendering is done with PIL onto
transparent PNG overlays (full frame size) so Arabic shaping/RTL is exact and
ffmpeg only needs a simple timed overlay, never drawtext escaping.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _AR_OK = True
except Exception:
    _AR_OK = False

FONTS = {
    "ar_black": "/usr/share/fonts/truetype/noto/NotoSansArabic-Black.ttf",
    "ar_bold": "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "ar_regular": "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "en_black": "/usr/share/fonts/truetype/noto/NotoSans-Black.ttf",
    "en_bold": "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "en_regular": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "mono": "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
}

def has_arabic(text):
    return any('\u0600' <= c <= '\u06FF' for c in text)

def shape(text):
    """Reshape Arabic text for correct joining + RTL display order."""
    if _AR_OK and has_arabic(text):
        return get_display(arabic_reshaper.reshape(text))
    return text

def sanitize(text):
    """Noto Arabic lacks U+2026; avoid tofu boxes in captions."""
    return (text or "").replace("…", "...").replace("«", '"').replace("»", '"')

def shape_words(text):
    """Shape word by word (keeps per-word coloring possible for karaoke)."""
    out = []
    for w in text.split():
        if _AR_OK and has_arabic(w):
            out.append(get_display(arabic_reshaper.reshape(w)))
        else:
            out.append(w)
    return out

# ---------------------------------------------------------------------------
# The style gallery. Each preset: font, size, colors, stroke, box, placement,
# extras. Add your own by copying a dict and renaming it.
# ---------------------------------------------------------------------------
CAPTION_STYLES = {
    "hormozi": dict(
        desc="Huge centered bold, current word pops green",
        font="auto_black", size=92, color="#FFFFFF", accent="#39FF14",
        stroke=8, stroke_color="#000000", y=0.56, box=None, anim="pop",
    ),
    "mrbeast": dict(
        desc="Massive yellow, heavy black outline, slight tilt",
        font="auto_black", size=98, color="#FFE600", accent="#FF3B3B",
        stroke=10, stroke_color="#000000", y=0.55, box=None, anim="pop", rotate=-3,
    ),
    "karaoke": dict(
        desc="Word-by-word follow-along, current word glows yellow",
        font="auto_bold", size=80, color="#FFFFFF", accent="#FFE600",
        stroke=6, stroke_color="#000000", y=0.60, box=None, anim="karaoke",
    ),
    "cinematic": dict(
        desc="Small quiet serif-feel line near the bottom",
        font="auto_regular", size=54, color="#F5F5F0", accent="#F5F5F0",
        stroke=2, stroke_color="#000000", y=0.80, box=None, anim="fade", letterspace=6,
    ),
    "podcast": dict(
        desc="Lower-third bar, name-plate look",
        font="auto_bold", size=62, color="#FFFFFF", accent="#7C4DFF",
        stroke=0, stroke_color="#000000", y=0.72,
        box=dict(fill=(10, 10, 20, 190), pad=34, radius=26), anim="fade",
    ),
    "gold": dict(
        desc="Luxury gold with dark rim",
        font="auto_black", size=86, color="#FFD700", accent="#FFF3B0",
        stroke=4, stroke_color="#5A4100", y=0.58, box=None, anim="fade",
    ),
    "minimal": dict(
        desc="Thin small clean white, no outline",
        font="auto_regular", size=52, color="#FFFFFF", accent="#FFFFFF",
        stroke=0, stroke_color="#000000", y=0.74, box=None, anim="fade",
    ),
    "pop": dict(
        desc="White text on loud magenta bubble",
        font="auto_black", size=78, color="#FFFFFF", accent="#FFFFFF",
        stroke=0, stroke_color="#000000", y=0.60,
        box=dict(fill=(255, 0, 128, 235), pad=30, radius=40), anim="pop",
    ),
    "vhs": dict(
        desc="Retro tape: mono font + red/blue chroma ghost",
        font="mono", size=60, color="#FFFFFF", accent="#00FFEA",
        stroke=2, stroke_color="#101010", y=0.68, box=None, anim="fade", chroma=4,
    ),
    "ghost": dict(
        desc="INVENTED - horror whisper: blurred pale text with blood glow",
        font="ar_black", size=88, color="#EDEDED", accent="#FF2222",
        stroke=3, stroke_color="#1A0000", y=0.58, box=None, anim="flicker",
        glow=(160, 0, 0, 130), blur=1.2,
    ),
    "aswat_subs": dict(
        desc="Channel preset: yellow English subs, bottom, black rim",
        font="en_bold", size=64, color="#FFE600", accent="#FFE600",
        stroke=5, stroke_color="#000000", y=0.85, box=None, anim="fade",
    ),
}

def _font_for(style, text, size=None):
    key = style["font"]
    if key == "auto_black":
        key = "ar_black" if has_arabic(text) else "en_black"
    elif key == "auto_bold":
        key = "ar_bold" if has_arabic(text) else "en_bold"
    elif key == "auto_regular":
        key = "ar_regular" if has_arabic(text) else "en_regular"
    return ImageFont.truetype(FONTS[key], size or style["size"])

def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))

def draw_caption(base, text, style, highlight_idx=None):
    """Draw one caption onto an RGBA image (1080x1920). Returns the image.
    highlight_idx: index of the 'current' word for karaoke/pop styles.
    Auto-fits the font so the line never leaves the safe area."""
    W, H = base.size
    text = sanitize(text)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    words = text.split()
    shaped_words = shape_words(text)
    rtl = has_arabic(text)
    max_w = W * 0.92
    size = style["size"]
    while True:
        font = _font_for(style, text, size)
        space_w = d.textlength(" ", font=font)
        widths = [d.textlength(w, font=font) for w in shaped_words]
        total_w = sum(widths) + space_w * (len(words) - 1)
        if total_w <= max_w or size <= 26:
            break
        size = int(size * max_w / total_w * 0.97)
    style = dict(style, size=size)
    y = int(style["y"] * H)

    def draw_word(x, word, fill, fnt=font):
        sw = style.get("stroke", 0)
        if style.get("chroma"):
            off = style["chroma"]
            d.text((x - off, y), word, font=fnt, fill=(255, 0, 60, 200), stroke_width=0)
            d.text((x + off, y), word, font=fnt, fill=(0, 255, 235, 200), stroke_width=0)
        d.text((x, y), word, font=fnt, fill=fill,
               stroke_width=sw, stroke_fill=style.get("stroke_color", "#000"))

    # optional backing box
    bbox_h = style["size"] * 1.5
    if style.get("box"):
        b = style["box"]
        x0 = (W - total_w) / 2 - b["pad"]
        x1 = (W + total_w) / 2 + b["pad"]
        d.rounded_rectangle([x0, y - b["pad"] * 0.6, x1, y + bbox_h],
                            radius=b["radius"], fill=b["fill"])

    if style.get("glow"):  # blood glow behind (ghost style)
        glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        full = " ".join(shaped_words)
        gd.text(((W - total_w) / 2, y), full, font=font, fill=style["glow"])
        glow = glow.filter(ImageFilter.GaussianBlur(18))
        layer = Image.alpha_composite(layer, glow)
        d = ImageDraw.Draw(layer)

    x = (W - total_w) / 2
    for i, w in enumerate(shaped_words):
        fill = style["color"]
        if style["anim"] in ("karaoke", "pop") and highlight_idx is not None:
            fill = style["accent"] if i == highlight_idx else style["color"]
            if style["anim"] == "karaoke" and i > (highlight_idx or 0):
                fill = style["color"]
        draw_word(x, w, _hex(fill) if isinstance(fill, str) else fill)
        x += widths[i] + space_w

    if style.get("blur"):
        soft = layer.filter(ImageFilter.GaussianBlur(style["blur"]))
        layer = Image.alpha_composite(soft, layer)

    if style.get("rotate"):
        # rotate around caption center
        cx, cy = W / 2, y + bbox_h / 2
        layer = layer.rotate(style["rotate"], resample=Image.BICUBIC, center=(cx, cy))

    return Image.alpha_composite(base, layer)

def make_overlay(text, style_name, size=(1080, 1920), highlight_idx=None):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    return draw_caption(img, text, CAPTION_STYLES[style_name], highlight_idx)

def style_names():
    return list(CAPTION_STYLES.keys())
