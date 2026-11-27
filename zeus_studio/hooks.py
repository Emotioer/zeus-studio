# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Hook generator: the first 3 seconds decide everything (الهوك).
Template banks keyed by story keywords; deterministic with a seed."""
import hashlib
import random

GENERIC = [
    "اللي هتسمعه دلوقتي... مش هتقدر تنام بعده",
    "اسمعني للآخر... عشان النهاية مش طبيعية",
    "لو صاحبك بعتلك الفيديو ده... متتفرجش عليه لوحدك",
    "الحكاية دي حصلت... ومتكررتش غير مرة واحدة بس",
    "قبل ما تكمل... اتأكد إن النور والِع",
]
KEYWORD_HOOKS = {
    "باب":  ["متفتحش الباب... مهما سمعت صوت مين",
             "الباب ده ليه لازمة... ولو فتحته مش هتقفل تاني"],
    "مرايا": ["متبصش في المرايا بعد نص الليل... اسألني ليه",
              "المرايا شافت اللي محدش شافه..."],
    "تليفون": ["التليفون رن الساعة تلاتة الفجر... والرقم غلط",
               "لو رن عليك الرقم ده... متردش"],
    "صوت":  ["الصوت ده مصدره مش من الدنيا دي...",
             "سجّل الصوت... وسمعه بالصدفة بعدها"],
    "عمارة": ["العمارة دي فيها شقة محدش يسكنها... رسمي",
              "الدور الرابع... مش موجود على العداد"],
    "أوضة": ["الأوضة اللي في الآخر... متدخلهاش",
             "سكنت في الأوضة دي أسبوع واحد بس..."],
    "مدرسة": ["المدرسة اتقفلت من ٢٠ سنة... بس النور لسه بينور",
              "فصل ٣/ج... محدش عايز يتنقل ليه"],
}

def generate_hook(text, mood="horror", seed=None):
    """Pick a hook line that fits the story's keywords."""
    rng = random.Random(seed if seed is not None
                        else int(hashlib.md5(text.encode()).hexdigest(), 16))
    for kw, bank in KEYWORD_HOOKS.items():
        if kw in text:
            return rng.choice(bank)
    return rng.choice(GENERIC)
