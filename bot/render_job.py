# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""The blocking render path, isolated so the async layer can run it in an executor.
topic -> generated story -> lightweight reel + metadata."""
import hashlib
import os

from zeus_studio import director, formats, metadata, pipeline, stories

def build_reel_for_topic(topic, workdir, out_path, preset="ultrafast", crf=26,
                         max_scenes=5):
    """Returns dict: out, size_mb, title, hashtags, hook, question."""
    topic = topic.strip()
    seed = int(hashlib.md5(topic.encode()).hexdigest(), 16) % (10 ** 9)
    script = stories.generate(seed=seed)
    # weave the user's topic into the template: it becomes the setting
    script["scenes"][0]["text"] = "\u0641\u064a %s." % topic
    script["title"] = "\u062d\u0643\u0627\u064a\u0629 %s" % topic
    script["scenes"] = script["scenes"][:max_scenes]
    cfg = dict(director.DEFAULT_CONFIG)
    cfg.update(formats.FORMATS["storytime"])
    cfg.update({
        "fps": 24, "crf": crf, "preset": preset, "video_bitrate": None,
        "audio_bitrate": "96k", "target_size_mb": 16, "max_mb": 15.5,
        "max_duration_s": 59, "hook_auto": True,
        # low-memory path for small instances: one encode per scene, hard cuts
        "transition": "cut", "per_scene_render": True,
        # his call (22:47): 480p vertical + everything tuned for speed
        "width": 480, "height": 854,
    })
    import sys
    print("JOB: render start for topic=%r" % topic, file=sys.stderr, flush=True)
    res = pipeline.build_from_script(script, cfg, workdir, out_path)
    print("JOB: render done -> %s" % res["out"], file=sys.stderr, flush=True)
    meta = metadata.generate(
        " ".join(s["text"] for s in script["scenes"]),
        hook=script.get("hook"), question=script.get("question"))
    return {"out": res["out"], "size_mb": res["size_mb"],
            "duration": res["duration"], "title": meta["title"],
            "hashtags": meta["hashtags"], "hook": script.get("hook"),
            "question": script.get("question")}
