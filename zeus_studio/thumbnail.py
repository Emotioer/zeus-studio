# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Auto thumbnail (صورة الغلاف): frame or scene image + big title + episode badge."""
import os
import subprocess
from PIL import Image
from . import brand, captions, visuals

THEMES = {
    "classic": dict(style="hormozi", y=0.30, size=88, badge="news"),
    "big": dict(style="brutalist", y=0.42, size=110, badge="breaking"),
    "neon": dict(style="neon", y=0.32, size=84, badge="gaming"),
    "gold": dict(style="gold", y=0.30, size=84, badge="royal"),
    "minimal": dict(style="minimal", y=0.40, size=64, badge="minimal"),
}

def make_thumbnail(out_path, title, src_video=None, mood="horror", motif="eyes",
                   episode=None, t=0.05, theme="classic"):
    if src_video:
        frame = out_path + ".frame.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.2f" % t, "-i", src_video,
                        "-frames:v", "1", "-vf",
                        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                        frame], check=True)
        img = Image.open(frame).convert("RGBA")
    else:
        visuals.make_scene_image(out_path + ".base.jpg", mood=mood, motif=motif, seed=9)
        img = Image.open(out_path + ".base.jpg").convert("RGBA")
    th = THEMES.get(theme, THEMES["classic"])
    title_style = dict(captions.CAPTION_STYLES[th["style"]])
    title_style.update(y=th["y"], size=th["size"])
    img = captions.draw_caption(img, title, title_style)
    if episode:
        badge = dict(captions.CAPTION_STYLES[th["badge"]]); badge.update(y=0.18, size=52)
        img = captions.draw_caption(img, "الحلقة %s" % episode, badge)
    if not src_video:  # video frames already carry the baked watermark
        wm = dict(captions.CAPTION_STYLES["minimal"]); wm.update(y=0.945, size=34)
        img = captions.draw_caption(img, brand.WATERMARK, wm)
    img.convert("RGB").save(out_path, quality=92)
    return out_path
