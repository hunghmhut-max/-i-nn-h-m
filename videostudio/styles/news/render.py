"""Dựng video dọc 9:16 kiểu 'data-news' (EditVideoPro / VideoMedic) từ plan (dict).

plan = { "w":1080, "h":1920, "fps":30, "theme":"viettimes"|"medic"|{...},
  "voice":"vo.wav", "music":"bed.wav", "sfx":true,
  "logo":"logo.png", "logo_h":130, "logo_y":80,      # logo góc phải trên (cảnh nào "watermark":false thì ẩn)
  "scenes":[{"bg":"anh_hoac_clip", "bg_start":0, "dur":5.0, "layout":"full"|"split", "split_h":760,
             "dim":0.55, "blur":0, "pan":"lr"|"rl"|"up"|"none", "source":"ẢNH: ...", "y":420, "gap":26,
             "watermark":true, "elements":[{"type":"kicker","text":"...","at":0.1}, ...]}]}
"""
import os
import shutil

import numpy as np
from PIL import Image, ImageFilter

from ...core import media
from . import themes
from .elements import render as draw_el

IMG = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def layers_for(plan, sc, si, th, W, H):
    """Danh sách (element, y, at) của 1 cảnh — dùng chung cho render và xem trước."""
    s = W / 1080
    lay = sc.get("layout", "full")
    bh = int(float(sc.get("split_h", 760)) * s) if lay == "split" else H
    layers = []
    if plan.get("logo") and sc.get("watermark", True):
        layers.append(({"type": "logo", "path": plan["logo"], "h": plan.get("logo_h", 130), "align": "right"},
                       int(float(plan.get("logo_y", 80)) * s), 0.0))
    if sc.get("source"):
        sy = (bh - int(70 * s)) if lay == "split" else H - int(260 * s)
        layers.append(({"type": "source", "text": sc["source"]}, sy, 0.0))
    y = int(float(sc.get("y") or ((bh / s + 70) if lay == "split" else 420)) * s)
    gap = int(float(sc.get("gap", 26)) * s)
    stg = th.get("stagger", 0.3)
    for i, el in enumerate(sc.get("elements", [])):
        has_y = el.get("y") not in (None, "")
        ey = int(float(el["y"]) * s) if has_y else y
        at = el.get("at")
        at = float(at) if at not in (None, "") else 0.15 + stg * i
        layers.append((el, ey, at))
        if not has_y:
            _, h = draw_el(el, th, W, H, ey)
            y = ey + h + gap
    return layers, bh


def _bg_image(sc, tmp, si, t=None):
    bg = sc.get("bg")
    if not bg:
        return None
    if bg.lower().endswith(IMG):
        return Image.open(bg).convert("RGB")
    png = os.path.join(tmp, f"pv_bg{si}.png")
    media.frame_at(bg, float(sc.get("bg_start", 0)) + (t or 0), png)
    return Image.open(png).convert("RGB")


def preview(plan, si, tmp, t=None):
    """Ảnh khung hình cuối cảnh si (mọi thẻ đã hiện) — dựng bằng Pillow, nhanh."""
    W, H = plan.get("w", 1080), plan.get("h", 1920)
    th = themes.get(plan.get("theme"))
    sc = plan["scenes"][si]
    lay = sc.get("layout", "full")
    layers, bh = layers_for(plan, sc, si, th, W, H)
    canvas = Image.new("RGBA", (W, H), th["panel"] + (255,))
    bgim = _bg_image(sc, tmp, si, t)
    if bgim is not None:
        ow, oh = int(W * 1.12), int(bh * 1.12)
        sc_ = max(ow / bgim.width, oh / bgim.height)
        bgim = bgim.resize((round(bgim.width * sc_), round(bgim.height * sc_)), Image.LANCZOS)
        x0, y0 = (bgim.width - W) // 2, (bgim.height - bh) // 2
        bgim = bgim.crop((x0, y0, x0 + W, y0 + bh))
        if sc.get("blur"):
            bgim = bgim.filter(ImageFilter.GaussianBlur(float(sc["blur"])))
        dim = sc.get("dim")
        dim = float(dim) if dim not in (None, "") else (th["dim_full"] if lay == "full" else th["dim_split"])
        if dim:
            tint = Image.new("RGB", bgim.size, themes.hex2rgb(th["tint"]))
            bgim = Image.blend(bgim, tint, dim)
        canvas.paste(bgim, (0, 0))
    for el, ey, at in layers:
        if t is not None and at > t:
            continue
        im, _ = draw_el(el, th, W, H, ey)
        canvas.alpha_composite(im)
    return canvas.convert("RGB")


