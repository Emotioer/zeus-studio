# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Title + hashtags + description generator (مولّد العنوان والهاشتاجات)."""
from . import brand

THEME_TAGS = {
    "باب": ["#الباب", "#متفتحش"], "مرايا": ["#المرايا"], "تليفون": ["#المكالمة"],
    "مدرسة": ["#المدرسة"], "عمارة": ["#العمارة"], "قبر": ["#المقابر"],
}
BASE_TAGS = ["#رعب", "#حكايات", "#قصص_رعب", "#ريلز", "#ترند", "#اكسبلور"]

def generate(script_text, hook=None, question=None, part=None):
    """Build ready-to-post metadata from the story text."""
    # title: hook if short, else the first striking clause
    src = hook or script_text.strip().split("\n")[0]
    for sep in (".", "،", "..."):
        if sep in src:
            src = src.split(sep)[0]
            break
    title = src.strip()
    if len(title) > 48:
        title = title[:45].rsplit(" ", 1)[0] + "..."
    if part:
        title = "%s | الحلقة %d" % (title, part)
    tags = list(BASE_TAGS)
    for kw, extra in THEME_TAGS.items():
        if kw in script_text:
            tags = extra + tags
    desc = "%s\n\n%s\nتابعنا عشان الجزء الجاي 👻\n%s\n\n%s" % (
        title, question or "النهاية مش متوقعة...", " ".join(tags[:8]),
        brand.WATERMARK)
    return {"title": title, "hashtags": tags[:8], "description": desc}
