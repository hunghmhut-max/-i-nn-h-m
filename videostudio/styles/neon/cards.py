"""Style CEO neon hồng: thẻ chữ (card / badge / text) và thanh tiêu đề cố định. Trả về ảnh PIL RGBA."""
from PIL import Image, ImageDraw, ImageFilter

from ...core.fonts import font

PINK = (255, 46, 150)
PINK2 = (214, 40, 200)
WHITE = (255, 255, 255)
DARK = (24, 10, 22, 235)
STYLES = ["card", "badge", "text"]


def _grad_text(txt, f, c1=PINK, c2=PINK2):
    l, t, r, b = f.getbbox(txt)
    w, h = r - l + 4, b - t + 4
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((-l + 2, -t + 2), txt, font=f, fill=255)
    g = Image.new("RGBA", (w, h))
    dg = ImageDraw.Draw(g)
    for x in range(w):
        k = x / max(w - 1, 1)
        dg.line([(x, 0), (x, h)], fill=tuple(int(c1[i] * (1 - k) + c2[i] * k) for i in range(3)) + (255,))
    g.putalpha(mask)
    return g


def _solid_text(txt, f, col=WHITE):
    l, t, r, b = f.getbbox(txt)
    im = Image.new("RGBA", (r - l + 4, b - t + 4))
    ImageDraw.Draw(im).text((-l + 2, -t + 2), txt, font=f, fill=col + (255,))
    return im


def make_card(top="", big="", style="card", w=1080, big_size=96, top_size=46):
    """Thẻ neon: dòng nhỏ trắng ở trên + dòng to hồng gradient phát sáng."""
    s = w / 1080
    top_im = _solid_text(top.upper(), font("inter-xbold", int(top_size * s))) if top else None
    big_im = _grad_text(big.upper(), font("inter-black", int(big_size * s))) if big else None
    parts = [p for p in (top_im, big_im) if p]
    if not parts:
        return Image.new("RGBA", (2, 2), (0, 0, 0, 0))
    gap = int(10 * s)
    cw = max(p.width for p in parts)
    ch = sum(p.height for p in parts) + gap * (len(parts) - 1)
    pad = int(36 * s) if style != "text" else int(20 * s)
    W, H = cw + 2 * pad, ch + 2 * pad
    M = int(40 * s)
    canvas = Image.new("RGBA", (W + 2 * M, H + 2 * M), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    R = int(28 * s)
    if style in ("card", "badge"):
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle([M, M, M + W, M + H], R, outline=PINK + (255,), width=int(10 * s))
        canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * s)))
        fill = DARK if style == "card" else PINK + (255,)
        d.rounded_rectangle([M, M, M + W, M + H], R, fill=fill, outline=PINK + (255,), width=max(3, int(4 * s)))
        if style == "badge" and big_im is not None:   # badge nền hồng -> chữ to màu trắng cho đọc được
            big_im = _solid_text(big.upper(), font("inter-black", int(big_size * s)))
            parts = [p for p in (top_im, big_im) if p]
    else:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        y = M + pad
        for p in parts:
            blk = Image.new("RGBA", p.size, (0, 0, 0, 200))
            blk.putalpha(p.getchannel("A"))
            sh.alpha_composite(blk, (M + pad + (cw - p.width) // 2, y))
            y += p.height + gap
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * s)))
    y = M + pad
    for p in parts:
        if p is big_im and style != "badge":
            canvas.alpha_composite(p.copy().filter(ImageFilter.GaussianBlur(12 * s)), (M + pad + (cw - p.width) // 2, y))
        canvas.alpha_composite(p, (M + pad + (cw - p.width) // 2, y))
        y += p.height + gap
    return canvas


def title_bar(white, pink, W=1080):
    """Thanh tiêu đề trên cùng: chữ trắng + cụm hồng, nền tối, vạch hồng phát sáng ở đáy."""
    s = W / 1080
    f = font("inter-xbold", int(40 * s))
    Hb = int(100 * s)
    im = Image.new("RGBA", (W, Hb + int(24 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, Hb], fill=(12, 6, 12, 240))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle([0, Hb - 3 * s, W, Hb + 3 * s], fill=PINK + (255,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(8 * s)))
    d.rectangle([0, Hb - 2 * s, W, Hb], fill=PINK + (255,))
    # tự thu nhỏ chữ nếu quá dài
    size = int(40 * s)
    while size > 18 and d.textlength(white, font=f) + d.textlength(pink, font=f) > W - 60 * s:
        size -= 2
        f = font("inter-xbold", size)
    tw = d.textlength(white, font=f) + d.textlength(pink, font=f)
    x = (W - tw) / 2
    y = (Hb - size) / 2 - 4 * s
    d.text((x, y), white, font=f, fill="white")
    d.text((x + d.textlength(white, font=f), y), pink, font=f, fill=PINK)
    return im
