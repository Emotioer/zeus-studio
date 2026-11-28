# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""مدقّق السكريبت: the script validator.

It answers one question before anything renders: does this script hold the
shape its template promises, and will it sound right? It rejects the two bugs
that shipped before (a repeated line, a hook buried at the end) and the pacing
walls (too short to hold, too long for a reel).

Usage:
    from . import validator
    report = validator.validate(script, template_id="horror-tale")
    if not report["ok"]:
        raise ValueError(report["summary_ar"])
"""
import difflib
import re

from . import scripting

AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
PUNCT = re.compile(r"[^\w\u0600-\u06FF ]+", re.UNICODE)

RESOLUTION_WORDS = ("وعشت", "خلاص", "النهاية السعيدة", "اتحلت", "انتهت القصة")


def _norm(text):
    t = AR_DIACRITICS.sub("", text or "")
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    t = PUNCT.sub(" ", t)
    return " ".join(t.split()).lower()


def words(text):
    return [w for w in _norm(text).split() if w]


def count_words(script):
    return sum(len(words(s.get("text", ""))) for s in script.get("scenes") or [])


def spoken_text(script):
    return " ".join(s.get("text", "") for s in script.get("scenes") or [])


def estimate_seconds(script, durations=None):
    """Runtime estimate. Real narration durations win when the caller has them."""
    scenes = script.get("scenes") or []
    if durations:
        return round(sum(float(d) for d in durations) + scripting.LINE_PAUSE * len(scenes), 2)
    n = count_words(script)
    return round(n / scripting.WORDS_PER_SECOND + scripting.LINE_PAUSE * len(scenes), 2)


def duplicate_lines(script, threshold=0.85):
    """Pairs of lines that are the same or near enough to hear as a repeat."""
    lines = [s.get("text", "") for s in script.get("scenes") or []]
    hits = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            a, b = _norm(lines[i]), _norm(lines[j])
            if not a or not b:
                continue
            if a == b:
                hits.append((i, j, 1.0))
                continue
            ratio = difflib.SequenceMatcher(None, a, b).ratio()
            if ratio >= threshold:
                hits.append((i, j, round(ratio, 3)))
    return hits


def hook_position(script):
    """Where the hook lands, in spoken words from the start. None when unspoken."""
    hook = words(script.get("hook") or "")
    if not hook:
        return None
    spoken = words(spoken_text(script))
    n = len(hook)
    for start in range(0, max(1, scripting.HOOK_WORDS - n + 1)):
        if spoken[start:start + n] == hook:
            return start
    # fall back to anywhere in the script, so the message can say how far off it is
    for start in range(len(spoken) - n + 1):
        if spoken[start:start + n] == hook:
            return start
    return -1


def _issue(code, severity, message_ar, fix_ar=None):
    out = {"code": code, "severity": severity, "message_ar": message_ar}
    if fix_ar:
        out["fix_ar"] = fix_ar
    return out


def validate(script, template_id=None, durations=None):
    """Returns {ok, issues[], stats{}}. severity: error blocks the render."""
    script = script or {}
    tpl_id = template_id or script.get("template")
    tpl = scripting.get(tpl_id) if tpl_id else None
    issues = []

    scenes = script.get("scenes") or []
    if not scenes:
        issues.append(_issue("no_scenes", "error", "مفيش سطور في السكريبت.",
                             "اكتب سطر واحد على الأقل لكل بيت في القالب."))
        return _report(tpl, issues, script, durations)

    empty = [i + 1 for i, s in enumerate(scenes) if not (s.get("text") or "").strip()]
    if empty:
        issues.append(_issue("empty_lines", "error",
                             "سطور فاضية: %s." % ", ".join(map(str, empty)),
                             "املأ السطور دي أو امسحها."))

    if tpl is None:
        issues.append(_issue("unknown_template", "error",
                             "القالب «%s» مش موجود." % (tpl_id or "بدون"),
                             "اختار قالب من السبعة: %s." %
                             ", ".join(t["name_ar"] for t in scripting.TEMPLATES)))

    # ---- repeated / near-duplicate lines (the shipped bug)
    dups = duplicate_lines(script)
    for i, j, ratio in dups:
        issues.append(_issue(
            "duplicate_line", "error",
            "السطر %d والسطر %d متكررين (تشابه %.0f%%)." % (i + 1, j + 1, ratio * 100),
            "غيّر واحد منهم؛ السطر المكرر بيحرق المشاهدة."))

    # ---- word count and runtime
    n_words = count_words(script)
    if n_words < scripting.MIN_WORDS:
        issues.append(_issue("too_few_words", "error",
                             "السكريبت %d كلمة بس (المطلوب %d-%d)." %
                             (n_words, scripting.MIN_WORDS, scripting.MAX_WORDS),
                             "زوّد تفصيلة أو دليل في بيت من البيوت."))
    elif n_words > scripting.MAX_WORDS:
        issues.append(_issue("too_many_words", "error",
                             "السكريبت %d كلمة (الحد %d)." % (n_words, scripting.MAX_WORDS),
                             "اقصر السطور؛ الريل الطويل بيخسر المشاهد."))

    secs = estimate_seconds(script, durations)
    if secs < scripting.MIN_SECONDS:
        issues.append(_issue("too_short", "error",
                             "الطول المتوقع %.0f ثانية (المطلوب %d-%d)." %
                             (secs, int(scripting.MIN_SECONDS), int(scripting.MAX_SECONDS)),
                             "زوّد سطر أو اطول الجمل."))
    elif secs > scripting.MAX_SECONDS:
        issues.append(_issue("too_long", "error",
                             "الطول المتوقع %.0f ثانية (الحد %d)." %
                             (secs, int(scripting.MAX_SECONDS)),
                             "اقصر السطور أو شيل بيت كامل."))

    # ---- hook in the first 8 spoken words
    if not (script.get("hook") or "").strip():
        issues.append(_issue("no_hook", "error", "مفيش هوك في السكريبت.",
                             "الهوك لازم يتقال في أول %d كلمات." % scripting.HOOK_WORDS))
    else:
        pos = hook_position(script)
        if pos == -1:
            issues.append(_issue("hook_unspoken", "error",
                                 "الهوك مكتوب بس مش بيتقال في أي سطر.",
                                 "ابدأ السكريبت بالهوك حرفيًا في أول سطر."))
        elif pos > scripting.HOOK_WORDS - 1:
            issues.append(_issue("hook_late", "error",
                                 "الهوك بيبدأ عند الكلمة %d (المطلوب جوه أول %d)." %
                                 (pos + 1, scripting.HOOK_WORDS),
                                 "انقل الهوك لأول سطر."))

    # ---- template shape
    if tpl:
        lo, hi = scripting.line_budget(tpl)
        if len(scenes) < lo or len(scenes) > hi:
            issues.append(_issue(
                "shape_lines", "error",
                "قالب «%s» بياخد %d-%d سطر، والسكريبت فيه %d." %
                (tpl["name_ar"], lo, hi, len(scenes)),
                "وزّع السطور على البيوت: %s." %
                " ← ".join(b["label_ar"] for b in tpl["beats"])))
        else:
            order = [b["id"] for b in tpl["beats"]]
            by_id = {b["id"]: b for b in tpl["beats"]}
            tagged = [s.get("beat") for s in scenes if s.get("beat")]
            if tagged:
                idxs = [order.index(b) if b in order else -1 for b in tagged]
                if any(i < 0 for i in idxs):
                    issues.append(_issue("beat_unknown", "error",
                                         "في سطر معلّم ببيت مش موجود في القالب.",
                                         "استخدم بيوت القالب بس."))
                elif idxs != sorted(idxs):
                    issues.append(_issue(
                        "beat_order", "error",
                        "ترتيب البيوت مقلوب: %s." % " <- ".join(
                            by_id[b]["label_ar"] for b in tagged if b in by_id),
                        "رتّب السطور حسب ترتيب بيوت القالب."))
                counts = {}
                for b in tagged:
                    counts[b] = counts.get(b, 0) + 1
                for bid, n in counts.items():
                    b = by_id.get(bid)
                    if b and (n < b["min_lines"] or n > b["max_lines"]):
                        issues.append(_issue(
                            "beat_lines", "warning",
                            "بيت «%s» فيه %d سطر، والقالب عايز %d-%d." %
                            (b["label_ar"], n, b["min_lines"], b["max_lines"])))
            plan = scripting.beat_plan(tpl, len(scenes))
            for idx, scene in enumerate(scenes):
                beat_id = scene.get("beat") or (plan[idx] if idx < len(plan) else None)
                beat = by_id.get(beat_id)
                if not beat:
                    continue
                wc = len(words(scene.get("text", "")))
                wlo, whi = beat["words"]
                if wc and (wc < wlo or wc > whi):
                    issues.append(_issue(
                        "beat_words", "warning",
                        "السطر %d (%s) فيه %d كلمة، والقالب عايز %d-%d." %
                        (idx + 1, beat["label_ar"], wc, wlo, whi),
                        "عدّل طول السطر عشان الإيقاع يفضل مظبوط."))

        # ---- ending must stay open on open-loop templates
        last = _norm((scenes[-1].get("text") or ""))
        if tpl["ending"] == "open-loop":
            if not last.rstrip().endswith(("؟", "?", "...", "…")) and \
                    not any(w in last for w in ("؟", "مش عارف", "لسه", "محدش")):
                issues.append(_issue(
                    "ending_closed", "warning",
                    "النهاية مقفولة؛ القالب بيحب نهاية مفتوحة تسيب سؤال.",
                    "اقفل بسؤال أو بجملة ناقصة."))
            if any(w in last for w in RESOLUTION_WORDS):
                issues.append(_issue(
                    "ending_resolved", "error",
                    "النهاية بتحل الحكاية، والقالب عايزها مفتوحة.",
                    "شيل جملة الحل وسيب المشاهد معلّق."))
        if tpl["ending"] == "cliffhanger" and not (script.get("question") or "").strip():
            issues.append(_issue("no_question", "warning",
                                 "قالب المسلسل محتاج سؤال تشويق.",
                                 "اكتب سؤال الحلقة الجاية."))

    return _report(tpl, issues, script, durations)


def _report(tpl, issues, script, durations=None):
    errors = [i for i in issues if i["severity"] == "error"]
    warnings = [i for i in issues if i["severity"] == "warning"]
    stats = {
        "lines": len(script.get("scenes") or []),
        "words": count_words(script),
        "seconds": estimate_seconds(script, durations),
        "hook_word_index": hook_position(script),
        "template": (tpl or {}).get("id"),
    }
    report = {
        "ok": not errors,
        "template": (tpl or {}).get("id"),
        "template_ar": (tpl or {}).get("name_ar"),
        "issues": issues,
        "errors": len(errors),
        "warnings": len(warnings),
        "stats": stats,
    }
    if errors:
        report["summary_ar"] = "السكريبت مش جاهز: " + " / ".join(i["message_ar"] for i in errors[:3])
    else:
        report["summary_ar"] = "السكريبت جاهز للرندر (%d كلمة، ~%d ثانية)." % (
            stats["words"], int(stats["seconds"]))
        if warnings:
            report["summary_ar"] += " ملاحظات: " + " / ".join(i["message_ar"] for i in warnings[:2])
    return report


def assert_valid(script, template_id=None, durations=None):
    """Raise ValueError(summary_ar) unless the script passes."""
    report = validate(script, template_id, durations)
    if not report["ok"]:
        raise ValueError(report["summary_ar"])
    return report
