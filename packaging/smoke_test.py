"""Kiểm tra nhanh 2 bộ dựng (chạy trong CI trước khi đóng gói)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
from videostudio.core import media  # noqa: E402
from videostudio.styles.neon import render as neon, silence  # noqa: E402
from videostudio.styles.news import render as news  # noqa: E402

d = tempfile.mkdtemp()
raw = os.path.join(d, "raw.mp4")
media.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6",
           "-f", "lavfi", "-i", "sine=f=300:d=6", "-af", "volume=enable='between(t,2,3)':volume=0",
           "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", raw])
segs, dur = silence.cut_silence(raw, -35, 0.3)
print("segments", segs)
out = neon.render({"input": raw, "segments": segs, "title": {"white": "Thử ", "pink": "tiếng Việt"},
                   "overlays": [{"top": "DÒNG NHỎ", "big": "XÂY KÊNH", "start": 0.5, "end": 2.0}], "sfx": True},
                  os.path.join(d, "neon.mp4"))
assert media.duration(out) > 3, "neon quá ngắn"
plan = {"theme": "medic", "sfx": True, "scenes": [
    {"dur": 2.0, "bg": os.path.abspath("test_bg.png") if os.path.exists("test_bg.png") else None, "layout": "split",
     "elements": [{"type": "bignum", "text": "28/11", "at": 0.3}, {"type": "card", "label": "ĐỊA ĐIỂM", "text": "Phòng khám *Mộc Châu*"}]},
    {"dur": 1.5, "elements": [{"type": "bars", "text": "A = 248 tỷ = 248 !; B = 296 tỷ = 296"}]}]}
if os.path.exists("vo.wav"):
    plan["voice"] = os.path.abspath("vo.wav")
out = news.render(plan, os.path.join(d, "news.mp4"))
assert abs(media.duration(out) - 3.5) < 0.3, media.duration(out)
print("SMOKE OK")
