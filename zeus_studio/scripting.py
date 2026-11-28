# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""قالب الحكاية: the 7 story templates of the studio.

Every template owns a *shape*: which beats a script must have, in what order,
how many lines each beat may take, and how the reel ends. The validator
(zeus_studio.validator) enforces the shape; the pipeline renders only scripts
that pass, so a template is a promise the app can rely on.

Numbers are measured on the delivered reels: Egyptian Arabic narration runs at
~2.2 spoken words per second, plus ~0.35s of air per line.
"""

MIN_WORDS, MAX_WORDS = 110, 150
MIN_SECONDS, MAX_SECONDS = 45.0, 90.0
WORDS_PER_SECOND = 2.2
LINE_PAUSE = 0.35
HOOK_WORDS = 8

# Each beat: id, Arabic label (shown in the app), line range, word range per line.
TEMPLATES = [
    {
        "id": "horror-tale",
        "name_ar": "حكاية رعب",
        "tagline_ar": "خوف من أول تلات ثواني",
        "format": "horror-karaoke",
        "visual_style": "noir-night",
        "sound_kit": "horror-core",
        "ending": "open-loop",
        "beats": [
            {"id": "hook", "label_ar": "الهوك", "min_lines": 1, "max_lines": 1, "words": [8, 18]},
            {"id": "setup", "label_ar": "المكان والزمان", "min_lines": 1, "max_lines": 2, "words": [12, 30]},
            {"id": "escalation", "label_ar": "أول حاجة غريبة", "min_lines": 1, "max_lines": 2, "words": [12, 30]},
            {"id": "proof", "label_ar": "الدليل", "min_lines": 1, "max_lines": 2, "words": [12, 30]},
            {"id": "turn", "label_ar": "القلب", "min_lines": 1, "max_lines": 1, "words": [10, 26]},
            {"id": "ending", "label_ar": "النهاية المفتوحة", "min_lines": 1, "max_lines": 1, "words": [8, 24]},
        ],
    },
    {
        "id": "series-part",
        "name_ar": "جزء من مسلسل",
        "tagline_ar": "حلقة برقمها وتلخيصها وهوك في الآخر",
        "format": "storytime",
        "visual_style": "cctv-grain",
        "sound_kit": "series-core",
        "ending": "cliffhanger",
        # no spoken recap beat: "اللي فات" is a written card so the first two
        # seconds stay the hook (his call, 07:40)
        "beats": [
            {"id": "hook", "label_ar": "هوك الحلقة", "min_lines": 1, "max_lines": 1, "words": [8, 18]},
            {"id": "body", "label_ar": "الحدث", "min_lines": 2, "max_lines": 5, "words": [10, 28]},
            {"id": "turn", "label_ar": "القلب", "min_lines": 1, "max_lines": 1, "words": [10, 26]},
            {"id": "cliff", "label_ar": "التشويق", "min_lines": 1, "max_lines": 1, "words": [6, 18]},
        ],
    },
    {
        "id": "shock-fact",
        "name_ar": "معلومة صادمة",
        "tagline_ar": "ادعاء قوي وتلات أدلة وضربة في الآخر",
        "format": "quick-fact",
        "visual_style": "clean-punch",
        "sound_kit": "facts-core",
        "ending": "punch",
        "beats": [
            {"id": "claim", "label_ar": "الادعاء", "min_lines": 1, "max_lines": 1, "words": [8, 18]},
            {"id": "facts", "label_ar": "الأدلة", "min_lines": 2, "max_lines": 4, "words": [10, 26]},
            {"id": "twist", "label_ar": "الضربة", "min_lines": 1, "max_lines": 1, "words": [8, 22]},
            {"id": "close", "label_ar": "القفلة", "min_lines": 1, "max_lines": 1, "words": [6, 16]},
        ],
    },
    {
        "id": "before-after",
        "name_ar": "قبل وبعد",
        "tagline_ar": "حالتين وبينهم تحوّل",
        "format": "motivation",
        "visual_style": "gold-film",
        "sound_kit": "motivation-core",
        "ending": "lesson",
        "beats": [
            {"id": "before", "label_ar": "قبل", "min_lines": 1, "max_lines": 2, "words": [10, 26]},
            {"id": "bridge", "label_ar": "التحوّل", "min_lines": 1, "max_lines": 2, "words": [10, 26]},
            {"id": "after", "label_ar": "بعد", "min_lines": 1, "max_lines": 2, "words": [10, 26]},
            {"id": "lesson", "label_ar": "الدرس", "min_lines": 1, "max_lines": 1, "words": [8, 20]},
        ],
    },
    {
        "id": "mini-investigation",
        "name_ar": "تحقيق سريع",
        "tagline_ar": "سؤال وتلات خيوط وكشف",
        "format": "doc-cinematic",
        "visual_style": "red-eye-doc",
        "sound_kit": "investigation-core",
        "ending": "reveal",
        "beats": [
            {"id": "question", "label_ar": "السؤال", "min_lines": 1, "max_lines": 1, "words": [8, 18]},
            {"id": "clues", "label_ar": "الخيوط", "min_lines": 2, "max_lines": 4, "words": [10, 28]},
            {"id": "reveal", "label_ar": "الكشف", "min_lines": 1, "max_lines": 1, "words": [10, 24]},
            {"id": "open", "label_ar": "السؤال المفتوح", "min_lines": 1, "max_lines": 1, "words": [6, 18]},
        ],
    },
    {
        "id": "folklore",
        "name_ar": "أسطورة شعبية",
        "tagline_ar": "مكان وقاعدة وكسر القاعدة",
        "format": "horror-karaoke",
        "visual_style": "cctv-grain",
        "sound_kit": "folklore-core",
        "ending": "warning",
        "beats": [
            {"id": "place", "label_ar": "المكان", "min_lines": 1, "max_lines": 1, "words": [8, 20]},
            {"id": "rule", "label_ar": "القاعدة", "min_lines": 1, "max_lines": 1, "words": [8, 22]},
            {"id": "broken", "label_ar": "الكسر", "min_lines": 1, "max_lines": 3, "words": [10, 28]},
            {"id": "consequence", "label_ar": "العاقبة", "min_lines": 1, "max_lines": 3, "words": [10, 26]},
            {"id": "warning", "label_ar": "التحذير", "min_lines": 1, "max_lines": 1, "words": [6, 18]},
        ],
    },
    {
        "id": "last-message",
        "name_ar": "آخر رسالة",
        "tagline_ar": "كلام مباشر ودليل وتحذير",
        "format": "storytime",
        "visual_style": "glitch-found",
        "sound_kit": "found-core",
        "ending": "open-loop",
        "beats": [
            {"id": "address", "label_ar": "الكلام المباشر", "min_lines": 1, "max_lines": 1, "words": [8, 18]},
            {"id": "message", "label_ar": "الرسالة", "min_lines": 1, "max_lines": 3, "words": [10, 28]},
            {"id": "evidence", "label_ar": "الدليل", "min_lines": 1, "max_lines": 3, "words": [10, 28]},
            {"id": "warning", "label_ar": "التحذير", "min_lines": 1, "max_lines": 1, "words": [8, 20]},
            {"id": "open", "label_ar": "الحلقة المفتوحة", "min_lines": 1, "max_lines": 1, "words": [6, 18]},
        ],
    },
]

BY_ID = {t["id"]: t for t in TEMPLATES}

# Which beat carries the hook, per template.
HOOK_BEAT = {"series-part": "hook"}


def get(template_id):
    return BY_ID.get((template_id or "").strip())


def list_templates():
    """App-ready list: no internal keys, Arabic labels kept."""
    return [{
        "id": t["id"], "name_ar": t["name_ar"], "tagline_ar": t["tagline_ar"],
        "format": t["format"], "visual_style": t["visual_style"],
        "sound_kit": t["sound_kit"], "ending": t["ending"],
        "beats": [{"id": b["id"], "label_ar": b["label_ar"],
                   "min_lines": b["min_lines"], "max_lines": b["max_lines"],
                   "words": b["words"]} for b in t["beats"]],
        "shape_ar": shape_hint_ar(t),
    } for t in TEMPLATES]


def shape_hint_ar(tpl):
    """One Arabic line the app can show under the template name."""
    lo = sum(b["min_lines"] for b in tpl["beats"])
    hi = sum(b["max_lines"] for b in tpl["beats"])
    return "%d-%d سطر، %d-%d كلمة، %d-%d ثانية" % (
        lo, hi, MIN_WORDS, MAX_WORDS, int(MIN_SECONDS), int(MAX_SECONDS))


def line_budget(tpl):
    """(min_lines, max_lines) for a template."""
    return (sum(b["min_lines"] for b in tpl["beats"]),
            sum(b["max_lines"] for b in tpl["beats"]))


def beat_plan(tpl, n_lines):
    """Map scene index -> beat id, filling each beat's minimum first."""
    plan = []
    for b in tpl["beats"]:
        plan += [b["id"]] * b["min_lines"]
    extra = max(0, n_lines - len(plan))
    i = 0
    while extra > 0 and plan:
        b = tpl["beats"][i % len(tpl["beats"])]
        if plan.count(b["id"]) < b["max_lines"]:
            plan.append(b["id"])
            extra -= 1
        i += 1
        if i > 200:
            break
    return plan[:n_lines] if n_lines else plan


def attach(script, template_id):
    """Stamp the template on a script dict (idempotent)."""
    tpl = get(template_id)
    if not tpl:
        return script
    script = dict(script)
    script["template"] = tpl["id"]
    script.setdefault("format", tpl["format"])
    return script


def empty_script(template_id):
    """Skeleton the app can fill: one empty line per required beat."""
    tpl = get(template_id)
    if not tpl:
        return None
    scenes = []
    for b in tpl["beats"]:
        for _ in range(b["min_lines"]):
            scenes.append({"text": "", "beat": b["id"]})
    return {"title": "", "template": tpl["id"], "format": tpl["format"],
            "hook": "", "question": "", "scenes": scenes}
