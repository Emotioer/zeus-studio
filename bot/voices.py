# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Narrator voices for the bot. Free Microsoft neural Arabic voices (edge-tts).

The full Arabic catalog has 32 voices; MENU curates the strong ones for the
channel. Every voice in EXTRA is also selectable by number."""
from zeus_studio.tts import EDGE_DEFAULT

DEFAULT_VOICE = "ar-EG-ShakirNeural"  # شاكر - his pick (23:19, tuned for naturalness)

# (edge voice id, friendly label)
MENU = [
    ("ar-EG-ShakirNeural", "شاكر 🇪🇬 (راجل مصري)"),
    ("ar-EG-SalmaNeural",  "سلمى 🇪🇬 (ست مصرية)"),
    ("ar-SA-HamedNeural",  "حامد 🇸🇦 (راجل، فصحى دراماتيك)"),
    ("ar-SA-ZariyahNeural","زارية 🇸🇦 (ست، فصحى)"),
    ("ar-JO-TaimNeural",   "تيم 🇯🇴 (راجل، فصحى واضحة)"),
    ("ar-QA-MoazNeural",   "معاذ 🇶🇦 (راجل خليجي)"),
    ("ar-IQ-BasselNeural", "باسل 🇮🇶 (راجل عراقي)"),
    ("ar-JO-SanaNeural",   "سناء 🇯🇴 (ست)"),
    ("ar-AE-FatimaNeural", "فاطمة 🇦🇪 (ست إماراتية)"),
    ("ar-AE-HamdanNeural", "حمدان 🇦🇪 (راجل إماراتي)"),
    ("ar-MA-JamalNeural",  "جمال 🇲🇦 (راجل مغربي)"),
    ("ar-MA-MounaNeural",  "منى 🇲🇦 (ست مغربية)"),
    ("ar-KW-FahedNeural",  "فهد 🇰🇼 (راجل كويتي)"),
    ("ar-KW-NouraNeural",  "نورة 🇰🇼 (ست كويتية)"),
    ("ar-BH-AliNeural",    "علي 🇧🇭 (راجل بحريني)"),
    ("ar-BH-LailaNeural",  "ليلى 🇧🇭 (ست بحرينية)"),
    ("ar-OM-AbdullahNeural","عبدالله 🇴🇲 (راجل عماني)"),
    ("ar-OM-AyshaNeural",  "عايشة 🇴🇲 (ست عمانية)"),
    ("ar-QA-AmalNeural",   "أمل 🇶🇦 (ست قطرية)"),
    ("ar-IQ-RanaNeural",   "رنا 🇮🇶 (ست عراقية)"),
    ("ar-LB-RamiNeural",   "رامي 🇱🇧 (راجل لبناني)"),
    ("ar-LB-LaylaNeural",  "ليلى 🇱🇧 (ست لبنانية)"),
    ("ar-SY-LaithNeural",  "ليث 🇸🇾 (راجل سوري)"),
    ("ar-SY-AmanyNeural",  "أماني 🇸🇾 (ست سورية)"),
    ("ar-EG" , None),  # placeholder removed below
]
MENU = [m for m in MENU if m[1]]  # drop placeholder

_BY_ID = {v: i + 1 for i, (v, _l) in enumerate(MENU)}

# in-memory per-chat picks; reset on redeploy/restart (free tier has no disk)
_user_voices = {}

def current(chat_id):
    return _user_voices.get(chat_id, DEFAULT_VOICE)

def set_voice(chat_id, idx):
    """1-based menu index -> (voice_id, label) or None."""
    if 1 <= idx <= len(MENU):
        v, label = MENU[idx - 1]
        _user_voices[chat_id] = v
        return v, label
    return None

def label_of(voice_id):
    for v, l in MENU:
        if v == voice_id:
            return l
    return voice_id

def menu_text(chat_id):
    cur = current(chat_id)
    lines = ["🎙 صوت الراوي دلوقتي: %s" % label_of(cur), "", "اختار رقم الصوت اللي يعجبك:"]
    for i, (_v, l) in enumerate(MENU, 1):
        mark = " ✅" if _v == cur else ""
        lines.append("%d. %s%s" % (i, l, mark))
    lines.append("")
    lines.append("ابعت: /voice متبوع بالرقم (مثال: /voice 3)")
    return "\n".join(lines)
