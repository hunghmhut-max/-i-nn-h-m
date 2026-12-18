"""Font kèm theo app (Inter, Inter Display, Liberation Mono — đủ dấu tiếng Việt)."""
import os
from functools import lru_cache

from PIL import ImageFont

from .paths import asset

FILES = {
    "black": ["InterDisplay-Black.otf", "Inter-Black.otf"],
    "bold": ["InterDisplay-ExtraBold.otf", "Inter-ExtraBold.otf"],
    "semi": ["InterDisplay-SemiBold.otf", "Inter-SemiBold.otf"],
    "inter-black": ["Inter-Black.otf"],
    "inter-xbold": ["Inter-ExtraBold.otf"],
    "mono": ["LiberationMono-Regular.ttf"],
}
SYSTEM_FALLBACK = [
    "C:/Windows/Fonts/arialbd.ttf", "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


@lru_cache(maxsize=256)
def font(kind, size):
    for name in FILES.get(kind, []):
        p = asset("fonts", name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    for p in SYSTEM_FALLBACK:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()
