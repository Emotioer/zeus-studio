# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Cliffhanger endings library (مكتبة النهايات المشوّقة)."""
import random

CLIFFHANGERS = {
    "horror": [
        "بس اللي طلع من الباب... مش هو اللي دخل",
        "وفي المراية... حد بيبص لك ومش بيرمش",
        "الصوت وقف فجأة... عشان حاجة أكبر سمعت",
        "ولما نور... مكانش فيه حد. ولا المرة دي",
        "الرسالة التانية وصلت... من رقمك انت",
        "الباب اتقفل... من جوا الأوضة",
        "وفي التسجيل... صوت تالت بينهم",
    ],
    "mystery": [
        "بس الخريطة كانت مرسومة... بإيده هو",
        "والاسم اللي في الورقة... اسمك انت",
        "اللي شافه في الصورة... خلاه يمشي في نص الليل",
    ],
    "hype": [
        "واللي جاي أقوى... مستنيين الجزء التاني؟",
        "كمل في الجزء الجاي... اللي حصل ميتصدقش",
    ],
}

def pick(mood="horror", seed=None, exclude=None):
    bank = CLIFFHANGERS.get(mood, CLIFFHANGERS["horror"])
    bank = [c for c in bank if c != exclude] or bank
    rng = random.Random(seed)
    return rng.choice(bank)
