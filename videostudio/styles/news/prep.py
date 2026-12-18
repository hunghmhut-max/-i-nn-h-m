"""Chuẩn bị tư liệu (từ prep.py của VideoMedic):
  logo(src, dst)        tách nền trắng -> PNG trong suốt
  bed(dst, giây, bpm)   nhạc nền nhẹ tự tạo (không bản quyền)
  bg(kind, dst)         nền minh hoạ tông navy: road | village | map | plain
"""
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

NAVY_TOP, NAVY_BOT = (16, 46, 82), (4, 16, 32)
BG_KINDS = ["plain", "road", "village", "map"]


def logo(src, dst, white_level=228):
    """Xoá vùng trắng nối với mép ảnh + lỗ nhỏ trong chữ ở dải dưới; giữ phần trắng bên trong biểu tượng."""
    rgb = Image.open(src).convert("RGB")
    a = np.asarray(rgb).astype(np.int16)
    h, w = a.shape[:2]
    white = a.min(2) > white_level
    mask = Image.fromarray(np.where(white, 255, 0).astype(np.uint8)).copy()
    for x in range(0, w, 2):
        for y in (0, h - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)
    for y in range(0, h, 2):
        for x in (0, w - 1):
            if mask.getpixel((x, y)) == 255:
                ImageDraw.floodfill(mask, (x, y), 128)
    m = np.asarray(mask).copy()
    rows = np.where(~white.all(1))[0]
    if len(rows):
        text_top = rows.max() - int(0.18 * (rows.max() - rows.min()))
        limit = 0.004 * h * w
        mi = Image.fromarray(m).copy()
        for _ in range(400):
            ys, xs = np.where(np.asarray(mi)[text_top:] == 255)
            if not len(ys):
                break
            p = (int(xs[0]), int(ys[0]) + text_top)
            ImageDraw.floodfill(mi, p, 100)
            arr = np.asarray(mi)
            comp = arr == 100
            if not comp.any():
                break
            val = 128 if comp.sum() < limit and np.where(comp.any(1))[0].min() >= text_top else 200
            arr = arr.copy(); arr[comp] = val; mi = Image.fromarray(arr).copy()
        m = np.asarray(mi)
    remove = m == 128
    alpha = np.where(remove, 0.0, 255.0)
    ring = np.zeros_like(remove)
    rr = remove.copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            ring |= np.roll(np.roll(rr, dy, 0), dx, 1)
    ring &= ~remove
    alpha[ring] = 255 * np.clip((255 - a.min(2)) / 140.0, 0, 1)[ring]
    out = Image.fromarray(np.dstack([a.astype(np.uint8), alpha.astype(np.uint8)]), "RGBA")
    bb = out.getbbox() or (0, 0, w, h)
    out = out.crop((max(0, bb[0] - 6), max(0, bb[1] - 6), min(w, bb[2] + 6), min(h, bb[3] + 6)))
    out.save(dst)
    return dst


