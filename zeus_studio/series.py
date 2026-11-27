# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Series mode (وضع المسلسل): long story -> numbered parts, each with a recap
opening and a cliffhanger ending. Emits script dicts ready for the pipeline."""
from . import cliffhangers, hooks, metadata

def split_story(text, per_part=4):
    """Split into sentence-level parts of ~per_part sentences."""
    import re
    sents = [s.strip() for s in re.split(r"[.\n؟!]+", text) if len(s.strip()) > 3]
    return [sents[i:i + per_part] for i in range(0, len(sents), per_part)]

def build_parts(text, per_part=4, mood="horror"):
    """Returns [script dicts] with intro 'الحلقة N' and a cliffhanger each."""
    parts = split_story(text, per_part=per_part)
    scripts, prev_q = [], None
    for i, sents in enumerate(parts, 1):
        lines = []
        if i > 1:
            lines.append("الحلقة %d. اللي فات: %s." % (i, sents[0][:60]))
        else:
            lines.append("الحلقة الأولى.")
        lines += [s + "." for s in sents]
        q = cliffhangers.pick(mood, seed=i * 13, exclude=prev_q)
        prev_q = q
        scripts.append({
            "title": "حكاية - الحلقة %d" % i,
            "scenes": [{"text": l} for l in lines],
            "question": q if i < len(parts) else "النهاية... قدامك",
            "hook": hooks.generate_hook(" ".join(sents), seed=i * 7),
            "episode": i,
        })
    return scripts

def part_metadata(script):
    return metadata.generate(
        " ".join(s["text"] for s in script["scenes"]),
        hook=script.get("hook"), question=script.get("question"),
        part=script.get("episode"))
