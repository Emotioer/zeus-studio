# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Full auto mode: feed it ANY video -> it cuts a montage and outputs a reel.

Steps: scene-cut detection (ffmpeg scdet) -> audio-energy ranking -> keep the
strongest moments -> concat with transitions -> STT (timed words) -> karaoke
captions with REAL timings -> music bed + keyword SFX -> grade/fx -> mp4.
"""
import json
import os
import re
import subprocess

from . import audio, captions, stt, translate, visuals

def _probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def detect_cuts(src, threshold=0.35):
    """Scene-change timestamps via ffmpeg scdet."""
    r = subprocess.run(
        ["ffmpeg", "-i", src, "-vf", "scdet=threshold=%f,metadata=print:file=-" % threshold,
         "-f", "null", "-"], capture_output=True, text=True)
    cuts = [float(m.group(1)) for m in
            re.finditer(r"pts_time:([0-9.]+).*(?:lavfi\.scdet\.score=([0-9.]+))", r.stderr)]
    return sorted(set(cuts))

def pick_moments(src, total, max_clip=None, seg_len=(1.6, 4.0), cuts=None,
                 keep_ratio=0.55):
    """Smarter picking: scene segments scored by loudness AND liveliness
    (energy variance = speech/action), keep the strongest keep_ratio share."""
    t, env = audio.energy_envelope(src)
    if len(env) == 0:
        return [(0, min(total, 58.0))]
    import numpy as np
    bounds = sorted(set([0.0] + (cuts or []) + [total]))
    bounds = [b for b in bounds if 0 <= b <= total]
    cands = []
    for i in range(len(bounds) - 1):
        a, b = bounds[i], bounds[i + 1]
        if b - a < 1.2:
            continue
        m = (t >= a) & (t < b)
        if not m.any():
            continue
        seg_env = env[m]
        score = float(seg_env.mean()) * (1.0 + float(seg_env.std()))
        cands.append((score, a, b))
    if len(cands) < 3:
        # few/no scene cuts (slideshows, single take): score fixed windows
        cands = []
        win, step = 4.0, 4.0  # non-overlapping: no duplicated footage across reels
        a = 0.0
        while a + 1.2 <= total:
            b = min(a + win, total)
            m = (t >= a) & (t < b)
            if m.any():
                seg_env = env[m]
                score = float(seg_env.mean()) * (1.0 + float(seg_env.std()))
                cands.append((score, a, b))
            a += step
    if not cands:
        return [(0, min(total, 58.0))]
    scores = np.array([c[0] for c in cands])
    floor = np.percentile(scores, 100 * (1 - keep_ratio))
    picked = [(a, min(b, a + seg_len[1])) for s, a, b in cands if s >= floor]
    picked.sort()
    if max_clip:
        out, covered = [], 0.0
        for a, b in picked:
            if covered >= max_clip:
                break
            b = min(b, a + (max_clip - covered))
            out.append((a, b)); covered += b - a
        picked = out
    return picked

def group_reels(moments, reel_len=40.0):
    """Group consecutive picked moments into reels of ~reel_len seconds."""
    reels, cur, acc = [], [], 0.0
    for (a, b) in moments:
        if acc + (b - a) > reel_len and cur:
            reels.append(cur); cur, acc = [], 0.0
        cur.append((a, b)); acc += b - a
    if cur:
        reels.append(cur)
    return reels

def auto_reels(src, cfg, workdir, out_pattern, do_stt=True, translate_to=None,
               music="drone", reel_len=40.0, model_size="small"):
    """Long video -> MULTIPLE reels. out_pattern like 'out/auto_%d.mp4'."""
    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, "auto_src.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-ac", "1",
                    "-ar", "44100", wav], check=True)
    total = _probe_duration(src)
    cuts = detect_cuts(src)
    moments = pick_moments(wav, total, cuts=cuts)
    reels = group_reels(moments, reel_len=reel_len)
    results = []
    for i, group in enumerate(reels, 1):
        out_path = out_pattern % i if "%" in out_pattern else out_pattern
        r = _one_reel(src, wav, group, cfg, workdir + "/reel_%d" % i, out_path,
                      do_stt=do_stt, translate_to=translate_to, music=music,
                      model_size=model_size)
        r["reel"] = i
        results.append(r)
    return {"reels": results, "cuts_found": len(cuts), "reel_count": len(reels)}

def auto_reel(src, cfg, workdir, out_path, do_stt=True, translate_to=None,
              music="drone", model_size="small", moments=None):
    os.makedirs(workdir, exist_ok=True)
    wav = os.path.join(workdir, "auto_src.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-ac", "1",
                        "-ar", "44100", wav], check=True)
    total = _probe_duration(src)
    if moments is None:
        cuts = detect_cuts(src)
        moments = pick_moments(wav, total, max_clip=58.0, cuts=cuts)
    return _one_reel(src, wav, moments, cfg, workdir, out_path, do_stt=do_stt,
                     translate_to=translate_to, music=music, model_size=model_size)

def _one_reel(src, wav, moments, cfg, workdir, out_path, do_stt=True,
              translate_to=None, music="drone", model_size="small"):
    os.makedirs(workdir, exist_ok=True)

    # 1. cut + concat the montage
    seg_files = []
    for i, (a, b) in enumerate(moments):
        seg = os.path.join(workdir, "auto_seg_%03d.mp4" % i)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % a, "-t",
                        "%.3f" % (b - a), "-i", src,
                        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
                        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                        "-r", str(cfg["fps"]), seg], check=True)
        seg_files.append(seg)
    concat = os.path.join(workdir, "concat.txt")
    with open(concat, "w") as f:
        for s in seg_files:
            f.write("file '%s'\n" % s)
    mont = os.path.join(workdir, "montage.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", concat, "-c", "copy", mont], check=True)

    # 2. montage audio from the same moments
    parts = []
    for i, (a, b) in enumerate(moments):
        ap = os.path.join(workdir, "auto_a_%03d.wav" % i)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % a, "-t",
                        "%.3f" % (b - a), "-i", src, "-vn", "-ac", "1", "-ar", "44100", ap],
                       check=True)
        parts.append(ap)
    maudio = os.path.join(workdir, "montage_audio.wav")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for ap in parts:
        cmd += ["-i", ap]
    cmd += ["-filter_complex", "".join("[%d:a]" % i for i in range(len(parts))) +
            "concat=n=%d:v=0:a=1[a]" % len(parts), "-map", "[a]", maudio]
    subprocess.run(cmd, check=True)

    # 3. STT -> timed words -> (optional) translation
    result = {"moments": moments, "montage": mont}
    overlays = []
    if do_stt:
        tr = stt.transcribe(maudio, workdir, model_size=model_size)
        result["stt_engine"] = tr.get("engine")
        words = tr.get("words", [])
        if translate_to:
            segs = translate.translate_segments(tr.get("segments", []), target=translate_to)
            result["translation_engine"] = segs[0]["engine"] if segs else "n/a"
            # caption from translated segments instead
            for k, s in enumerate(segs):
                p = os.path.join(workdir, "auto_ov_%03d.png" % k)
                captions.make_overlay(s["translation"], "aswat_subs").save(p)
                overlays.append((p, s["start"], s["end"]))
        else:
            # karaoke with REAL word timings
            style = cfg["caption_style"]
            for k, w in enumerate(words):
                p = os.path.join(workdir, "auto_ov_%03d.png" % k)
                line = " ".join(x["word"] for x in words[max(0, k-4):k+2])
                captions.make_overlay(line.strip(), style,
                    highlight_idx=min(4, k) if captions.CAPTION_STYLES[style]["anim"] in ("karaoke", "pop") else None).save(p)
                overlays.append((p, w["start"], w["end"]))

    # 4. overlays + grade + fx + music -> final
    cmd = ["ffmpeg", "-y"]
    cmd += ["-i", mont, "-i", maudio]
    for (p, _a, _b) in overlays:
        cmd += ["-i", p]
    fc = []
    last = "[0:v]"
    for k, (p, a, b) in enumerate(overlays):
        fc.append("%s[%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[o%d]" % (last, k + 2, a, b, k))
        last = "[o%d]" % k
    grade = visuals.GRADE_FILTERS.get(cfg.get("grade", "none"), "null")
    mfx = visuals.motion_fx_filters(cfg.get("shake"), cfg.get("grain", 0), cfg.get("flicker"))
    tail = [f for f in (grade, mfx, "format=yuv420p") if f]
    fc.append("%s%s[vout]" % (last, ",".join(tail)))
    if music:
        bed = audio.ensure_library(os.path.join(workdir, "sfx"))[music]
        cmd += ["-stream_loop", "-1", "-i", bed]
        n = len(overlays) + 2
        fc.append("[1:a]volume=0.9[amix1]")
        fc.append("[%d:a]volume=%.2f[amix2]" % (n, cfg.get("music_volume", 0.2)))
        fc.append("[amix1][amix2]amix=inputs=2[aout]")
    else:
        fc.append("[1:a]acopy[aout]")
    mont_dur = _probe_duration(mont)
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", cfg.get("preset", "veryfast"),
            "-crf", str(cfg.get("crf", 22)), "-c:a", "aac", "-b:a", "160k",
            "-t", "%.3f" % mont_dur, out_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("auto final failed:\n" + r.stderr[-2000:])
    result["out"] = out_path
    result["size_mb"] = round(os.path.getsize(out_path) / 1e6, 2)
    return result
