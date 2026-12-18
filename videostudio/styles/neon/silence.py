"""Tìm khoảng lặng bằng ffmpeg silencedetect -> danh sách đoạn giữ lại [bắt_đầu, kết_thúc, zoom] với zoom xen kẽ."""
import re
import subprocess

from ...core import media


def cut_silence(src, threshold_db=-35, min_silence=0.30, zooms=(1.0, 1.15), pad=0.08):
    dur = media.duration(src)
    r = subprocess.run([media.ffmpeg(), "-hide_banner", "-i", src, "-vn", "-af",
                        f"silencedetect=n={threshold_db}dB:d={min_silence}", "-f", "null", "-"],
                       capture_output=True, creationflags=media.NO_WINDOW)
    log = r.stderr.decode("utf-8", "replace")
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    keep, cur = [], 0.0
    for a, b in zip(st, en + [dur] * (len(st) - len(en))):
        if a - pad > cur + 0.15:
            keep.append([round(cur, 3), round(a + pad, 3)])
        cur = max(cur, b - pad)
    if dur - cur > 0.15:
        keep.append([round(cur, 3), round(dur, 3)])
    if not keep:
        keep = [[0.0, round(dur, 3)]]
    return [[a, b, zooms[i % len(zooms)]] for i, (a, b) in enumerate(keep)], dur


def src_to_cut(segments, t):
    """Thời gian gốc -> thời gian trên timeline đã cắt (None nếu rơi vào đoạn bị cắt)."""
    acc = 0.0
    for a, b, _ in segments:
        if a <= t <= b:
            return acc + (t - a)
        acc += b - a
    return None


def cut_to_src(segments, t):
    """Timeline đã cắt -> (thời gian gốc, zoom)."""
    acc = 0.0
    for a, b, z in segments:
        d = b - a
        if t <= acc + d:
            return a + (t - acc), z
        acc += d
    if segments:
        return segments[-1][1], segments[-1][2]
    return t, 1.0


def total(segments):
    return sum(b - a for a, b, _ in segments)
