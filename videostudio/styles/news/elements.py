"""Lớp đồ hoạ kiểu 'data-news' (EditVideoPro / VideoMedic) -> PNG trong suốt full khung.
Loại: kicker, headline, bignum, tag, card, alert, statrow, bars, source, logo.
Trong headline/card: *cụm* -> tô màu nhấn. color: "accent"|"red"|"sun" (màu nhấn), "sky"|"line", "white".
"""
import re
import unicodedata

from PIL import Image, ImageDraw

from ...core.fonts import font as F

MX = 70
TYPES = ["kicker", "headline", "bignum", "tag", "card", "alert", "statrow", "bars", "source", "logo"]
TYPE_HELP = {
    "kicker": "Dòng mono nhỏ: ngữ cảnh / nguồn",
    "headline": "Tiêu đề đậm, *cụm* được tô màu nhấn",
    "bignum": "Con số khổng lồ",
    "tag": "Nhãn mono trong khung mảnh",
    "card": "Thẻ viền: Nhãn (mono) + chữ đậm",
    "alert": "Kết luận / CTA (Nền đặc = nền màu nhấn)",
    "statrow": "Số + nhãn bên cạnh",
    "bars": "So sánh thanh ngang. Chữ: 'Tên|ghi chú = 248 tỷ = 248 ; Tên B = 296 tỷ = 296 ; ...' (thêm '!' cuối để tô màu nhấn)",
    "source": "Chip nguồn",
    "logo": "Logo PNG (Chữ = đường dẫn ảnh)",
}
_logo_cache = {}


def _C(th, name, default):
    return {"accent": th["accent"], "red": th["accent"], "sun": th["accent"], "yellow": th["accent"],
            "sky": th["line"], "blue": th["line"], "line": th["line"], "white": th["text"],
            "muted": th["muted"], "grey": th["muted"]}.get(name or "", default)


def mono(d, xy, txt, size, fill, track=0.12):
    f = F("mono", size)
    x, y = xy
    for ch in unicodedata.normalize("NFC", txt.upper()):
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + size * track
    return x - xy[0]


def mono_w(d, txt, size, track=0.12):
    f = F("mono", size)
    return sum(d.textlength(c, font=f) + size * track for c in unicodedata.normalize("NFC", txt.upper()))


def rich_lines(d, txt, f, maxw, hi, base):
    toks = []
    for i, part in enumerate(re.split(r"\*", txt)):
        for j, w in enumerate(part.split()):
            glue = j == 0 and bool(toks) and not part[:1].isspace() and bool(re.match(r"^[,.;:!?…)]", w))
            toks.append((w, hi if i % 2 else base, glue))
    lines, cur, cw = [], [], 0
    sp = d.textlength(" ", font=f)
    for w, c, glue in toks:
        ww = d.textlength(w, font=f)
        if cur and not glue and cw + sp + ww > maxw:
            lines.append(cur)
            cur, cw = [], 0
        cw += (0 if glue or not cur else sp) + ww
        cur.append((w, c, glue))
    if cur:
        lines.append(cur)
    return lines


def draw_rich(d, x, y, txt, f, maxw, lh, hi, base):
    lines = rich_lines(d, txt, f, maxw, hi, base)
    sp = d.textlength(" ", font=f)
    for ln in lines:
        cx = x
        for k, (w, c, glue) in enumerate(ln):
            if k and not glue:
                cx += sp
            d.text((cx, y), w, font=f, fill=c)
            cx += d.textlength(w, font=f)
        y += lh
    return len(lines) * lh


def parse_bars(txt):
    items = []
    for part in txt.split(";"):
        bits = [b.strip() for b in part.split("=")]
        if len(bits) < 2 or not bits[0]:
            continue
        hi = bits[-1].endswith("!")
        num_s = (bits[2] if len(bits) > 2 else bits[1]).rstrip("!")
        num = float(re.sub(r"[^\d.]", "", num_s.replace(",", ".")) or 0)
        items.append({"label": bits[0], "value": bits[1].rstrip("!"), "num": num, "color": "accent" if hi else "white"})
    return items


def _fit(f_kind, txt, size, maxw, d, minsize=40):
    """Thu nhỏ cỡ chữ 1 dòng (bignum/alert/statrow) cho khỏi tràn lề."""
    while size > minsize:
        f = F(f_kind, size)
        l, t, r, b = d.textbbox((0, 0), txt, font=f)
        if r - l <= maxw:
            return f, size
        size = int(size * 0.94)
    return F(f_kind, size), size


