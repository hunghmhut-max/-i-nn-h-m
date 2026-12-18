"""storyboard + mốc lời đọc -> plan: tự tính độ dài cảnh và thời điểm thẻ bật theo từ khoá ("cue").

storyboard = plan nhưng mỗi cảnh có "lines":[dòng_đầu, dòng_cuối] (đánh số từ 1) thay cho "dur",
mỗi element có "cue": "từ khoá" | số giây | (trống -> so le). "tail": giây giữ cảnh cuối (mặc định 1,8).
Cảnh có sẵn "dur" và không có "lines" thì giữ nguyên.
"""
import copy
import unicodedata


def norm(x):
    return unicodedata.normalize("NFC", str(x)).lower()


def build(sb, marks, log=print):
    sb = copy.deepcopy(sb)
    M = marks
    tail = float(sb.get("tail", 1.8))
    scenes = sb["scenes"]
    use_lines = M and all(sc.get("lines") for sc in scenes)
    plan = {k: v for k, v in sb.items() if k not in ("scenes", "tail")}
    plan["scenes"] = []
    if use_lines:
        vo_end = M[-1]["end"]
        starts = [0.0 if i == 0 else M[min(int(sc["lines"][0]), len(M)) - 1]["start"] for i, sc in enumerate(scenes)]
        ends = starts[1:] + [vo_end + tail]
    else:
        starts, ends, t = [], [], 0.0
        for sc in scenes:
            d = float(sc.get("dur") or 4.0)
            starts.append(t)
            ends.append(t + d)
            t += d
    for i, sc in enumerate(scenes):
        s0, s1 = starts[i], ends[i]
        if use_lines:
            a, b = int(sc["lines"][0]), int(sc["lines"][-1])
            lines = M[a - 1:b]
        else:
            lines = []
        out = {k: v for k, v in sc.items() if k not in ("lines", "elements")}
        out["dur"] = round(max(0.5, s1 - s0), 3)
        els = []
        for k, el in enumerate(sc.get("elements", [])):
            e = {kk: vv for kk, vv in el.items() if kk != "cue"}
            cue = el.get("cue")
            at = None
            if isinstance(cue, (int, float)):
                at = float(cue)
            elif isinstance(cue, str) and cue.strip():
                try:
                    at = float(cue.replace(",", "."))
                except ValueError:
                    for ln in lines:
                        pos = norm(ln["text"]).find(norm(cue.strip()))
                        if pos >= 0:
                            at = ln["start"] + pos / max(1, len(ln["text"])) * (ln["end"] - ln["start"]) - s0 - 0.08
                            break
                    if at is None:
                        log(f"[!] Cảnh {i + 1}: không thấy từ khoá '{cue}' trong lời đọc -> so le")
            if at is None:
                at = el.get("at")
                at = float(at) if at not in (None, "") else 0.15 + 0.3 * k
            e["at"] = round(max(0.0, min(at, out["dur"] - 0.3)), 2)
            els.append(e)
        out["elements"] = els
        plan["scenes"].append(out)
    return plan


def draft_storyboard(lines, per_scene=2, theme="viettimes"):
    """Storyboard nháp: mỗi cảnh 1–2 dòng lời đọc, 1 headline lấy từ dòng đầu."""
    scenes = []
    n = len(lines)
    i = 0
    k = 0
    while i < n:
        j = min(n, i + per_scene)
        first = lines[i]
        words = first.split()
        head = " ".join(words[:10]) + ("…" if len(words) > 10 else "")
        scenes.append({"lines": [i + 1, j], "layout": "full", "pan": ["lr", "rl", "up"][k % 3], "y": 420,
                       "source": "", "elements": [
                           {"type": "kicker", "text": "", "cue": "0.05"},
                           {"type": "headline", "text": head, "cue": " ".join(words[:2])}]})
        i = j
        k += 1
    return {"w": 1080, "h": 1920, "fps": 30, "theme": theme, "tail": 1.8, "scenes": scenes}
