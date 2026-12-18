"""Bộ màu cho style 'bản tin số liệu'.
- viettimes: EditVideoPro (đỏ nhấn, nền đen, chữ mono xám)
- medic:     VideoMedic (navy, xanh logo, vàng logo) + logo góc + SFX
"""

THEMES = {
    "viettimes": {
        "name": "EditVideoPro – Đỏ/Đen (data-news)",
        "panel": (17, 17, 17), "tint": "0x000000",
        "line": (200, 200, 200),       # viền card
        "kicker": (190, 190, 190),     # chữ mono kicker / tag
        "accent": (232, 52, 52),       # số lớn, *cụm nhấn*, alert
        "text": (245, 245, 245), "muted": (190, 190, 190),
        "boxfill": (0, 0, 0, 150), "tagfill": None, "chip": (0, 0, 0, 230),
        "card_bar": False, "alert_fill_text": (245, 245, 245),
        "fade": 0.12, "el_fade": 0.22, "slide": 28, "stagger": 0.35,
        "sfx": False, "dim_full": 0.55, "dim_split": 0.15,
    },
    "medic": {
        "name": "VideoMedic – Navy/Vàng (thương hiệu)",
        "panel": (8, 36, 66), "tint": "0x082442",
        "line": (136, 219, 249),
        "kicker": (136, 219, 249),
        "accent": (255, 224, 107),
        "text": (246, 250, 253), "muted": (168, 194, 216),
        "boxfill": (6, 28, 52, 215), "tagfill": (6, 28, 52, 150), "chip": (6, 28, 52, 235),
        "card_bar": True, "alert_fill_text": (8, 36, 66),
        "fade": 0.06, "el_fade": 0.15, "slide": 24, "stagger": 0.30,
        "sfx": True, "dim_full": 0.55, "dim_split": 0.05,
    },
}


def get(name_or_dict):
    if isinstance(name_or_dict, dict):
        base = dict(THEMES["viettimes"])
        base.update({k: (tuple(v) if isinstance(v, list) else v) for k, v in name_or_dict.items()})
        return base
    return THEMES.get(name_or_dict or "viettimes", THEMES["viettimes"])


def hex2rgb(h):
    h = h.lstrip("#").replace("0x", "")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
