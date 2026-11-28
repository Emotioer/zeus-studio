# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""مدير المسلسلات: the series manager.

A series is a machine that runs every day without him: parts numbered in
order, a playlist that keeps them together, a teaser for the next part, a
comment-bait question, and a posting slot that repeats.
"""
import datetime

from . import scripting, storycraft, validator, world as worldmod

AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
DEFAULT_SLOT = "21:30"          # Cairo evening slot he publishes in
DEFAULT_TZ = "Africa/Cairo"


def ar_num(n):
    return str(n).translate(AR_DIGITS)


def part_title(world, n):
    base = (world or {}).get("title_ar") or "مسلسل"
    return "%s — الحلقة %s" % (base, ar_num(n))


def next_part_no(world):
    parts = (world or {}).get("parts") or []
    return max([p.get("n") or 0 for p in parts] + [0]) + 1


def playlist(world):
    """Parts in order, ready for the app's series view."""
    parts = sorted((world or {}).get("parts") or [], key=lambda p: p.get("n") or 0)
    return [{"n": p.get("n"), "title": p.get("title"),
             "label_ar": "الحلقة %s" % ar_num(p.get("n") or 0),
             "hook": p.get("hook"), "question": p.get("question")}
            for p in parts]


def teaser(world, part_no=None):
    """A 10-15s teaser for the next part: one line + the open question.

    Deliberately NOT validated against the 45-90s shape: a teaser is short by
    design, and it reuses the part's own hook so the promise matches the reel.
    """
    part_no = part_no or next_part_no(world)
    parts = (world or {}).get("parts") or []
    prev = next((p for p in parts if (p.get("n") or 0) == part_no - 1), None)
    hook = (prev or {}).get("hook") or "الحلقة الجاية... اللي جواه مش زي اللي فات"
    question = (prev or {}).get("question") or "تفتكر اللي حصل ده كان مين؟"
    cast = worldmod.characters((world or {}).get("cast"))[:1]
    who = cast[0]["name_ar"] if cast else "الراوي"
    lines = [
        "%s: %s" % (who, hook),
        "الحلقة %s نزلت... %s" % (ar_num(part_no), question),
    ]
    return {
        "series_id": (world or {}).get("series_id"),
        "part": part_no,
        "title": "%s — تيزر" % ((world or {}).get("title_ar") or "مسلسل"),
        "scenes": [{"text": l, "beat": "hook"} for l in lines],
        "hook": hook,
        "question": question,
        "kind": "teaser",
        "style": (world or {}).get("style"),
    }


def comment_bait(world, part_no=None):
    """One question to pin in the comments, built from the part's own open loop."""
    part_no = part_no or next_part_no(world)
    parts = (world or {}).get("parts") or []
    prev = next((p for p in parts if (p.get("n") or 0) == part_no - 1), None)
    q = (prev or {}).get("question") or "لو حصل معاك اللي حصل في الحلقة دي، هتعمل إيه؟"
    cast = worldmod.characters((world or {}).get("cast"))[:1]
    if cast:
        c = cast[0]
        verb = "كانت عارفة" if c.get("g") == "f" else "كان عارف"
        return "تفتكر %s %s اللي هيحصل؟ اكتب في كومنت" % (c["name_ar"], verb)
    return "تفتكر اللي حصل ده كان مين؟ اكتب في كومنت"


def next_slot(now=None, slot=DEFAULT_SLOT, tz=DEFAULT_TZ):
    """The next daily posting time (local wall clock), as an ISO string."""
    now = now or datetime.datetime.now()
    hh, mm = [int(x) for x in slot.split(":")]
    today = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return (today if today > now else today + datetime.timedelta(days=1)).isoformat()


def series_summary_ar(world):
    parts = (world or {}).get("parts") or []
    return "%s: %d جزء، ستايل %s، النشر اليومي %s" % (
        (world or {}).get("title_ar") or "مسلسل", len(parts),
        (world or {}).get("style") or "-", DEFAULT_SLOT)


def plan_next(world, template_id="series-part", seed=None, now=None):
    """Everything the next part needs: script, teaser, comment bait, slot."""
    n = next_part_no(world)
    script = storycraft.compose(template_id, seed=seed)
    if script is None:
        return None
    script = worldmod.apply_world(script, world)
    script["title"] = part_title(world, n)
    script["episode"] = n
    script["series_id"] = (world or {}).get("series_id")
    recap = worldmod.recap_line(world, n) or script.get("recap_ar")
    if recap:
        script["recap_ar"] = recap          # written card, never spoken
    report = validator.validate(script, template_id)
    return {
        "part": n,
        "script": script,
        "validation": report,
        "teaser": teaser(world, n),
        "comment_bait_ar": comment_bait(world, n),
        "post_at": next_slot(now),
        "summary_ar": series_summary_ar(world),
    }


def commit_part(world, script, part_no=None):
    """Record a rendered part in the world (numbering + playlist)."""
    n = part_no or next_part_no(world)
    w = worldmod.record_part(world, script, n)
    w["last_post_at"] = next_slot()
    return w