def _sfx(pops, cuts, total, path):
    sr = 44100
    buf = np.zeros(int(sr * (total + 1)), np.float32)
    rng = np.random.default_rng(1)
    tt = np.arange(int(0.05 * sr)) / sr
    tick = (np.sin(2 * np.pi * 1900 * tt) * 0.6 + rng.normal(0, 0.3, len(tt))) * np.exp(-tt / 0.008)
    tw = np.arange(int(0.28 * sr)) / sr
    nz = np.cumsum(rng.normal(0, 1, len(tw)))
    nz -= np.convolve(nz, np.ones(60) / 60, "same")
    whoosh = nz / (np.abs(nz).max() + 1e-6) * np.sin(np.pi * tw / tw[-1]) ** 2

    def add(sig, t, g):
        i = int(t * sr)
        if i < len(buf):
            seg = sig[: len(buf) - i]
            buf[i:i + len(seg)] += seg * g
    for t in pops:
        add(tick, t, 0.22)
    for t in cuts[1:]:
        add(whoosh, max(0, t - 0.12), 0.16)
    media.write_wav(path, buf, sr)


def render(plan, out, log=print, progress=None, only=None):
    W, H, FPS = plan.get("w", 1080), plan.get("h", 1920), plan.get("fps", 30)
    s = W / 1080
    th = themes.get(plan.get("theme"))
    tmp = out + "_tmp"
    os.makedirs(tmp, exist_ok=True)
    prog = progress or (lambda x: None)
    TINT = th["tint"]
    FADE_EL, SLIDE = th["el_fade"], int(th["slide"] * s)
    scenes = plan["scenes"]
    total = sum(float(sc["dur"]) for sc in scenes)
    preset = "medium" if plan.get("quality") == "high" else "veryfast"

    parts, pops, cuts, t0 = [], [], [], 0.0
    for si, sc in enumerate(scenes):
        dur = float(sc["dur"])
        lay = sc.get("layout", "full")
        cuts.append(t0)
        layers, bh = layers_for(plan, sc, si, th, W, H)
        pops += [t0 + at for _, _, at in layers if at > 0.05]
        part = os.path.join(tmp, f"scene{si:03d}.mp4")
        parts.append(part)
        t0 += dur
        if only is not None and si not in only and os.path.exists(part):
            continue
        bg = sc.get("bg")
        ins, fc = [], []
        if bg:
            if bg.lower().endswith(IMG):
                ins += ["-loop", "1", "-t", f"{dur}", "-i", bg]
            else:
                ins += ["-ss", str(sc.get("bg_start", 0)), "-t", f"{dur}", "-i", bg]
            ow, oh = int(W * 1.12) // 2 * 2, int(bh * 1.12) // 2 * 2
            pan = sc.get("pan") or ["lr", "rl", "up"][si % 3]
            px = {"lr": f"(iw-ow)*t/{dur}", "rl": f"(iw-ow)*(1-t/{dur})"}.get(pan, "(iw-ow)/2")
            py = f"(ih-oh)*(1-t/{dur})" if pan == "up" else "(ih-oh)/2"
            dim = sc.get("dim")
            dim = float(dim) if dim not in (None, "") else (th["dim_full"] if lay == "full" else th["dim_split"])
            f = (f"[0:v]fps={FPS},scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},"
                 f"crop={W}:{bh}:x='{px}':y='{py}',setsar=1")
            if sc.get("blur"):
                f += f",gblur=sigma={sc['blur']}"
            if dim:
                f += f",drawbox=c={TINT}@{dim}:t=fill"
            fc.append(f + "[bg]")
        if lay == "split" or not bg:
            pc = th["panel"]
            ins += ["-f", "lavfi", "-t", f"{dur}", "-i", f"color=c=0x{pc[0]:02x}{pc[1]:02x}{pc[2]:02x}:s={W}x{H}:r={FPS}"]
            ci = ins.count("-i") - 1
            fc.append(f"[{ci}:v][bg]overlay=0:0[base]" if bg else f"[{ci}:v]null[base]")
        else:
            fc.append("[bg]null[base]")
        last = "base"
        for li, (el, ey, at) in enumerate(layers):
            png = os.path.join(tmp, f"s{si}_e{li}.png")
            im, _ = draw_el(el, th, W, H, ey)
            im.save(png)
            ins += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur}", "-i", png]
            k = ins.count("-i") - 1
            if at <= 0.01:
                fc.append(f"[{last}][{k}:v]overlay=0:0[L{li}]")
            else:
                fc.append(f"[{k}:v]format=rgba,fade=t=in:st={at}:d={FADE_EL}:alpha=1[o{li}]")
                fc.append(f"[{last}][o{li}]overlay=x=0:y='{SLIDE}*max(0,1-(t-{at})/{FADE_EL})':enable='gte(t,{at})'[L{li}]")
            last = f"L{li}"
        fd = sc.get("fade", th["fade"])
        fc.append(f"[{last}]fade=t=in:st=0:d={fd},format=yuv420p[v]")
        media.run(["ffmpeg", "-y", "-v", "error", *ins, *media.filter_args(";".join(fc), tmp, f"g{si}.txt"),
                   "-map", "[v]", "-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-preset", preset,
                   "-crf", "19", "-an", part])
        log(f"Cảnh {si + 1}/{len(scenes)} xong")
        prog(0.85 * t0 / total)

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("".join(media.concat_list_line(p) for p in parts))
    silent = os.path.join(tmp, "video.mp4")
    media.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])

    sfx = None
    if plan.get("sfx", th.get("sfx")):
        sfx = os.path.join(tmp, "sfx.wav")
        _sfx(pops, cuts, t0, sfx)
    vo, mu = plan.get("voice"), plan.get("music")
    if not vo and not mu and not sfx:
        shutil.copyfile(silent, out)
    else:
        ins, fc, mix, n = ["-i", silent], [], [], 1
        if vo:
            ins += ["-i", vo]
            fc.append(f"[{n}:a]aformat=channel_layouts=stereo,highpass=f=80,"
                      f"acompressor=threshold=-20dB:ratio=3:attack=5:release=80,asplit=2[vo][sc]")
            mix.append("[vo]")
            n += 1
        if mu:
            ins += ["-stream_loop", "-1", "-i", mu]
            vol = float(plan.get("music_vol", 0.25))
            fc.append(f"[{n}:a]aformat=channel_layouts=stereo,volume={vol}[m0]" +
                      (";[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[md]" if vo else ";[m0]anull[md]"))
            mix.append("[md]")
            n += 1
        elif vo:
            fc.append("[sc]anullsink")
        if sfx:
            ins += ["-i", sfx]
            fc.append(f"[{n}:a]aformat=channel_layouts=stereo[sx]")
            mix.append("[sx]")
            n += 1
        fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,apad,loudnorm=I=-14:TP=-1.5:LRA=9[a]")
        media.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{t0:.3f}", "-movflags", "+faststart", out])
    if not plan.get("keep_temp"):
        shutil.rmtree(tmp, ignore_errors=True)
    prog(1.0)
    log("Xong: " + out)
    return out
