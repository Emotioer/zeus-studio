# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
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
    "neon": dict(
        desc="Cyber neon: cyan glow, magenta pop word",
        font="auto_black", size=84, color="#00FFEA", accent="#FF00A8",
        stroke=2, stroke_color="#001A1A", y=0.58, box=None, anim="karaoke",
        glow=(0, 255, 234, 110),
    ),
    "fire": dict(
        desc="Burning orange with ember glow",
        font="auto_black", size=88, color="#FF6B00", accent="#FFD000",
        stroke=4, stroke_color="#2A0800", y=0.58, box=None, anim="pop",
        glow=(255, 60, 0, 130),
    ),
    "ice": dict(
        desc="Frozen blue-white with cold glow",
        font="auto_black", size=86, color="#B8F1FF", accent="#FFFFFF",
        stroke=3, stroke_color="#002233", y=0.58, box=None, anim="fade",
        glow=(120, 220, 255, 110),
    ),
    "outline": dict(
        desc="No fill, just a bold white contour",
        font="auto_black", size=90, color=(0, 0, 0, 0), accent=(0, 0, 0, 0),
        stroke=5, stroke_color="#FFFFFF", y=0.58, box=None, anim="fade",
    ),
    "comic": dict(
        desc="Black on yellow comic burst box",
        font="auto_black", size=76, color="#141414", accent="#B00020",
        stroke=0, stroke_color="#000000", y=0.60,
        box=dict(fill=(255, 214, 0, 245), pad=30, radius=8), anim="pop",
    ),
    "news": dict(
        desc="Breaking-news red lower third",
        font="auto_bold", size=56, color="#FFFFFF", accent="#FFE600",
        stroke=0, stroke_color="#000000", y=0.80,
        box=dict(fill=(200, 16, 32, 235), pad=26, radius=6), anim="fade",
    ),
    "terminal": dict(
        desc="Hacker terminal: green mono on dark band",
        font="mono", size=54, color="#33FF33", accent="#ADFF2F",
        stroke=0, stroke_color="#000000", y=0.66,
        box=dict(fill=(0, 12, 0, 210), pad=24, radius=4), anim="fade",
    ),
    "sticker": dict(
        desc="Die-cut sticker: white with fat black rim, tilted",
        font="auto_black", size=88, color="#FFFFFF", accent="#FF3B3B",
        stroke=12, stroke_color="#0A0A0A", y=0.56, box=None, anim="pop", rotate=-2,
    ),
    "royal": dict(
        desc="Majestic gold with a crown-warm glow",
        font="auto_black", size=90, color="#FFD700", accent="#FFF6C0",
        stroke=4, stroke_color="#3A2A00", y=0.56, box=None, anim="fade",
        glow=(255, 200, 40, 90),
    ),
    "retro": dict(
        desc="70s warm orange, slight tilt",
        font="auto_black", size=84, color="#FFB347", accent="#FF7F50",
        stroke=4, stroke_color="#4A2C14", y=0.60, box=None, anim="fade", rotate=-2,
    ),
    "netflix": dict(
        desc="Classic streamer subs: white, bottom, black rim",
        font="auto_bold", size=62, color="#FFFFFF", accent="#FFFFFF",
        stroke=6, stroke_color="#000000", y=0.86, box=None, anim="fade",
    ),
    "quote": dict(
        desc="Quiet big quote, warm paper tone",
        font="auto_regular", size=64, color="#F0EAD6", accent="#FFD700",
        stroke=2, stroke_color="#1A1408", y=0.50, box=None, anim="fade",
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

def _wrap_lines(text, font, max_w, draw, direction, max_lines=3):
    """Split text into at most max_lines lines that each fit max_w.

    Long Arabic lines used to shrink to 24px and run edge to edge; wrapping
    keeps the type readable on a phone. Returns None when it cannot fit.
    """
    words = text.split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for w in words[1:]:
        trial = cur + " " + w
        if draw.textlength(trial, font=font, direction=direction) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                return None
    lines.append(cur)
    if len(lines) > max_lines:
        return None
    return lines


def draw_caption(base, text, style, highlight_idx=None):
    """Draw one caption onto an RGBA image. Returns the image.

    Rendering uses PIL's libraqm backend (direction=rtl/ltr) which does
    Arabic shaping + bidi reordering natively - no manual reshaping.
    highlight_idx: index of the 'current' word for karaoke/pop styles.
    The final layer is bbox-checked against the safe area and rescaled
    down if anything (stroke, glow, rotation) pushed it wider.
    """
    W, H = base.size
    text = sanitize(text)
    words = text.split()
    rtl = has_arabic(text)
    direction = "rtl" if rtl else "ltr"
    karaoke = style["anim"] in ("karaoke", "pop") and highlight_idx is not None
    max_w = W * 0.90
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))

    # fit pass (fast, raqm measurement)
    size = style["size"]
    for _ in range(40):
        font = _font_for(style, text, size)
        if karaoke:
            space_w = probe.textlength(" ", font=font, direction=direction)
            widths = [probe.textlength(w, font=font, direction=direction) for w in words]
            total_w = sum(widths) + space_w * (len(words) - 1)
        else:
            widths = None
            space_w = probe.textlength(" ", font=font, direction=direction)
            lines_fit = _wrap_lines(text, font, max_w, probe, direction, 3)
            if lines_fit is not None:
                total_w = max(probe.textlength(l, font=font, direction=direction)
                              for l in lines_fit)
            else:
                total_w = probe.textlength(text, font=font, direction=direction) * 1.4
        if (karaoke and total_w <= max_w) or (not karaoke and lines_fit is not None) \
                or size <= 26:
            break
        if karaoke:
            size = max(26, int(size * max_w / total_w * 0.96))
        else:
            size = max(26, int(size * 0.92))

    def render(sz):
        font = _font_for(style, text, sz)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        y = int(style["y"] * H)
        sw = int(style.get("stroke", 0) * sz / style["size"])
        scol = style.get("stroke_color", "#000")
        base_col = _hex(style["color"]) if isinstance(style["color"], str) else style["color"]
        acc_col = _hex(style["accent"]) if isinstance(style["accent"], str) else style["accent"]

        if karaoke:
            spw = d.textlength(" ", font=font, direction=direction)
            ws = [d.textlength(w, font=font, direction=direction) for w in words]
            tot = sum(ws) + spw * (len(words) - 1)
            x_left = (W - tot) / 2
            # RTL: first logical word sits at the RIGHT edge of the line
            positions = []
            cursor = x_left + tot if rtl else x_left
            for i, w in enumerate(words):
                if rtl:
                    cursor -= ws[i]
                    positions.append(cursor)
                    cursor -= spw
                else:
                    positions.append(cursor)
                    cursor += ws[i] + spw
            if style.get("box"):
                b = style["box"]
                d.rounded_rectangle([x_left - b["pad"], y - b["pad"] * 0.6,
                                     x_left + tot + b["pad"], y + sz * 1.5],
                                    radius=b["radius"], fill=b["fill"])
            for i, w in enumerate(words):
                fill = acc_col if i == highlight_idx else base_col
                if style.get("chroma"):
                    off = style["chroma"]
                    d.text((positions[i] - off, y), w, font=font, fill=(255, 0, 60, 200), direction=direction)
                    d.text((positions[i] + off, y), w, font=font, fill=(0, 255, 235, 200), direction=direction)
                d.text((positions[i], y), w, font=font, fill=fill,
                       stroke_width=sw, stroke_fill=scol, direction=direction)
        else:
            lns = _wrap_lines(text, font, max_w, d, direction, 3) or [text]
            n = len(lns)
            lh = int(sz * 1.18)
            y0 = y - (n - 1) * lh // 2
            if style.get("box"):
                b = style["box"]
                widest = max(d.textlength(l, font=font, direction=direction) for l in lns)
                d.rounded_rectangle([(W - widest) / 2 - b["pad"], y0 - b["pad"] * 0.6,
                                     (W + widest) / 2 + b["pad"],
                                     y0 + (n - 1) * lh + sz * 1.5 + b["pad"] * 0.6],
                                    radius=b["radius"], fill=b["fill"])
            for i, ln in enumerate(lns):
                ly = y0 + i * lh
                tw = d.textlength(ln, font=font, direction=direction)
                x = (W - tw) / 2
                if style.get("glow"):
                    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(glow).text((x, ly), ln, font=font,
                                              fill=style["glow"], direction=direction)
                    layer = Image.alpha_composite(layer, glow.filter(ImageFilter.GaussianBlur(18)))
                    d = ImageDraw.Draw(layer)
                if style.get("chroma"):
                    off = style["chroma"]
                    d.text((x - off, ly), ln, font=font, fill=(255, 0, 60, 200), direction=direction)
                    d.text((x + off, ly), ln, font=font, fill=(0, 255, 235, 200), direction=direction)
                d.text((x, ly), ln, font=font, fill=base_col,
                       stroke_width=sw, stroke_fill=scol, direction=direction)
        if style.get("blur"):
            soft = layer.filter(ImageFilter.GaussianBlur(style["blur"]))
            layer = Image.alpha_composite(soft, layer)
        if style.get("rotate"):
            layer = layer.rotate(style["rotate"], resample=Image.BICUBIC,
                                 center=(W / 2, y + sz * 0.75))
        return layer

    layer = render(size)
    # enforce the safe area on actual rendered pixels (stroke/glow can widen it)
    for _ in range(4):
        bbox = layer.getchannel("A").getbbox()
        if not bbox or (bbox[2] - bbox[0]) <= W * 0.94:
            break
        size = max(20, int(size * 0.92))
        layer = render(size)
    return Image.alpha_composite(base, layer)

