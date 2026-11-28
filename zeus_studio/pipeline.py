# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""The pipeline: script -> reel, or raw video -> edited reel.

Two passes: (1) visual chain (scenes, Ken Burns, transitions, caption overlays,
watermark, grade, motion fx) -> temp video; (2) audio build (narration, music
bed, keyword SFX, cliffhanger heartbeat) -> mux + loudness. Final: 1080x1920
H.264 mp4 under the size cap, then HookMeter scores the opening.
"""
import json
import math
import os
import subprocess

from . import audio, captions, cliffhangers, director, hooks, signature, tts, visuals

W, H = 1080, 1920

def _sfx_cache_dir():
    """One SFX library per process, not per render.

    Synthesizing the 30s drone from scratch inside every render's workdir cost
    minutes on a free-tier CPU (a 900-tap convolve over 1.3M samples); the
    sounds never change between renders, so build them once and reuse."""
    import tempfile
    d = os.path.join(tempfile.gettempdir(), "zeus_sfx")
    os.makedirs(d, exist_ok=True)
    return d


def _run(cmd, label):
    import sys
    print("STAGE: %s" % label, file=sys.stderr, flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("%s failed:\n%s" % (label, r.stderr[-2500:]))
    return r


def _mem(label):
    """Log python VmRSS at a pipeline stage (free-tier OOM forensics)."""
    import sys
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS"):
                    print("STAGE: %s (python rss %s)" % (label, line.split()[1] + " kB"),
                          file=sys.stderr, flush=True)
                    return
    except Exception:
        pass
    print("STAGE: %s" % label, file=sys.stderr, flush=True)

# --------------------------------------------------------------------------- scenes
def plan_scenes(script):
    """script: dict {scenes:[{text, motif?, caption?, caption_en?, kenburns?}],
    question?, title?}. Fills defaults."""
    motifs = ["moon", "door", "signal", "eyes", "pyramids"]
    out = []
    for i, s in enumerate(script["scenes"]):
        out.append({
            "text": s["text"],
            "caption": s.get("caption") or s["text"],
            "caption_en": s.get("caption_en"),
            "motif": s.get("motif", motifs[i % len(motifs)]),
            "kenburns": s.get("kenburns"),
            "mood": s.get("mood"),
        })
    return out

def _narrate(scenes, cfg, workdir):
    """TTS every scene. Returns (per-scene audio path, raw durations).

    cfg["narration_override"] may map scene index -> pre-made audio file
    (the native-voice relay); those scenes skip TTS entirely."""
    override = cfg.get("narration_override") or {}
    paths, durs = [], []
    engine = "edge-tts"
    for i, s in enumerate(scenes):
        if i in override and os.path.exists(override[i]):
            got = override[i]
            engine = "native-relay"
        else:
            p = os.path.join(workdir, "vo_%02d.wav" % i)
            got, engine = tts.speak(s["text"], p, lang="ar",
                                    edge_voice=cfg.get("tts_voice"))
        if cfg.get("voicefx"):
            from . import voicefx
            fx = os.path.join(workdir, "vo_fx_%02d.wav" % i)
            got = voicefx.apply_fx(got, fx, cfg["voicefx"])
        d = max(1.4, audio.duration(got) + 0.35)
        paths.append(got); durs.append(round(d, 3))
    return paths, durs, engine

def _scene_starts(durs, td):
    starts, acc = [], 0.0
    for i, d in enumerate(durs):
        starts.append(round(acc, 3))
        acc += d - (td if i < len(durs) - 1 else 0)
    return starts, round(acc, 3)

def _render_scenes(scenes, durs, cfg, workdir):
    clips = []
    # stills only need the zoompan prescale size (~1.35x output): the old
    # hardcoded 1620x2880 made 7x the pixels, and the per-pixel python loop +
    # full-res blurs pegged the 0.15-CPU free instance until Render restarted
    # it for failed health checks. (c) Ahmed Esmat
    sw = int(cfg.get("width", 1080) * 1.35) & ~1
    sh = int(cfg.get("height", 1920) * 1.35) & ~1
    for i, (s, d) in enumerate(zip(scenes, durs)):
        img = os.path.join(workdir, "scene_%02d.jpg" % i)
        visuals.make_scene_image(img, W=sw, H=sh,
                                 mood=s.get("mood") or cfg.get("mood") or "horror",
                                 motif=s["motif"], seed=i * 7 + 1)
        clips.append((img, d))
    return clips

def _word_windows(scene, start, dur, cfg):
    """Caption overlay windows: [(text, style, highlight_idx, t0, t1)]."""
    text = scene["caption_en"] if (cfg.get("caption_lang") == "en" and scene.get("caption_en")) else scene["caption"]
    style = cfg["caption_style"]
    words = text.split()
    lead = 0.12
    span = max(0.4, dur - 0.35)
    weights = [max(2, len(w)) for w in words]
    total = sum(weights)
    out, acc = [], start + lead
    for j, w in enumerate(words):
        step = span * weights[j] / total
        out.append((text, style, j if captions.CAPTION_STYLES[style]["anim"] in ("karaoke", "pop") else None,
                    round(acc, 3), round(acc + step, 3)))
        acc += step
    return out

def _build_overlays(scenes, starts, durs, cfg, workdir):
    overlays = []
    ens = [None] * len(scenes)
    if cfg.get("captions_on", True) and cfg.get("bilingual"):
        from . import translate as _tr
        ens = [_tr.translate_text(s["caption"], target="en")["text"] for s in scenes]
    if cfg.get("captions_on", True):
        n = 0
        for si, (s, st, d) in enumerate(zip(scenes, starts, durs)):
            for (text, style, hi, t0, t1) in _word_windows(s, st, d, cfg):
                p = os.path.join(workdir, "ov_%03d.png" % n)
                if ens[si]:
                    captions.make_overlay_bilingual(text, ens[si], style,
                                                    highlight_idx=hi).save(p)
                else:
                    captions.make_overlay(text, style, highlight_idx=hi).save(p)
                overlays.append((p, t0, t1)); n += 1
    from . import brand as _brand
    wm = cfg.get("watermark") if cfg.get("watermark") is not None else _brand.WATERMARK
    if wm:
        p = os.path.join(workdir, "watermark.png")
        img = captions.Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if cfg.get("channel_name"):
            top = dict(captions.CAPTION_STYLES["minimal"]); top.update(y=0.045, size=40)
            img = captions.draw_caption(img, cfg["channel_name"], top)
        bot = dict(captions.CAPTION_STYLES["minimal"]); bot.update(y=0.945, size=34)
        img = captions.draw_caption(img, wm, bot)
        img.save(p)
        overlays.append((p, 0.0, None))
    return overlays

def _video_pass(clips, overlays, cfg, workdir, total_dur, tail=None):
    """Render the full visual track to a temp mp4 (no audio)."""
    cmd = ["ffmpeg", "-y"]
    for clip in clips:
        cmd += ["-loop", "1", "-framerate", str(cfg["fps"]), "-t", "%.3f" % clip[1], "-i", clip[0]]
    n_scenes = len(clips)
    for (p, _t0, _t1) in overlays:
        cmd += ["-i", p]
    fc, labels = [], []
    kb_default = cfg.get("kenburns", "in")
    for i, clip in enumerate(clips):
        direction = clip[2] if len(clip) > 2 else (kb_default if i % 2 == 0 else ("out" if kb_default == "in" else "in"))
        fc.append("[%d:v]%s,setsar=1[v%d]" % (i, visuals.kenburns_filter(direction, fps=cfg["fps"]), i))
        labels.append("[v%d]" % i)
    td = cfg.get("transition_dur", 0.4) if cfg.get("transition", "fade") != "cut" else 0
    if n_scenes == 1:
        fc.append("[v0]copy[base]"); cur = "[base]"
    elif td <= 0:
        fc.append("".join(labels) + "concat=n=%d:v=1:a=0[base]" % n_scenes); cur = "[base]"
    else:
        acc = 0.0; cur = "v0"
        for k in range(1, n_scenes):
            acc += clips[k - 1][1] - td
            out = "x%d" % k
            fc.append("[%s][v%d]xfade=transition=%s:duration=%.2f:offset=%.3f[%s]"
                      % (cur, k, cfg.get("transition", "fade"), td, acc, out))
            cur = out
        fc.append("[%s]copy[base]" % cur); cur = "[base]"
    last = cur
    for k, (p, t0, t1) in enumerate(overlays):
        idx = n_scenes + k
        enable = "1" if t1 is None else "between(t,%.3f,%.3f)" % (t0, t1)
        out = "o%d" % k
        fc.append("%s[%d:v]overlay=0:0:enable='%s'[%s]" % (last, idx, enable, out))
        last = "[%s]" % out
    grade = visuals.GRADE_FILTERS.get(cfg.get("grade", "none"), "null")
    mfx = visuals.motion_fx_filters(cfg.get("shake"), cfg.get("grain", 0), cfg.get("flicker"),
                                    w=cfg.get("width", 1080), h=cfg.get("height", 1920))
    tail_filters = [f for f in (grade, mfx, "format=yuv420p") if f]
    fc.append("%s%s[vout]" % (last, ",".join(tail_filters)))
    tmp = os.path.join(workdir, "video_pass.mp4")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]",
            "-t", "%.3f" % total_dur,
            "-c:v", "libx264", "-preset", cfg.get("preset", "veryfast"), "-crf", str(cfg.get("crf", 22)),
            "-r", str(cfg["fps"]), tmp]
    _run(cmd, "video pass")
    return tmp


def _bake_watermark(img_path, wm_path, out_path):
    """Composite the always-on watermark onto a scene still once (PIL), so the
    per-scene ffmpeg graph does not carry a permanent extra input."""
    from PIL import Image
    base = Image.open(img_path).convert("RGBA")
    wm = Image.open(wm_path).convert("RGBA").resize(base.size, Image.LANCZOS)
    Image.alpha_composite(base, wm).convert("RGB").save(out_path, quality=90)


def _overlay_track(entries, dur, workdir, idx):
    """Pack one scene's timed overlays (karaoke words) into a single concat
    demuxer file: transparent filler in the gaps, each PNG held for its window.
    One ffmpeg input instead of one per word. (c) Ahmed Esmat"""
    transp = os.path.join(workdir, "transparent.png")
    if not os.path.exists(transp):
        from PIL import Image
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(transp)
    lst = os.path.join(workdir, "ovtrack_%02d.txt" % idx)
    with open(lst, "w") as f:
        f.write("ffconcat version 1.0\n")
        cur = 0.0
        for (p, rel0, rel1) in sorted(entries, key=lambda e: e[1]):
            if rel0 > cur + 0.001:
                f.write("file '%s'\nduration %.3f\n" % (transp, rel0 - cur))
            f.write("file '%s'\nduration %.3f\n" % (p, max(0.04, rel1 - rel0)))
            cur = rel1
        # trailing filler so the concat demuxer honors the last real duration
        f.write("file '%s'\n" % transp)
    return lst


def _video_pass_per_scene(clips, overlays, cfg, workdir, total_dur):
    """Low-memory visual track: one small ffmpeg process per scene (Ken Burns +
    that scene's overlay track + grade), then concat demuxer with stream copy.
    Hard cuts between scenes (xfade needs the single-process graph that OOMs
    on small instances). Timed overlays ship as ONE concat-demuxer input per
    scene and the watermark is baked into the stills: every extra -i costs a
    demuxer + decoder thread (~10-12 MB each on the free tier). (c) Ahmed Esmat"""
    kb_default = cfg.get("kenburns", "in")
    grade = visuals.GRADE_FILTERS.get(cfg.get("grade", "none"), "null")
    mfx = visuals.motion_fx_filters(cfg.get("shake"), cfg.get("grain", 0), cfg.get("flicker"),
                                    w=cfg.get("width", 1080), h=cfg.get("height", 1920))
    tail_filters = [f for f in (grade, mfx, "format=yuv420p") if f]
    ow, oh = cfg.get("width", 1080), cfg.get("height", 1920)
    # pre-scale source stills to ~1.35x output height: enough headroom for the
    # 1.28x zoom, a fraction of the zoompan buffer of a full-res still
    prescale_h = int(oh * 1.35) & ~1
    wm_paths = [p for (p, t0, t1) in overlays if t0 <= 0.0 and t1 is None]
    timed = [(p, t0, t1) for (p, t0, t1) in overlays if not (t0 <= 0.0 and t1 is None)]
    starts, acc = [], 0.0
    for clip in clips:
        starts.append(acc)
        acc += clip[1]
    parts = []
    for i, clip in enumerate(clips):
        s0, dur = starts[i], clip[1]
        direction = clip[2] if len(clip) > 2 else (kb_default if i % 2 == 0 else ("out" if kb_default == "in" else "in"))
        src_img = clip[0]
        if wm_paths:
            src_img = os.path.join(workdir, "scene_wm_%02d.jpg" % i)
            _bake_watermark(clip[0], wm_paths[0], src_img)
        entries = []
        for (op, t0, t1) in timed:
            # include overlays whose absolute window intersects this scene
            if t0 >= s0 + dur or (t1 is not None and t1 <= s0):
                continue
            rel0 = max(0.0, t0 - s0)
            rel1 = dur if t1 is None else min(dur, t1 - s0)
            entries.append((op, rel0, rel1))
        fc = ["[0:v]scale=-2:%d,%s,setsar=1[v0]" % (prescale_h, visuals.kenburns_filter(direction, fps=cfg["fps"], w=ow, h=oh))]
        cmd = ["ffmpeg", "-y", "-loop", "1", "-framerate", str(cfg["fps"]),
               "-t", "%.3f" % dur, "-i", src_img]
        last = "[v0]"
        if entries:
            track = _overlay_track(entries, dur, workdir, i)
            cmd += ["-f", "concat", "-safe", "0", "-i", track]
            fc.append("[1:v]scale=%d:%d[ov]" % (ow, oh))
            fc.append("%s[ov]overlay=0:0:eof_action=pass[o0]" % last)
            last = "[o0]"
        fc.append("%s%s[vout]" % (last, ",".join(tail_filters)))
        part = os.path.join(workdir, "scene_%02d.mp4" % i)
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]",
                "-t", "%.3f" % dur,
                "-c:v", "libx264", "-preset", cfg.get("preset", "veryfast"),
                "-crf", str(cfg.get("crf", 22)), "-r", str(cfg["fps"]), part]
        _run(cmd, "scene %d/%d" % (i + 1, len(clips)))
        parts.append(part)
    lst = os.path.join(workdir, "concat.txt")
    with open(lst, "w") as f:
        for part in parts:
            f.write("file '%s'\n" % part)
    tmp = os.path.join(workdir, "video_pass.mp4")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst,
          "-c", "copy", tmp], "concat scenes")
    return tmp


def _audio_pass(video_tmp, narration, starts, sfx_events, cfg, workdir, total_dur, out_path):
    cmd = ["ffmpeg", "-y", "-i", video_tmp]
    inputs, mix = [], []
    idx = 1
    for path, st in zip(narration, starts):
        cmd += ["-i", path]
        ms = int((st + 0.12) * 1000)
        mix.append("[%d:a]aresample=44100,adelay=%d|%d[n%d]" % (idx, ms, ms, idx))
        inputs.append("[n%d]" % idx); idx += 1
    if cfg.get("kit_track"):
        # the sound kit rendered offline: one bed with its ducking and cues baked in
        cmd += ["-i", cfg["kit_track"]]
        mix.append("[%d:a]aresample=44100,atrim=0:%.3f,volume=1.0[mus]" % (idx, total_dur))
        inputs.append("[mus]"); idx += 1
    elif cfg.get("music"):
        bed = audio.ensure_library(_sfx_cache_dir())[cfg["music"]]
        cmd += ["-stream_loop", "-1", "-i", bed]
        mix.append("[%d:a]volume=%.2f,atrim=0:%.3f[mus]" % (idx, cfg.get("music_volume", 0.22), total_dur))
        inputs.append("[mus]"); idx += 1
    lib = audio.ensure_library(_sfx_cache_dir())
    for k, (name, t0) in enumerate(sfx_events):
        if name not in lib:
            continue
        cmd += ["-i", lib[name]]
        ms = max(0, int(t0 * 1000))
        mix.append("[%d:a]adelay=%d|%d[s%d]" % (idx, ms, ms, k))
        inputs.append("[s%d]" % k); idx += 1
    mix.append("".join(inputs) + "amix=inputs=%d:normalize=0[mix]" % len(inputs))
    mix.append("[mix]loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    cmd += ["-filter_complex", ";".join(mix), "-map", "0:v", "-map", "[aout]",
            "-t", "%.3f" % total_dur, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            out_path]
    _run(cmd, "audio pass")

def _size_guard(out_path, cfg, workdir):
    """Keep the delivered file under the cap. The re-encode is the last thing
    alive in a process that just built the whole reel, so it must stay cheap:
    preset "slow" held x264's frame buffers long enough to blow a 512MB free
    instance right after the audio pass, and one thread keeps the per-thread
    buffers down. The cap itself is env-tunable (bot/config.py MAX_MB).
    (c) Ahmed Esmat"""
    mb = os.path.getsize(out_path) / 1e6
    cap = cfg.get("max_mb", 15.5)
    if mb <= cap:
        return out_path, mb
    crf = cfg.get("crf", 22)
    for attempt in range(3):
        crf += 5
        fixed = out_path.replace(".mp4", "_small.mp4")
        _mem("size re-encode start (%.1fMB > %.1fMB cap, crf %d)" % (mb, cap, crf))
        _run(["ffmpeg", "-y", "-i", out_path, "-c:v", "libx264", "-crf", str(crf),
              "-preset", cfg.get("size_preset", "veryfast"), "-threads", "1",
              "-c:a", "copy", fixed], "size re-encode")
        os.replace(fixed, out_path)
        mb = os.path.getsize(out_path) / 1e6
        if mb <= cap:
            break
    return out_path, mb

# ------------------------------------------------------------------ public API
def build_from_script(script, cfg, workdir, out_path):
    os.makedirs(workdir, exist_ok=True)
    if cfg.get("hook_auto"):
        full = " ".join(s["text"] for s in script["scenes"])
        hk = script.get("hook") or hooks.generate_hook(full)
        script = {**script, "scenes": [{"text": hk, "caption": hk,
                                        "motif": "signal"}] + script["scenes"]}
    scenes = plan_scenes(script)
    td = cfg.get("transition_dur", 0.4) if cfg.get("transition", "fade") != "cut" else 0.0

    _mem("narrate start")
    narration, durs, engine = _narrate(scenes, cfg, workdir)
    _mem("narrate done")
    starts, _ = _scene_starts(durs, td)

    # cliffhanger end card
    end = None
    if cfg.get("cliffhanger"):
        card = os.path.join(workdir, "endcard.jpg")
        q = script.get("question") or cliffhangers.pick(cfg.get("mood", "horror"))
        signature.make_end_card(card, q,
                                channel=cfg.get("channel_name", ""),
                                watermark=cfg.get("watermark") or "",
                                size=(cfg.get("width", 1080), cfg.get("height", 1920)))
        end = (card, 3.2)

    clips = _render_scenes(scenes, durs, cfg, workdir)
    _mem("scene stills done")
    overlays = _build_overlays(scenes, starts, durs, cfg, workdir)
    _mem("overlays built")

    total = sum(durs) - td * (len(durs) - 1)
    if end:
        clips = clips + [(end[0], end[1], "static")]  # baked text: no Ken Burns crop
        total += end[1] - td
    overlays_end = len(overlays)

    # sound kit: the template's own cue sheet, timed to the real narration
    sfx_events = []
    if cfg.get("sound_kit"):
        from . import soundkit
        kit_plan = soundkit.build_plan(
            script, cfg.get("template") or script.get("template"), durations=durs)
        libdir = _sfx_cache_dir()
        soundkit.ensure_library(libdir)
        cfg["kit_track"] = soundkit.render_track(
            kit_plan, libdir, os.path.join(workdir, "kit.wav"))
        cfg["music"] = None          # the bed lives inside the kit track
        cfg["kit_plan"] = kit_plan
        sfx_events = []              # cues are baked in too
        _mem("sound kit rendered (%d cues)" % len(kit_plan["cues"]))
    elif cfg.get("keyword_sfx", True):
        for s, st in zip(scenes, starts):
            for kw, name in audio.KEYWORD_SFX.items():
                if kw in s["text"]:
                    sfx_events.append((name, st + 0.1))
    if not cfg.get("sound_kit"):
        if "riser" in cfg.get("sfx", []):
            sfx_events.append(("riser", 0.0))
        if end:
            sfx_events.append(("heartbeat", total - end[1]))

    if cfg.get("per_scene_render"):
        vtmp = _video_pass_per_scene(clips, overlays, cfg, workdir, total)
    else:
        vtmp = _video_pass(clips, overlays, cfg, workdir, total)
    _mem("video pass done")
    # the visual track is on disk now: drop the per-scene still/overlay lists so
    # the audio pass and any size re-encode run with the freed headroom
    overlays = clips = None
    import gc
    gc.collect()
    _mem("freed overlay list")
    _audio_pass(vtmp, narration, starts, sfx_events, cfg, workdir, total, out_path)
    out_path, mb = _size_guard(out_path, cfg, workdir)

    # HookMeter on the final audio
    wav = os.path.join(workdir, "final_audio.wav")
    _run(["ffmpeg", "-y", "-i", out_path, "-vn", "-ac", "1", "-ar", "44100", wav], "extract audio")
    score, notes = signature.hook_meter(
        wav, cuts_per_10s=round(len(scenes) / (total / 10), 1),
        caption_in_first3=cfg.get("captions_on", True),
        sfx_in_first3=any(t < 3 for _n, t in sfx_events))
    return {
        "out": out_path, "size_mb": round(mb, 2), "duration": round(total, 2),
        "scenes": len(scenes), "overlays": overlays_end, "voice_engine": engine,
        "hook_score": score, "hook_notes": notes, "config": cfg,
    }

def edit_video(input_path, cfg, workdir, out_path, transcript=None):
    """Raw video -> edited reel: beat punch-ins, captions, grade, fx."""
    os.makedirs(workdir, exist_ok=True)
    src_wav = os.path.join(workdir, "edit_src.wav")
    _run(["ffmpeg", "-y", "-i", input_path, "-vn", "-ac", "1", "-ar", "44100", src_wav],
         "extract edit audio")
    beats = audio.detect_beats(src_wav) if cfg.get("beat_sync") else []
    dur = audio.duration(input_path)
    vf = []
    if cfg.get("punch_in") and beats:
        frames = [int(b * cfg["fps"]) for b in beats if 0.4 < b < dur - 0.3]
        if frames:
            win = "+".join("between(on,%d,%d)" % (f, f + 9) for f in frames[:40])
            vf.append("zoompan=z='1+0.22*(%s)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=%d"
                      % (win, W, H, cfg["fps"]))
    vf.append("scale=%d:%d:force_original_aspect_ratio=increase" % (W, H))
    vf.append("crop=%d:%d" % (W, H))
    grade = visuals.GRADE_FILTERS.get(cfg.get("grade", "none"))
    if grade:
        vf.append(grade)
    mfx = visuals.motion_fx_filters(cfg.get("shake"), cfg.get("grain", 0), cfg.get("flicker"))
    if mfx:
        vf.append(mfx)
    cmd = ["ffmpeg", "-y", "-i", input_path, "-vf", ",".join(vf)]
    overlays = []
    if transcript and cfg.get("captions_on", True):
        for k, seg in enumerate(transcript):
            p = os.path.join(workdir, "edit_ov_%03d.png" % k)
            captions.make_overlay(seg["text"], cfg["caption_style"]).save(p)
            cmd += ["-i", p]
            overlays.append((k, seg["start"], seg["end"]))
        base = "0:v"
        # build overlay chain separately for clarity
        fc = ["[0:v]%s[ed]" % ",".join(vf)]
        last = "[ed]"
        for k, t0, t1 in overlays:
            fc.append("%s[%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[oe%d]" % (last, k + 1, t0, t1, k))
            last = "[oe%d]" % k
        fc.append("%sformat=yuv420p[vout]" % last)
        cmd = ["ffmpeg", "-y", "-i", input_path]
        for k in range(len(overlays)):
            cmd += ["-i", os.path.join(workdir, "edit_ov_%03d.png" % k)]
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "0:a?"]
    else:
        cmd += ["-map", "0:v", "-map", "0:a?", "-vf", ",".join(vf + ["format=yuv420p"])]
    cmd += ["-c:v", "libx264", "-crf", str(cfg.get("crf", 22)), "-c:a", "aac",
            "-b:a", "160k", "-t", "%.3f" % min(dur, 59.0), out_path]
    _run(cmd, "edit video")
    out_path, mb = _size_guard(out_path, cfg, workdir)
    return {"out": out_path, "size_mb": round(mb, 2), "beats": beats[:40]}
