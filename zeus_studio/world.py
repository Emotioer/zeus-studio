# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""عالم الحكاية: characters, places, the world timeline, the narrator, and the
locked visual style of a series.

A series is not just a look. It is the same faces in the same places, in the
same order of events, told by the same voice. This module holds that state so
part 4 of a story knows what part 1 established.
"""
import json
import os
import random

CHARACTERS = [
    {"id": "saber", "name_ar": "عم صابر", "role_ar": "بوّاب العمارة", "g": "m",
     "desc_ar": "بوّاب عارف كل حاجة عن كل ساكن، وبيمشي من قدام شقة الدور الرابع وهو بيبص في الأرض.",
     "voice_ar": "صوت واطي وبطيء", "catchphrase_ar": "أنا قلتلكم متقربوش من الدور ده",
     "motif": "door", "tags": ["horror", "witness"]},
    {"id": "nira", "name_ar": "نيرة", "role_ar": "بنت الجيران", "g": "f",
     "desc_ar": "بنت صغيرة بترسم اللي بتحلم بيه، وكل رسمة بتطلع حصلت بعدها بأسبوع.",
     "voice_ar": "صوت هادي وواضح", "catchphrase_ar": "أنا رسمت الحكاية قبل ما تحصل",
     "motif": "eyes", "tags": ["horror", "seer"]},
    {"id": "amina", "name_ar": "الست أمينة", "role_ar": "الجارة القديمة", "g": "f",
     "desc_ar": "عايشة في العمارة من أربعين سنة، بتحكي التحذيرات على شكل أمثال ومحدش بيسمعها.",
     "voice_ar": "صوت رجّال عالي", "catchphrase_ar": "اللي بيسمع الكلام بيعيش",
     "motif": "moon", "tags": ["horror", "warning"]},
    {"id": "hamada", "name_ar": "حمادة", "role_ar": "صاحبك اللي بيصوّر", "g": "m",
     "desc_ar": "ماسك الكاميرا وبيسجّل كل حاجة، وبيحب يثبت إن مفيش حاجة غريبة بتحصل.",
     "voice_ar": "صوت سريع ومتحمس", "catchphrase_ar": "الكاميرا مش بتكدب",
     "motif": "signal", "tags": ["horror", "camera"]},
    {"id": "ragab", "name_ar": "الشيخ رجب", "role_ar": "إمام الجامع القديم", "g": "m",
     "desc_ar": "عارف حكايات البلد من قبل ما حد يتولد، وبيرفض يتكلم في حاجة معينة.",
     "voice_ar": "صوت وقور", "catchphrase_ar": "الحكاية دي مش للكلام",
     "motif": "pyramids", "tags": ["folklore", "lore"]},
    {"id": "reflection", "name_ar": "اللي في المرايا", "role_ar": "الحاجة اللي بتشوفك", "g": "m",
     "desc_ar": "ملامحها بتتشابه مع اللي بيبص، وعمرها ما بتتكلم، بس بتحرك شفايفها مع كلامك.",
     "voice_ar": "من غير صوت", "catchphrase_ar": "",
     "motif": "eyes", "tags": ["horror", "entity"]},
]

PLACES = [
    {"id": "downtown-building", "name_ar": "عمارة وسط البلد",
     "desc_ar": "عمارة قديمة بأسانسير بيقف بين الدور الرابع والخامس، وعداد الأدوار فيه ناقص.",
     "mood": "horror", "motif": "door"},
    {"id": "flat-4", "name_ar": "شقة الدور الرابع",
     "desc_ar": "شقة مقفولة من سنين، بس النور فيها بيقطع ويقوم لوحده.",
     "mood": "horror", "motif": "door"},
    {"id": "basement", "name_ar": "بدروم العمارة",
     "desc_ar": "بدروم فيه صناديق قديمة ودفتر أسماء مكتوب بإيد مختلفة.",
     "mood": "mystery", "motif": "signal"},
    {"id": "roof", "name_ar": "سطح العمارة",
     "desc_ar": "سطح بيبص على الشارع كله، وفيه أوضة صغيرة محدش عارف بابها بيروح فين.",
     "mood": "horror", "motif": "moon"},
    {"id": "old-mosque", "name_ar": "الجامع القديم",
     "desc_ar": "جامع صغير في آخر الشارع، مكتوب على حيطانه تواريخ مش من التقويم.",
     "mood": "cinematic", "motif": "pyramids"},
    {"id": "saidi-house", "name_ar": "بيت الصعيد",
     "desc_ar": "بيت كبير على حافة الأرض الزراعية، الباب الخلفي بيفتح على أرض فاضية.",
     "mood": "horror", "motif": "moon"},
    {"id": "closed-school", "name_ar": "المدرسة المقفولة",
     "desc_ar": "مدرسة اتقفلت من عشرين سنة، وفصل ٣/ج لسه فيه طباشير على السبورة.",
     "mood": "mystery", "motif": "signal"},
]

NARRATOR = {
    "id": "zeus",
    "name_ar": "زيوس",
    "persona_ar": "راوي بيحكي كأنه عاش الحكاية، بيهدي صوته في أول سطر وبيسرّعه عند القلب.",
    "catchphrase_ar": "والحكاية لسه مخلصتش",
    "signoff_ar": "لو سمعت حاجة زي دي... اكتبلي في كومنت",
    "openers_ar": ["اسمعني كويس", "أنا مش هطول عليك", "الحكاية دي مش زي اللي قبلها"],
}

# A series locks its look: every part renders with these values, so part 9
# still looks like part 1.
STYLE_LOCKS = {
    "noir-night": {"grade": "horror", "caption_style": "ghost", "grain": 12,
                   "flicker": True, "transition": "fade",
                   "palette": ["#0b0b10", "#1c1c26", "#c9a227"], "motif_cycle": ["door", "moon", "eyes"]},
    "red-eye-doc": {"grade": "film", "caption_style": "cinematic", "grain": 9,
                    "flicker": False, "transition": "fade",
                    "palette": ["#0d0d0d", "#2a0b0b", "#d32f2f"], "motif_cycle": ["eyes", "signal"]},
    "cctv-grain": {"grade": "punchy", "caption_style": "vhs", "grain": 16,
                   "flicker": True, "transition": "cut",
                   "palette": ["#101010", "#2f3a2f", "#9ccc65"], "motif_cycle": ["signal", "door"]},
    "glitch-found": {"grade": "neon", "caption_style": "glitch", "grain": 14,
                     "flicker": True, "transition": "cut",
                     "palette": ["#05060a", "#101a2b", "#00e5ff"], "motif_cycle": ["signal", "eyes"]},
    "gold-film": {"grade": "golden", "caption_style": "motivation", "grain": 6,
                  "flicker": False, "transition": "fade",
                  "palette": ["#12100b", "#2b2417", "#ffc107"], "motif_cycle": ["pyramids", "moon"]},
    "clean-punch": {"grade": "punchy", "caption_style": "facts", "grain": 0,
                    "flicker": False, "transition": "cut",
                    "palette": ["#ffffff", "#111111", "#ff5252"], "motif_cycle": ["signal"]},
}

TIMELINE_STARTER = [
    {"at": "قبل ٢٠ سنة", "event_ar": "شقة الدور الرابع اتقفلت، وآخر ساكن فيها مشي من غير حاجته.",
     "place": "flat-4", "characters": ["saber", "amina"]},
    {"at": "قبل ١٠ سنين", "event_ar": "نيرة رسمت العمارة وفيها أوضة زيادة مش موجودة في الرسم الهندسي.",
     "place": "downtown-building", "characters": ["nira"]},
    {"at": "السنة اللي فاتت", "event_ar": "حمادة صوّر الأسانسير وهو بيقف لوحده بين الدور الرابع والخامس.",
     "place": "downtown-building", "characters": ["hamada"]},
]


def characters(ids=None):
    if not ids:
        return list(CHARACTERS)
    wanted = set(ids)
    return [c for c in CHARACTERS if c["id"] in wanted]


def places(ids=None):
    if not ids:
        return list(PLACES)
    wanted = set(ids)
    return [p for p in PLACES if p["id"] in wanted]


def style_lock(name):
    return dict(STYLE_LOCKS.get(name) or STYLE_LOCKS["noir-night"])


def new_world(series_id, title_ar, style="noir-night", cast=None, place_ids=None, seed=None):
    """A fresh series world: cast, places, timeline, narrator, locked look."""
    rng = random.Random(seed)
    cast = cast or [c["id"] for c in rng.sample(CHARACTERS, 3)]
    place_ids = place_ids or [p["id"] for p in rng.sample(PLACES, 2)]
    return {
        "series_id": series_id,
        "title_ar": title_ar,
        "style": style,
        "style_lock": style_lock(style),
        "cast": cast,
        "places": place_ids,
        "narrator": dict(NARRATOR),
        "timeline": [dict(t) for t in TIMELINE_STARTER
                     if t["place"] in place_ids or not place_ids],
        "parts": [],
    }


def apply_world(script, world):
    """Stamp a script with the series world: motifs, cast, narrator, look.

    Text is not rewritten (the writer owns the words); the world supplies the
    visual motif per scene, the character a scene belongs to, and the voice."""
    if not world:
        return script
    script = dict(script)
    lock = world.get("style_lock") or style_lock(world.get("style"))
    cycle = lock.get("motif_cycle") or ["moon"]
    place = (places(world.get("places")) or [{}])[0]
    cast = characters(world.get("cast"))
    scenes = []
    for i, s in enumerate(script.get("scenes") or []):
        s = dict(s)
        last = i == len(script.get("scenes") or []) - 1
        s.setdefault("motif", (place.get("motif") if (i == 0 or last)
                               else cycle[i % len(cycle)]) or "moon")
        if cast and not s.get("character"):
            s["character"] = cast[i % len(cast)]["id"]
        scenes.append(s)
    script["scenes"] = scenes
    script["series_id"] = world.get("series_id")
    script["world"] = {
        "style": world.get("style"),
        "style_lock": lock,
        "cast": [c["id"] for c in cast],
        "places": [p["id"] for p in places(world.get("places"))],
        "narrator": world.get("narrator") or NARRATOR,
    }
    return script


def record_part(world, script, part_no=None):
    """Append a rendered part to the world timeline (series continuity)."""
    if not world:
        return world
    parts = list(world.get("parts") or [])
    parts.append({
        "n": part_no or (len(parts) + 1),
        "title": script.get("title"),
        "hook": script.get("hook"),
        "question": script.get("question"),
        "lines": [s.get("text") for s in script.get("scenes") or []][:1],
    })
    world = dict(world)
    world["parts"] = parts
    return world


def recap_line(world, part_no):
    """Opening recap for part N, built from what the world remembers."""
    if not world or part_no <= 1 or not world.get("parts"):
        return None
    prev = [p for p in world["parts"] if p.get("n") == part_no - 1]
    if not prev:
        return None
    p = prev[0]
    return "الحلقة اللي فاتت وقفنا عند: %s" % (p.get("question") or p.get("hook") or "اللي فات")


# ------------------------------------------------------------------ persistence
def load_store(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_store(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return path


def catalogue():
    """Everything the app's world browser shows."""
    return {
        "characters": list(CHARACTERS),
        "places": list(PLACES),
        "narrator": dict(NARRATOR),
        "styles": [{"id": k, **v} for k, v in STYLE_LOCKS.items()],
        "timeline": [dict(t) for t in TIMELINE_STARTER],
    }
