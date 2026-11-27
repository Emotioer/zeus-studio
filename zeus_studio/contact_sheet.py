# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Style-gallery contact sheet: one preview frame per caption style."""
import math
from PIL import Image, ImageDraw, ImageFont
from . import captions, visuals

def build_contact_sheet(out_path, sample_ar=None, sample_en=None,
                        tile=(540, 960), cols=4):
    from . import brand
    sample_ar = sample_ar or brand.STUDIO_NAME_AR
    sample_en = sample_en or brand.STUDIO_NAME
    names = captions.style_names()
    rows = math.ceil(len(names) / cols)
    tw, th = tile
    label_h = 64
    sheet = Image.new("RGB", (cols * tw, rows * (th + label_h)), (12, 12, 16))
    label_font = ImageFont.truetype(captions.FONTS["en_bold"], 30)
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        r, c = divmod(i, cols)
        bg_path = "/tmp/_cs_bg_%d.jpg" % i
        visuals.make_scene_image(bg_path, W=tw * 2, H=th * 2,
                                 mood="cinematic", motif="signal" if i % 3 == 0 else "moon",
                                 seed=i + 3)
        bg = Image.open(bg_path).resize(tile).convert("RGBA")
        style = dict(captions.CAPTION_STYLES[name])
        k = tw / 1080.0  # shrink preset to tile size
        style["size"] = int(style["size"] * k)
        style["stroke"] = int(style.get("stroke", 0) * k)
        if style.get("box"):
            b = dict(style["box"]); b["pad"] = int(b["pad"] * k); b["radius"] = int(b["radius"] * k)
            style["box"] = b
        sample = sample_en if name in ("aswat_subs", "vhs", "cinematic") else sample_ar
        frame = captions.draw_caption(bg, sample, style,
                                      highlight_idx=1 if style["anim"] in ("karaoke", "pop") else None)
        x0, y0 = c * tw, r * (th + label_h)
        sheet.paste(frame.convert("RGB"), (x0, y0))
        d.rectangle([x0, y0 + th, x0 + tw, y0 + th + label_h], fill=(18, 18, 24))
        d.text((x0 + 14, y0 + th + 14), "%d. %s" % (i + 1, name),
               font=label_font, fill=(255, 230, 0))
    sheet.save(out_path, quality=92)
    return out_path
