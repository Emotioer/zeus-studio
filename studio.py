#!/usr/bin/env python3
# Zeus Studio - (c) Ahmed Esmat. Automated vertical reel studio.
"""Zeus Studio CLI - describe the reel you want, in words.

  python3 studio.py styles                      # contact sheet of all caption styles
  python3 studio.py demo                        # build the horror demo reel
  python3 studio.py make --script s.json --describe "رعب، كاريوكي، شاكة" --out reel.mp4
  python3 studio.py edit --input raw.mp4 --describe "hype english captions" --out reel.mp4
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zeus_studio import contact_sheet, director, pipeline

def main():
    ap = argparse.ArgumentParser(prog="zeus-studio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("styles", "demo", "make", "edit", "auto", "stt", "translate", "stems", "card"):
        p = sub.add_parser(name)
        p.add_argument("--describe", default="")
        p.add_argument("--config", default=None, help="JSON file overriding the director")
        p.add_argument("--script", default=None)
        p.add_argument("--input", default=None)
        p.add_argument("--out", default=None)
        p.add_argument("--workdir", default=None)
        p.add_argument("--to", default=None, help="translation target, e.g. en")
        p.add_argument("--text", default=None)
        p.add_argument("--model", default="small", help="whisper model size (small = good Arabic)")
        p.add_argument("--kind", default="title", help="card kind: title/intro/cta/quote/lower_third")
        p.add_argument("--text2", default=None)
        p.add_argument("--multi", action="store_true", help="auto: output multiple reels")
        p.add_argument("--reel-len", type=float, default=40.0)
    args = ap.parse_args()

    root = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(root, "out")
    os.makedirs(out_dir, exist_ok=True)

    cfg, notes = director.parse_request(args.describe)
    if args.config:
        cfg.update(json.load(open(args.config)))
    print("الخطة:", json.dumps(notes, ensure_ascii=False))

    if args.cmd == "styles":
        out = args.out or os.path.join(out_dir, "styles_gallery.jpg")
        contact_sheet.build_contact_sheet(out)
        print("معرض الستايلات:", out)
        return

    if args.cmd == "demo":
        script = json.load(open(os.path.join(root, "configs", "demo_script.json")))
        cfg, notes = director.parse_request("رعب كاريوكي على الإيقاع شاكة جرين")
        print("الخطة:", json.dumps(notes, ensure_ascii=False))
        out = args.out or os.path.join(out_dir, "demo_reel.mp4")
        res = pipeline.build_from_script(script, cfg,
                                         args.workdir or os.path.join(out_dir, "work_demo"), out)
        print(json.dumps({k: v for k, v in res.items() if k != "config"},
                         ensure_ascii=False, indent=2))
        return

    if args.cmd == "make":
        script = json.load(open(args.script))
        res = pipeline.build_from_script(script, cfg,
                                         args.workdir or os.path.join(out_dir, "work_make"),
                                         args.out or os.path.join(out_dir, "reel.mp4"))
        print(json.dumps({k: v for k, v in res.items() if k != "config"},
                         ensure_ascii=False, indent=2))
        return

    if args.cmd == "auto":
        from zeus_studio import automontage
        if args.multi:
            res = automontage.auto_reels(args.input, cfg,
                                         args.workdir or os.path.join(out_dir, "work_auto"),
                                         args.out or os.path.join(out_dir, "auto_reel_%d.mp4"),
                                         translate_to=args.to, reel_len=args.reel_len,
                                         model_size=args.model)
        else:
            res = automontage.auto_reel(args.input, cfg,
                                        args.workdir or os.path.join(out_dir, "work_auto"),
                                        args.out or os.path.join(out_dir, "auto_reel.mp4"),
                                        translate_to=args.to, model_size=args.model)
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
        return

    if args.cmd == "card":
        from zeus_studio import templates
        fn = templates.CARD_KINDS[args.kind]
        out = args.out or os.path.join(out_dir, "card_%s.jpg" % args.kind)
        if args.kind == "lower_third":
            fn(out, args.text or "الاسم", args.text2)
        elif args.kind == "quote":
            fn(out, args.text or "اقتباس", args.text2)
        elif args.kind == "intro":
            fn(out, args.text, args.text2)
        else:
            fn(out, args.text or "العنوان", args.text2)
        print("card:", out)
        return

    if args.cmd == "stt":
        from zeus_studio import stt
        res = stt.transcribe(args.input, args.workdir or os.path.join(out_dir, "work_stt"),
                             model_size=args.model)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.cmd == "translate":
        from zeus_studio import translate
        print(json.dumps(translate.translate_text(args.text or "", target=args.to or "en"),
                         ensure_ascii=False))
        return

    if args.cmd == "stems":
        from zeus_studio import stems
        res = stems.separate(args.input, args.workdir or os.path.join(out_dir, "work_stems"))
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    if args.cmd == "edit":
        transcript = None
        if args.script:
            transcript = json.load(open(args.script))["transcript"]
        res = pipeline.edit_video(args.input, cfg,
                                  args.workdir or os.path.join(out_dir, "work_edit"),
                                  args.out or os.path.join(out_dir, "reel.mp4"), transcript)
        print(json.dumps(res, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
