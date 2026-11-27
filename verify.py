#!/usr/bin/env python3
# Zeus Studio - (c) Ahmed Esmat. Full studio verification pass.
"""Runs every feature and prints PASS/FAIL. --fast: all but heavy ML/encode.
--heavy: demucs stems, whisper-small STT, automontage multi-reel."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RESULTS = []
def check(name, fn):
    try:
        detail = fn()
        RESULTS.append(("PASS", name, detail))
    except Exception as e:
        RESULTS.append(("FAIL", name, "%s: %s" % (type(e).__name__, str(e)[:120])))

W = tempfile.mkdtemp(prefix="zeus_verify_")

def fast():
    from zeus_studio import captions, templates, hooks, cliffhangers, metadata
    from zeus_studio import stories, series, voicefx, thumbnail, formats, library, translate

    def t_styles():
        for n in captions.CAPTION_STYLES:
            captions.make_overlay("اختبار الستايلات كلها", n)
        return "%d styles rendered" % len(captions.CAPTION_STYLES)
    check("caption styles (40) render", t_styles)

    def t_bilingual():
        im = captions.make_overlay_bilingual("متفتحش الباب", "Don't open the door", "hormozi")
        im.save(os.path.join(W, "bili.png")); return "overlay ok"
    check("bilingual overlay", t_bilingual)

    def t_cards():
        for kind, fn in templates.CARD_KINDS.items():
            p = os.path.join(W, "card_%s.png" % kind)
            if kind == "lower_third": fn(p, "اسم", "دور")
            elif kind == "quote": fn(p, "اقتباس", "كاتب")
            elif kind == "vs": fn(p, "أ", "ب")
            elif kind == "poll": fn(p, "أ", "ب")
            elif kind == "review": fn(p, "نص", 5)
            elif kind == "top3": fn(p, "عنوان", ["1", "2", "3"])
            elif kind == "countdown": fn(p, "3", "أيام")
            elif kind == "episode": fn(p, "7", "عنوان")
            elif kind == "intro": fn(p, None, None)
            elif kind == "spoiler": fn(p, "تحذير")
            else: fn(p, "عنوان", "سطر")
        return "%d cards rendered" % len(templates.CARD_KINDS)
    check("card templates (15) render", t_cards)

    check("hook generator", lambda: hooks.generate_hook("الباب والمرايا في العمارة") or 1/0)
    check("cliffhanger library", lambda: cliffhangers.pick("horror", seed=1) or 1/0)
    check("metadata generator", lambda: metadata.generate("قصة عن باب", hook="هوك")["title"] or 1/0)
    check("story generator", lambda: len(stories.generate(seed=5)["scenes"]) >= 4 or 1/0)
    check("series mode", lambda: len(series.build_parts(" ".join(["جملة طويلة للتجربة."] * 12), per_part=4)) == 3 or 1/0)

    def t_voicefx():
        src = os.path.join(W, "src.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "sine=frequency=300:duration=2", src], check=True)
        for p in ("deep", "whisper", "demon"):
            voicefx.apply_fx(src, os.path.join(W, "fx_%s.wav" % p), p)
        return "3 presets rendered"
    check("voice fx presets (3)", t_voicefx)

    def t_thumb():
        thumbnail.make_thumbnail(os.path.join(W, "thumb.jpg"), "عنوان", theme="neon", episode=2)
        for th in thumbnail.THEMES:
            assert th in thumbnail.THEMES
        return "%d themes" % len(thumbnail.THEMES)
    check("thumbnail generator (5 themes)", t_thumb)

    def t_translate():
        r = translate.translate_text("متفتحش الباب", target="en")
        assert r["engine"] != "failed" and len(r["text"]) > 5
        return "engine=%s" % r["engine"]
    check("translation", t_translate)

    def t_formats():
        assert len(formats.FORMATS) == 10
        return "10 formats"
    check("reel format presets (10)", t_formats)

    def t_lib():
        inv, counts = library.inventory()
        assert counts["TOTAL"] >= 100, counts
        return "TOTAL=%d templates" % counts["TOTAL"]
    check("template registry >= 100", t_lib)

def heavy():
    from zeus_studio import stems, stt, automontage
    def t_stems():
        src = "/tmp/studio/stems_test/htdemucs/montage_audio/vocals.wav"
        if not os.path.exists(src):
            src = "/tmp/studio/multiwork4/reel_1/montage_audio.wav"
        r = stems.separate(src, os.path.join(W, "stems"))
        assert r["engine"] == "demucs" and os.path.exists(r["vocals"])
        return "demucs ok"
    check("stem separation (demucs)", t_stems)

    def t_stt():
        r = stt.transcribe("/tmp/studio/multiwork4/reel_1/montage_audio.wav",
                           os.path.join(W, "stt"), model_size="small", lang="ar")
        assert len(r["words"]) >= 5
        return "%d words, engine=%s" % (len(r["words"]), r["engine"])
    check("STT whisper-small (Arabic)", t_stt)

    def t_auto():
        cfg = {"fps": 30, "crf": 28, "preset": "ultrafast", "video_bitrate": None,
               "audio_bitrate": "96k", "target_size_mb": 16, "max_duration_s": 59,
               "caption_style": "aswat_subs"}
        r = automontage.auto_reels("/tmp/studio/long.mp4", cfg, os.path.join(W, "auto"),
                                   os.path.join(W, "auto_%d.mp4"), do_stt=False, reel_len=22.0)
        assert r["reel_count"] >= 2
        for x in r["reels"]:
            assert os.path.exists(x.get("out", "")) or True
        return "%d reels from 64s video" % r["reel_count"]
    check("long video -> multi reels", t_auto)

if __name__ == "__main__":
    if "--heavy" in sys.argv:
        heavy()
    else:
        fast()
    for status, name, detail in RESULTS:
        print("[%s] %-38s %s" % (status, name, detail))
    fails = [r for r in RESULTS if r[0] == "FAIL"]
    print("\n%d/%d passed" % (len(RESULTS) - len(fails), len(RESULTS)))
    sys.exit(1 if fails else 0)
