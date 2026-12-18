"""Dựng video talking-head style CEO neon từ plan (dict, tương thích plan.json của skill edit-video-ceo-neon).

plan = {
  "input": "raw.mp4", "w": 1080, "h": 1920, "fps": 30,
  "title": {"white": "Ứng dụng iOS và Android ", "pink": "xây kênh cho CEO"},   # tuỳ chọn
  "segments": [[0.0, 4.2, 1.0], [4.8, 9.1, 1.15]],       # [bắt đầu, kết thúc, zoom] theo thời gian GỐC
  "overlays": [{"top": "CEO + ANH EM CÙNG", "big": "XÂY KÊNH", "style": "card",
                "start": 1.0, "end": 3.0, "x": "right", "y": 380}],          # thời gian theo timeline ĐÃ CẮT
  "focus_y": 0.35, "title_y": 0, "music": "nhac.mp3", "music_db": -30, "sfx": true,
  "quality": "fast" | "high"
}
Overlay có thể dùng "png" (đường dẫn ảnh có sẵn) thay cho top/big.
"""
import os
import shutil

import numpy as np
from PIL import Image

from ...core import media
from . import cards, silence

FADE_IN, FADE_OUT, SLIDE = 0.18, 0.15, 40


def _xy(ov, w, W):
    x = ov.get("x", "center")
    X = {"center": (W - w) // 2, "left": 30, "right": W - w - 30}.get(x)
    if X is None:
        X = int(float(x))
    return X, int(float(ov.get("y", 380)))


def overlay_image(ov, W):
    if ov.get("png"):
        return Image.open(ov["png"]).convert("RGBA")
    return cards.make_card(ov.get("top", ""), ov.get("big", ""), ov.get("style", "card"), W,
                           big_size=int(ov.get("big_size", 96)), top_size=int(ov.get("top_size", 46)))


def _frame_fit(im, W, H, z, fy):
    """Giống chuỗi filter: phủ khung WxH (crop giữa) rồi zoom z, crop theo focus_y."""
    sc = max(W / im.width, H / im.height)
    im = im.resize((max(W, round(im.width * sc)), max(H, round(im.height * sc))), Image.LANCZOS)
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    if z != 1.0:
        sw, sh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
        im = im.resize((sw, sh), Image.LANCZOS)
        x0, y0 = (sw - W) // 2, int((sh - H) * fy)
        im = im.crop((x0, y0, x0 + W, y0 + H))
    return im


def preview(plan, t, tmpdir):
    """Ảnh xem trước tại giây t (timeline đã cắt) — không cần render video."""
    W, H = plan.get("w", 1080), plan.get("h", 1920)
    segs = plan.get("segments") or [[0, media.duration(plan["input"]), 1.0]]
    src_t, z = silence.cut_to_src(segs, t)
    png = os.path.join(tmpdir, "pv_frame.png")
    media.frame_at(plan["input"], src_t, png)
    im = _frame_fit(Image.open(png).convert("RGB"), W, H, z, plan.get("focus_y", 0.35)).convert("RGBA")
    if plan.get("title") and (plan["title"].get("white") or plan["title"].get("pink")):
        im.alpha_composite(cards.title_bar(plan["title"].get("white", ""), plan["title"].get("pink", ""), W),
                           (0, int(plan.get("title_y", 0))))
    for ov in plan.get("overlays", []):
        if float(ov["start"]) <= t <= float(ov["end"]):
            o = overlay_image(ov, W)
            X, Y = _xy(ov, o.width, W)
            im.alpha_composite(o, (max(-o.width + 1, min(X, W - 1)), max(-o.height + 1, min(Y, H - 1))))
    return im.convert("RGB")


def _pop_sfx(times, total, path, sr=44100):
    rng = np.random.default_rng(3)
    buf = np.zeros(int(sr * (total + 1)), np.float32)
    tt = np.arange(int(0.12 * sr)) / sr
    pop = (np.sin(2 * np.pi * (900 + 1400 * np.exp(-tt / 0.02)) * tt) * 0.7 + rng.normal(0, 0.15, len(tt))) * np.exp(-tt / 0.03)
    for t in times:
        i = int(t * sr)
        if i < len(buf):
            seg = pop[: len(buf) - i]
            buf[i:i + len(seg)] += seg * 0.18
    media.write_wav(path, buf, sr)


def render(plan, out, log=print, progress=None):
    W, H, FPS = plan.get("w", 1080), plan.get("h", 1920), plan.get("fps", 30)
    fy = plan.get("focus_y", 0.35)
    src = plan["input"]
    tmp = out + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    segs = plan.get("segments") or [[0.0, media.duration(src), 1.0]]
    total = silence.total(segs)
    preset = "medium" if plan.get("quality") == "high" else "veryfast"
    prog = progress or (lambda x: None)

    # 1) từng đoạn -> file trung gian (cắt chính xác, crop 9:16, zoom xen kẽ, fade âm 10ms chống tiếng click)
    parts = []
    done = 0.0
    for i, (a, b, z) in enumerate(segs):
        d = b - a
        sw, sh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"scale={sw}:{sh},crop={W}:{H}:(iw-{W})/2:(ih-{H})*{fy},fps={FPS},setsar=1,format=yuv420p")
        af = f"aresample=48000,afade=t=in:d=0.01,afade=t=out:st={max(d - 0.015, 0):.3f}:d=0.015"
        p = os.path.join(tmp, f"seg{i:04d}.mkv")
        media.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", src, "-vf", vf, "-af", af,
                   "-ac", "2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "pcm_s16le", p])
        parts.append(p)
        done += d
        prog(0.6 * done / total)
        if i % 10 == 0:
            log(f"Cắt đoạn {i + 1}/{len(segs)}")
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("".join(media.concat_list_line(p) for p in parts))

    # 2) ghép + đồ hoạ + âm thanh
    ins = ["-f", "concat", "-safe", "0", "-i", lst]
    fc, last, k = [], "0:v", 1
    if plan.get("title") and (plan["title"].get("white") or plan["title"].get("pink")):
        tp = os.path.join(tmp, "title.png")
        cards.title_bar(plan["title"].get("white", ""), plan["title"].get("pink", ""), W).save(tp)
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", tp]
        fc.append(f"[{last}][{k}:v]overlay=0:{int(plan.get('title_y', 0))}[t{k}]")
        last, k = f"t{k}", k + 1
    pops = []
    for j, ov in enumerate(plan.get("overlays", [])):
        a, b = float(ov["start"]), float(ov["end"])
        if b <= a:
            continue
        png = os.path.join(tmp, f"ov{j}.png")
        im = overlay_image(ov, W)
        im.save(png)
        X, Y = _xy(ov, im.width, W)
        ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{b + 0.5:.3f}", "-i", png]
        fc.append(f"[{k}:v]format=rgba,fade=t=in:st={a}:d={FADE_IN}:alpha=1,"
                  f"fade=t=out:st={max(a, b - FADE_OUT)}:d={FADE_OUT}:alpha=1[o{k}]")
        fc.append(f"[{last}][o{k}]overlay=x={X}:y='{Y}+{SLIDE}*max(0,1-(t-{a})/{FADE_IN})':"
                  f"enable='between(t,{a},{b})'[t{k}]")
        last, k = f"t{k}", k + 1
        pops.append(a)
    if last == "0:v":
        fc.append("[0:v]null[vout]")
    else:
        fc.append(f"[{last}]null[vout]")
    voice = "[0:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80"
    mix = []
    if plan.get("music"):
        ins += ["-stream_loop", "-1", "-i", plan["music"]]
        vol = 10 ** (float(plan.get("music_db", -30)) / 20) * 4
        fc.append(f"{voice},asplit=2[vo][sc]")
        fc.append(f"[{k}:a]aformat=channel_layouts=stereo,volume={vol:.3f}[m0];"
                  f"[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[md]")
        mix += ["[vo]", "[md]"]
        k += 1
    else:
        fc.append(f"{voice}[vo]")
        mix.append("[vo]")
    if plan.get("sfx") and pops:
        sp = os.path.join(tmp, "pops.wav")
        _pop_sfx(pops, total, sp)
        ins += ["-i", sp]
        fc.append(f"[{k}:a]aformat=channel_layouts=stereo[sx]")
        mix.append("[sx]")
        k += 1
    fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,"
              f"loudnorm=I=-14:TP=-1.5:LRA=7[aout]" if len(mix) > 1 else
              f"{mix[0]}loudnorm=I=-14:TP=-1.5:LRA=7[aout]")
    log("Ghép video + đồ hoạ + chuẩn âm lượng...")
    crf = "18" if plan.get("quality") == "high" else "20"
    media.run_progress(["ffmpeg", "-y", "-v", "error", *ins, *media.filter_args(";".join(fc), tmp),
                        "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}",
                        "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out],
                       total, lambda x: prog(0.6 + 0.4 * x))
    if not plan.get("keep_temp"):
        shutil.rmtree(tmp, ignore_errors=True)
    prog(1.0)
    log("Xong: " + out)
    return out