def bed(dst, dur=90.0, bpm=112.0):
    rng = np.random.default_rng(4); sr = 44100; t = np.arange(int(sr * dur)) / sr
    pad = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate([130.8, 196.0, 261.6, 329.6, 392.0, 587.3])) / 6
    pad *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 8) ** 2
    beat = 60 / bpm; kick = np.zeros_like(t); hat = np.zeros_like(t)
    kt = np.arange(int(0.25 * sr)) / sr
    k1 = np.sin(2 * np.pi * (50 + 70 * np.exp(-kt / 0.03)) * kt) * np.exp(-kt / 0.11)
    h1 = np.diff(np.concatenate([[0], rng.normal(0, 1, len(kt))])) * np.exp(-kt / 0.018)
    b = 0.0
    while b < dur - 1:
        i = int(b * sr); kick[i:i + len(k1)] += k1[:len(t) - i]
        for off in (0.5, 0.75):
            j = int((b + beat * off) * sr)
            if j < len(t): hat[j:j + len(h1)] += h1[:len(t) - j] * (1 if off == 0.5 else 0.5)
        b += beat
    mix = 0.5 * pad + 0.45 * kick + 0.12 * hat
    mix *= np.clip(t / 1.0, 0, 1) * np.clip((dur - t) / 2.0, 0, 1)
    mix /= np.abs(mix).max() * 1.25
    st = (np.stack([mix, np.roll(mix, 300)], 1) * 32767).astype(np.int16)
    with wave.open(dst, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(sr); f.writeframes(st.tobytes())
    return dst

def bg(kind, dst, W=1210, H=2150):
    rng = np.random.default_rng(7)
    tt = np.linspace(0, 1, H)[:, None, None]
    im = Image.fromarray((np.array(NAVY_TOP) * (1 - tt) + np.array(NAVY_BOT) * tt).repeat(W, 1).astype(np.uint8)).copy()
    d = ImageDraw.Draw(im)
    def ridge(y0, amp, seed):
        r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 4); xs = np.arange(0, W + 4, 4)
        y = y0 - amp * (0.5 * np.sin(xs / 210 + ph[0]) + 0.3 * np.sin(xs / 83 + ph[1]) + 0.15 * np.sin(xs / 37 + ph[2]) + 0.05 * np.sin(xs / 13 + ph[3]))
        return [(0, H)] + list(zip(xs.tolist(), y.tolist())) + [(W, H)]
    if kind in ("road", "village"):
        for y0, amp, c, sd in [(820, 160, (24, 58, 96), 1), (980, 190, (16, 44, 76), 2), (1180, 220, (10, 32, 58), 3)][: 3 if kind == "road" else 2]:
            d.polygon(ridge(y0, amp, sd), fill=c)
    if kind == "road":       # đường đèo uốn lượn về phía chân trời, chấm vàng = điểm đến
        vx, vy = W * 0.58, 1050; L, R, M = [], [], []
        for i in range(101):
            u = i / 100; y = vy + (H - vy) * u ** 1.6
            cx = vx + 260 * np.sin(u * 5.2) * u + (W * 0.45 - vx) * u ** 2; hw = 6 + 520 * u ** 1.8
            L.append((cx - hw, y)); R.append((cx + hw, y)); M.append((cx, y))
        d.polygon(L + R[::-1], fill=(30, 66, 104))
        for i in range(0, 100, 6):
            d.line([M[i], M[min(i + 3, 100)]], fill=(142, 220, 248), width=max(1, int(2 + 10 * (i / 100) ** 1.8)))
        d.ellipse([vx - 10, vy - 32, vx + 10, vy - 12], fill=(253, 222, 114)); d.line([(vx, vy - 12), (vx, vy)], fill=(253, 222, 114), width=3)
    if kind == "village":    # đồi chè + nhà sàn, cửa sổ sáng
        for k, (cx, cy, rx, ry) in enumerate([(250, 1250, 520, 260), (900, 1300, 560, 280), (560, 1420, 700, 300)]):
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry * 2], fill=(12 + 4 * k, 36 + 5 * k, 62 + 6 * k))
            for j in range(1, 9):
                d.arc([cx - rx + j * 30, cy - ry + j * 30, cx + rx - j * 30, cy + ry * 2 - j * 10], 200, 340, fill=(28 + 4 * k, 62 + 5 * k, 96 + 6 * k), width=3)
        glow = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(glow)
        for (hx, hy, s) in [(150, 1560, 1.0), (430, 1500, 0.8), (760, 1590, 1.1), (1010, 1520, 0.85)]:
            w_, h_ = 260 * s, 120 * s
            d.polygon([(hx - 30 * s, hy), (hx + w_ / 2, hy - 110 * s), (hx + w_ + 30 * s, hy)], fill=(6, 20, 38))
            d.rectangle([hx, hy, hx + w_, hy + h_], fill=(8, 24, 44))
            for px in range(5): d.line([(hx + px * w_ / 4, hy + h_), (hx + px * w_ / 4, hy + h_ + 70 * s)], fill=(8, 24, 44), width=int(8 * s))
            for wx in range(2):
                x0 = hx + w_ * (0.2 + 0.45 * wx); box = [x0, hy + 35 * s, x0 + 40 * s, hy + 75 * s]
                gd.rectangle(box, fill=255); d.rectangle(box, fill=(253, 230, 160))
        d.rectangle([0, 1760, W, H], fill=(4, 14, 28))
        im = Image.composite(Image.new("RGB", (W, H), (140, 120, 70)), im, glow.filter(ImageFilter.GaussianBlur(28)).point(lambda p: int(p * 0.35)))
    if kind == "map":        # bản đồ phố + ghim vị trí vàng có vòng sóng (dùng cho cảnh địa chỉ)
        for i in range(-2, 14):
            d.line([(0, 140 * i + 60), (W, 140 * i + 260)], fill=(20, 58, 96), width=6)
            d.line([(120 * i + 40, 0), (120 * i - 160, H)], fill=(20, 58, 96), width=4)
        d.line([(-50, 1500), (400, 1250), (760, 1180), (1300, 900)], fill=(36, 84, 128), width=26, joint="curve")
        px, py = W * 0.62, 1240
        for r_, c_ in [(260, (30, 70, 110)), (180, (44, 92, 136)), (110, (70, 120, 160))]:
            d.ellipse([px - r_, py - r_ * 0.45, px + r_, py + r_ * 0.45], outline=c_, width=5)
        d.ellipse([px - 46, py - 170, px + 46, py - 78], fill=(255, 224, 107))
        d.polygon([(px - 40, py - 112), (px + 40, py - 112), (px, py)], fill=(255, 224, 107))
        d.ellipse([px - 17, py - 141, px + 17, py - 107], fill=(8, 36, 66))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.clip(1.1 - 0.55 * (((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2), 0.35, 1)[..., None]
    a = a * v + rng.normal(0, 4, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(dst); return dst