def render(el, th, W=1080, H=1920, y=0):
    """Vẽ 1 element tại toạ độ y. Trả về (Image RGBA WxH, chiều cao đã dùng)."""
    s = W / 1080
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    t = el.get("type", "headline")
    x = int(float(el.get("x", MX)) * s)
    maxw = W - x - int(MX * s)
    txt = str(el.get("text", ""))
    ACC, TXT = th["accent"], th["text"]
    sz0 = el.get("size")
    sz0 = float(sz0) if sz0 not in (None, "") else None
    if t == "kicker":
        sz = int((sz0 or 26) * s)
        mono(d, (x, y), txt, sz, _C(th, el.get("color"), th["kicker"]))
        h = int(sz * 1.6)
    elif t == "headline":
        sz = int((sz0 or 72) * s)
        h = draw_rich(d, x, y, txt, F("bold", sz), maxw, int(sz * 1.12), ACC, TXT)
    elif t == "bignum":
        f, _ = _fit("black", txt, int((sz0 or 190) * s), maxw, d)
        c = _C(th, el.get("color"), ACC)
        l, tp, r, b = d.textbbox((0, 0), txt, font=f)
        d.text((x - l, y - tp), txt, font=f, fill=c)
        h = b - tp + int(16 * s)
    elif t == "tag":
        sz = int((sz0 or 24) * s)
        p = int(14 * s)
        w = mono_w(d, txt, sz)
        c = _C(th, el.get("color"), th["kicker"])
        d.rectangle([x, y, x + w + 2 * p, y + sz + 2 * p], fill=th["tagfill"], outline=c, width=max(2, int(2 * s)))
        mono(d, (x + p, y + p - int(2 * s)), txt, sz, c)
        h = sz + 2 * p
    elif t == "card":
        k = el.get("label", "")
        sz = int((sz0 or 60) * s)
        ks = int(24 * s)
        p = int(26 * s)
        c = _C(th, el.get("color"), th["line"])
        f = F("bold", sz)
        inner = int(maxw - 2 * p)
        th_ = len(rich_lines(d, txt, f, inner, ACC, TXT)) * int(sz * 1.12)
        bh = p + (ks + int(14 * s) if k else 0) + th_ + p
        d.rectangle([x, y, x + maxw, y + bh], fill=th["boxfill"], outline=c, width=max(2, int(3 * s)))
        if th.get("card_bar"):
            d.rectangle([x, y, x + int(8 * s), y + bh], fill=c)
        yy = y + p
        if k:
            mono(d, (x + p, yy), k, ks, th["muted"])
            yy += ks + int(14 * s)
        draw_rich(d, x + p, yy, txt, f, inner, int(sz * 1.12), ACC, TXT)
        h = bh
    elif t == "alert":
        p = int(18 * s)
        f, _ = _fit("bold", txt, int((sz0 or 54) * s), maxw - 2 * p, d)
        l, tp, r, b = d.textbbox((0, 0), txt, font=f)
        w = r - l
        box = [x, y, x + w + 2 * p, y + (b - tp) + 2 * p]
        if el.get("fill"):
            d.rectangle(box, fill=ACC)
            c = th["alert_fill_text"]
        else:
            d.rectangle(box, fill=th["boxfill"], outline=ACC, width=max(3, int(4 * s)))
            c = ACC
        d.text((x + p - l, y + p - tp), txt, font=f, fill=c)
        h = (b - tp) + 2 * p
    elif t == "statrow":
        lf = F("semi", int(42 * s))
        lab = el.get("label", "")
        f, _ = _fit("black", txt, int((sz0 or 120) * s), maxw - int(d.textlength(lab, font=lf)) - int(40 * s), d)
        c = _C(th, el.get("color"), ACC if th.get("card_bar") else TXT)
        l, tp, r, b = d.textbbox((0, 0), txt, font=f)
        d.text((x - l, y - tp), txt, font=f, fill=c)
        d.text((x + (r - l) + int(40 * s), y + (b - tp) // 2 - int(27 * s)), lab, font=lf, fill=TXT)
        h = b - tp + int(10 * s)
    elif t == "bars":
        items = el.get("items") or parse_bars(txt)
        if not items:
            return im, 0
        vmax = max(i["num"] for i in items) or 1
        yy = y
        lf = F("semi", int(36 * s))
        vf = F("black", int(46 * s))
        for it in items:
            c = _C(th, it.get("color"), TXT)
            nm, _, note = it["label"].partition("|")
            d.text((x, yy), nm, font=lf, fill=TXT)
            if note:
                d.text((x + d.textlength(nm, font=lf), yy), " " + note, font=lf, fill=th["muted"])
            yy += int(52 * s)
            bw = int((maxw - 200 * s) * it["num"] / vmax)
            d.rectangle([x, yy, x + max(bw, 4), yy + int(26 * s)], fill=c)
            vt = str(it["value"])
            vw = d.textlength(vt, font=vf)
            d.text((x + maxw - vw, yy - int(20 * s)), vt, font=vf, fill=c)
            yy += int(70 * s)
        h = yy - y
    elif t == "source":
        sz = int(20 * s)
        p = int(8 * s)
        w = mono_w(d, txt, sz, 0.1)
        d.rectangle([x, y, x + w + 2 * p, y + sz + 2 * p], fill=th["chip"])
        mono(d, (x + p, y + p - int(2 * s)), txt, sz, TXT, 0.1)
        h = sz + 2 * p
    elif t == "logo":
        path = el.get("path") or txt
        if not path:
            return im, 0
        if path not in _logo_cache:
            _logo_cache[path] = Image.open(path).convert("RGBA")
        lg = _logo_cache[path]
        lh = int(float(el.get("h") or sz0 or 160) * s)
        lw = int(lg.width * lh / lg.height)
        lg = lg.resize((lw, lh), Image.LANCZOS)
        al = el.get("align", "left")
        lx = x if al == "left" else (W - lw) // 2 if al == "center" else W - int(MX * s) - lw
        im.alpha_composite(lg, (lx, y))
        h = lh
    else:
        raise ValueError("Loại element lạ: " + t)
    return im, h
