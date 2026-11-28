# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Visuals: procedural cinematic backgrounds, Ken Burns motion, grade presets.

Scenes are generated at 1.5x output resolution so zoompan motion stays smooth.
Motifs (moon, door, eyes, signal, pyramids) are simple geometric silhouettes,
drawn with PIL - moody on purpose, no stock footage needed.
"""
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MOOD_COLORS = {
    "horror":    [((8, 8, 14), (28, 6, 10)), ((10, 12, 8), (6, 20, 16))],
    "hype":      [((20, 4, 40), (90, 10, 60)), ((5, 20, 50), (0, 90, 120))],
    "cinematic": [((12, 12, 16), (40, 36, 30)), ((8, 14, 24), (30, 40, 55))],
    "luxury":    [((16, 12, 4), (60, 45, 10)), ((10, 8, 2), (40, 32, 8))],
}

def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def make_scene_image(path, W=1620, H=2880, mood="horror", motif="moon", seed=0,
                     glow_color=None):
    rnd = random.Random(seed)
    top, bottom = MOOD_COLORS.get(mood, MOOD_COLORS["horror"])[seed % 2]
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        c = _lerp(top, bottom, y / H)
        for x in range(0, W, 4):  # fast fill via horizontal steps
            for dx in range(4):
                if x + dx < W:
                    px[x + dx, y] = c
    d = ImageDraw.Draw(img, "RGBA")

    # radial glow (single disc + heavy blur = no banding)
    gx, gy = rnd.randint(W // 4, 3 * W // 4), rnd.randint(H // 5, H // 2)
    glow = glow_color or (200, 180, 140, 110)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    r = min(W, H) // 3
    gd.ellipse([gx - r, gy - r, gx + r, gy + r], fill=glow)
    gl = gl.filter(ImageFilter.GaussianBlur(min(W, H) // 5))
    img = Image.alpha_composite(img.convert("RGBA"), gl).convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")

    # fog bands
    fog = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fog)
    for _ in range(7):
        fy = rnd.randint(0, H)
        fh = rnd.randint(60, 260)
        fd.ellipse([-W // 4, fy, W + W // 4, fy + fh],
                   fill=(180, 190, 210, rnd.randint(8, 26)))
    fog = fog.filter(ImageFilter.GaussianBlur(90))
    img = Image.alpha_composite(img.convert("RGBA"), fog).convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")

    _draw_motif(d, motif, W, H, rnd)

    # vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.35, -H * 0.25, W * 1.35, H * 1.25], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(220))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(img, black, vig)

    # grain
    arr = np.asarray(img).astype(np.int16)
    noise = np.random.default_rng(seed).integers(-9, 10, arr.shape[:2])
    arr = np.clip(arr + noise[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(path, quality=92)
    return path

def _draw_motif(d, motif, W, H, rnd):
    if motif == "moon":
        r = W // 7
        cx, cy = int(W * 0.72), int(H * 0.20)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(235, 225, 200, 220))
        d.ellipse([cx - r + r // 3, cy - r // 6, cx + r + r // 3, cy + r - r // 6],
                  fill=(10, 10, 16, 240))  # crescent bite
    elif motif == "door":
        dw, dh = int(W * 0.42), int(H * 0.34)
        x0, y0 = (W - dw) // 2, int(H * 0.40)
        d.rectangle([x0, y0, x0 + dw, y0 + dh], fill=(14, 10, 8, 255),
                    outline=(150, 120, 80, 255), width=16)
        slit = int(dw * 0.05)  # door ajar: light slit
        d.polygon([(x0 + dw - slit * 3, y0), (x0 + dw + slit, y0 - 20),
                   (x0 + dw + slit, y0 + dh + 20), (x0 + dw - slit * 3, y0 + dh)],
                  fill=(255, 230, 160, 235))
        # handle
        d.ellipse([x0 + int(dw * 0.08), y0 + int(dh * 0.48), x0 + int(dw * 0.14),
                   y0 + int(dh * 0.54)], fill=(200, 170, 110, 255))
    elif motif == "eyes":
        for ex in (0.36, 0.64):
            cx, cy = int(W * ex), int(H * 0.34)
            for r in range(120, 0, -10):
                d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2],
                          fill=(255, 45, 45, int(200 * (1 - r / 120))))
    elif motif == "signal":  # broadcast waves motif
        cx, cy = W // 2, int(H * 0.34)
        for i, r in enumerate(range(60, W // 2, 90)):
            d.arc([cx - r, cy - r, cx + r, cy + r], -60, 60,
                  fill=(255, 230, 0, 200 - i * 22), width=12)
            d.arc([cx - r, cy - r, cx + r, cy + r], 120, 240,
                  fill=(255, 230, 0, 200 - i * 22), width=12)
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 230, 0, 255))
    elif motif == "pyramids":
        base = int(H * 0.52)
        for (cx, hw, hh, shade) in ((0.28, 0.30, 0.20, (26, 22, 34)),
                                    (0.62, 0.38, 0.28, (18, 15, 26)),
                                    (0.90, 0.24, 0.14, (34, 28, 44))):
            d.polygon([(int(W * (cx - hw)), base), (int(W * cx), int(base - H * hh)),
                       (int(W * (cx + hw)), base)], fill=shade + (255,))
        d.ellipse([int(W * 0.68), int(H * 0.12), int(W * 0.82), int(H * 0.12) + int(W * 0.14)],
                  fill=(235, 225, 200, 200))  # moon over the pyramids

def kenburns_filter(direction="in", zoom_max=1.28, fps=30, w=1080, h=1920):
    """zoompan expression pair for a still image input (source >= 1.5x output)."""
    if direction == "static":
        return "zoompan=z='1.0':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=%d" % (w, h, fps)
    if direction == "in":
        z = "min(1.0001+0.0012*on,%.3f)" % zoom_max
    elif direction == "out":
        z = "max(%.3f-0.0012*on,1.0001)" % zoom_max
    else:  # pan
        z = "1.12"
    if direction == "pan":
        x = "(iw-iw/zoom)*on/(%d*8)" % fps
        y = "ih/2-(ih/zoom/2)"
    else:
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    return ("zoompan=z='%s':x='%s':y='%s':d=1:s=%dx%d:fps=%d" % (z, x, y, w, h, fps))

GRADE_FILTERS = {
    "horror":    "eq=contrast=1.15:brightness=-0.03:saturation=0.8,colorbalance=bs=0.12:gm=-0.05",
    "hype":      "eq=contrast=1.22:saturation=1.35:brightness=0.02",
    "cinematic": "eq=contrast=1.1:saturation=0.9,colorbalance=bs=0.08:gs=0.02",
    "luxury":    "eq=contrast=1.12:saturation=0.95:brightness=-0.02,colorbalance=rs=0.06:bs=-0.06",
    "none":      "null",
}

def motion_fx_filters(shake=False, grain=7, flicker=False, w=1080, h=1920):
    """Subtle handheld shake + animated film grain (+ optional horror flicker)."""
    parts = []
    if shake:
        parts.append("crop=iw-24:ih-24:(in_w-out_w)/2+6*sin(2*PI*t*0.9):(in_h-out_h)/2+6*cos(2*PI*t*1.3)")
        parts.append("scale=%d:%d" % (w, h))
    if grain:
        parts.append("noise=alls=%d:allf=t+u" % grain)
    if flicker:
        parts.append("drawbox=x=0:y=0:w=iw:h=ih:color=black@0.30:t=fill:enable='lt(mod(t\,1.9)\,0.045)'")
    return ",".join(parts) if parts else None
