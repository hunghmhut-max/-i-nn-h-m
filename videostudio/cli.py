"""Dòng lệnh (dùng khi không cần giao diện):
  videostudio neon  plan.json out.mp4             # talking-head CEO neon (plan.json của skill)
  videostudio neon-cut raw.mp4 [-35] [0.30]        # in segments sau khi cắt lặng
  videostudio news  plan.json out.mp4              # data-news (plan.json có "dur" từng cảnh)
  videostudio news  storyboard.json out.mp4 --marks vo.wav.json   # storyboard có "lines"/"cue"
  videostudio voice script.txt vo.wav [--from giong.mp3 | --piper | --edge hoaimy]
"""
import argparse
import json
import os
import sys


def _load(p):
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    base = os.path.dirname(os.path.abspath(p))
    return d, base


def main(argv=None):
    ap = argparse.ArgumentParser(prog="videostudio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("neon"); a.add_argument("plan"); a.add_argument("out")
    a = sub.add_parser("neon-cut"); a.add_argument("video"); a.add_argument("th", nargs="?", type=float, default=-35)
    a.add_argument("md", nargs="?", type=float, default=0.30)
    a = sub.add_parser("news"); a.add_argument("plan"); a.add_argument("out"); a.add_argument("--marks")
    a.add_argument("--only", help="vd 3,5: chỉ render lại các cảnh này")
    a = sub.add_parser("voice"); a.add_argument("script"); a.add_argument("out")
    a.add_argument("--from", dest="src"); a.add_argument("--piper", action="store_true")
    a.add_argument("--edge"); a.add_argument("--speed", type=float, default=1.0)
    a = sub.add_parser("prep"); a.add_argument("kind", choices=["logo", "bed", "bg"]); a.add_argument("args", nargs="+")
    o = ap.parse_args(argv)

    if o.cmd == "neon":
        from .styles.neon.render import render
        out = os.path.abspath(o.out)
        plan, base = _load(o.plan)
        os.chdir(base)
        render(plan, out)
    elif o.cmd == "neon-cut":
        from .styles.neon.silence import cut_silence
        segs, dur = cut_silence(o.video, o.th, o.md)
        print(json.dumps(segs))
        print(f"# {len(segs)} đoạn, gốc {dur:.1f}s", file=sys.stderr)
    elif o.cmd == "news":
        from .styles.news import plan as P
        from .styles.news.render import render
        out = os.path.abspath(o.out)
        d, base = _load(o.plan)
        os.chdir(base)
        if o.marks or any("lines" in sc for sc in d["scenes"]):
            marks = json.load(open(o.marks, encoding="utf-8"))["marks"] if o.marks else []
            d = P.build(d, marks)
        only = set(int(x) - 1 for x in o.only.split(",")) if o.only else None
        render(d, out, only=only)
    elif o.cmd == "voice":
        from .styles.news import voice as V
        lines = V.read_lines(open(o.script, encoding="utf-8").read())
        if o.src:
            V.split_recorded(o.src, lines, o.out)
        elif o.edge:
            V.tts_edge(lines, o.out, o.edge, o.speed)
        else:
            V.tts_piper(lines, o.out, o.speed)
        print("OK", o.out, o.out + ".json")
    elif o.cmd == "prep":
        from .styles.news import prep
        if o.kind == "logo":
            prep.logo(o.args[0], o.args[1])
        elif o.kind == "bed":
            prep.bed(o.args[0], *(float(x) for x in o.args[1:3]))
        else:
            prep.bg(o.args[0], o.args[1])


if __name__ == "__main__":
    main()
