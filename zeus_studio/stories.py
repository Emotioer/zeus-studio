# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Story generator (مولّد القصص): combinatorial Egyptian horror micro-stories.
Each beat is a bank of lines; a seed picks a coherent combination.
Honest scope: template engine, not an LLM - lines are hand-written."""
import random
from . import cliffhangers, hooks

SETTINGS = [
    ("عمارة قديمة في وسط البلد", "عمارة", "الأسانسير وقف بين الدور الرابع والخامس... والعداد مفيهوش رابع"),
    ("مدرسة اتقفلت من عشرين سنة", "مدرسة", "فصل ٣/ج لسه فيه طباشير مكتوب على السبورة... بتاريخ إمبارح"),
    ("شقة سكنتها لوحدك أول مرة", "أوضة", "الجيران قالولك الشقة فاضية من سنين... بس حد كان بيطبخ كل ليلة"),
    ("قرية في الصعيد بيت جدك فيها", "تليفون", "تليفون البيت الأرضي رن... وهو مقطوع من عشر سنين"),
]
BEATS = [
    ["أول ليلة عدت عادي... تاني ليلة لقيت {sign}.",
     "سألت الجيران عن اللي بيحصل... الكل بص لبعض وسكت."],
    ["قررت أسجّل صوتي وأنا نايم... عشان أتأكد إني مش بتخيل.",
     "سمعت التسجيل الصبح... كان فيه نَفَس تاني معايا."],
    ["يومها قلت خلاص همشي... بس {obstacle}.",
     "وكل ما أقرب من الباب... الصوت يقرب مني."],
]
SIGNS = ["الكراسي كلها متقلبة", "باب الأوضة اللي جوا مفتوح", "ميه على الأرض على شكل رجلين"]
OBSTACLES = ["الشقة كانت مقفولة من برا", "النور قطع في العمارة كلها", "الأسانسير نزل لوحده للدور الأرضي"]

def generate(seed=None, part_count=None):
    """Returns a ready script dict for pipeline.build_from_script."""
    rng = random.Random(seed)
    setting, kw, twist = rng.choice(SETTINGS)
    beats = rng.choice(BEATS)
    sign = rng.choice(SIGNS)
    obstacle = rng.choice(OBSTACLES)
    lines = [
        "في %s." % setting,
        twist + ".",
        beats[0].format(sign=sign, obstacle=obstacle),
        beats[1],
        "وقفت جنب الباب... وسمعت صوت نفسي بيناديني بالاسم.",
    ]
    if len(lines) > 4:
        lines.insert(3, rng.choice([b for b in BEATS[2]]).format(obstacle=obstacle, sign=sign))
    text = " ".join(lines)
    script = {
        "title": "حكاية مولّدة",
        "scenes": [{"text": l} for l in lines],
        "question": cliffhangers.pick("horror", seed=rng.random()),
        "hook": hooks.generate_hook(text, seed=rng.random()),
        "_keywords": kw,
    }
    return script