def make_overlay(text, style_name, size=(1080, 1920), highlight_idx=None):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    return draw_caption(img, text, CAPTION_STYLES[style_name], highlight_idx)

def style_names():
    return list(CAPTION_STYLES.keys())


def make_overlay_bilingual(ar_text, en_text, style_name, size=(1080, 1920), highlight_idx=None):
    """Arabic caption in the chosen style + smaller English line under it."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    style = dict(CAPTION_STYLES[style_name])
    img = draw_caption(img, ar_text, style, highlight_idx=highlight_idx)
    en_style = dict(CAPTION_STYLES["minimal"])
    en_style.update(y=min(0.9, style["y"] + 0.085), size=max(30, style["size"] - 20))
    img = draw_caption(img, en_text, en_style)
    return img

# ----------------------------------------------------------- trending batch (v0.4)
CAPTION_STYLES.update({
    "submagic": dict(desc="White bold, current word on yellow pill",
        font="auto_black", size=84, color="#FFFFFF", accent="#FFE600",
        stroke=6, stroke_color="#000000", y=0.58, box=None, anim="karaoke"),
    "capcut": dict(desc="Huge white on black bubble, pop word",
        font="auto_black", size=90, color="#FFFFFF", accent="#00FFEA",
        stroke=0, stroke_color="#000000", y=0.58,
        box=dict(fill=(0, 0, 0, 200), pad=28, radius=22), anim="pop"),
    "typewriter": dict(desc="Mono terminal green on dark box",
        font="mono", size=58, color="#33FF66", accent="#FFE600",
        stroke=0, stroke_color="#000000", y=0.62,
        box=dict(fill=(0, 20, 8, 220), pad=26, radius=8), anim="fade"),
    "glitch": dict(desc="Glitch: white with strong red/cyan chroma",
        font="auto_black", size=86, color="#FFFFFF", accent="#FF3355",
        stroke=3, stroke_color="#000000", y=0.58, box=None, anim="flicker", chroma=7),
    "vaporwave": dict(desc="Pink/cyan retro wave glow",
        font="auto_black", size=84, color="#FF71CE", accent="#01CDFE",
        stroke=2, stroke_color="#2A0A2E", y=0.58, box=None, anim="karaoke",
        glow=(255, 113, 206, 120)),
    "brutalist": dict(desc="Black slab, white huge, no mercy",
        font="auto_black", size=96, color="#FFFFFF", accent="#FFFFFF",
        stroke=0, stroke_color="#000000", y=0.56,
        box=dict(fill=(0, 0, 0, 255), pad=30, radius=0), anim="pop"),
    "y2k": dict(desc="Chrome silver with electric blue glow",
        font="auto_black", size=84, color="#E8EEF5", accent="#7DF9FF",
        stroke=3, stroke_color="#101828", y=0.58, box=None, anim="fade",
        glow=(125, 249, 255, 110)),
    "chalk": dict(desc="Handwritten chalk white, slight tilt",
        font="ar_regular", size=66, color="#F5F5F5", accent="#FFE600",
        stroke=1, stroke_color="#111111", y=0.64, box=None, anim="fade", rotate=-2),
    "graffiti": dict(desc="Street green, fat black outline, tilted",
        font="auto_black", size=90, color="#39FF14", accent="#FF3B3B",
        stroke=10, stroke_color="#000000", y=0.58, box=None, anim="pop", rotate=3),
    "sports": dict(desc="Stadium: white bold on navy box, red accent",
        font="auto_black", size=78, color="#FFFFFF", accent="#FF3B3B",
        stroke=0, stroke_color="#000000", y=0.60,
        box=dict(fill=(8, 24, 64, 230), pad=26, radius=12), anim="pop"),
    "gaming": dict(desc="Streamer purple/cyan neon",
        font="auto_black", size=82, color="#B537F2", accent="#00FFEA",
        stroke=3, stroke_color="#0A0014", y=0.58, box=None, anim="karaoke",
        glow=(181, 55, 242, 120)),
    "breaking": dict(desc="Breaking news: huge white on red banner",
        font="auto_black", size=80, color="#FFFFFF", accent="#FFFFFF",
        stroke=0, stroke_color="#000000", y=0.60,
        box=dict(fill=(200, 16, 16, 240), pad=28, radius=6), anim="pop"),
    "luxury": dict(desc="Quiet luxury: letterspaced thin gold",
        font="auto_regular", size=58, color="#D4AF37", accent="#FFF3B0",
        stroke=1, stroke_color="#1A1405", y=0.70, box=None, anim="fade", letterspace=10),
    "asmr": dict(desc="Tiny soft whisper line, low placement",
        font="auto_regular", size=46, color="#E8E8E8", accent="#E8E8E8",
        stroke=1, stroke_color="#000000", y=0.82, box=None, anim="fade"),
    "facts": dict(desc="White bold on a dark translucent strip (his pick, 11:52)",
        font="auto_black", size=70, color="#FFFFFF", accent="#FFD60A",
        stroke=0, stroke_color="#000000", y=0.66,
        box=dict(fill=(0, 0, 0, 150), pad=40, radius=10), anim="fade"),
    "motivation": dict(desc="Huge centered white with soft halo",
        font="auto_black", size=94, color="#FFFFFF", accent="#FFD700",
        stroke=4, stroke_color="#000000", y=0.50, box=None, anim="pop",
        glow=(255, 255, 255, 90)),
    "tiktok": dict(desc="TikTok classic: white, black rim, cyan/red ghost",
        font="auto_bold", size=82, color="#FFFFFF", accent="#FE2C55",
        stroke=5, stroke_color="#000000", y=0.60, box=None, anim="pop", chroma=5),
})
