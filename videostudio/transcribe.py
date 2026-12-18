"""Chép lời tiếng Việt OFFLINE bằng faster-whisper (tuỳ chọn).
Mô hình tải 1 lần vào thư mục dữ liệu app (~460MB cho 'small'); sau đó chạy không cần mạng.
Có thể chọn thư mục mô hình có sẵn (đã tải trên máy khác) qua tham số model.
"""
from .core.paths import user_dir


def available():
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


def transcribe(path, model="small", log=print, progress=None, word_timestamps=False):
    from faster_whisper import WhisperModel
    log(f"Nạp mô hình Whisper '{model}' (lần đầu sẽ tải về)...")
    m = WhisperModel(model, device="cpu", compute_type="int8", download_root=user_dir("whisper"))
    segs, info = m.transcribe(path, language="vi", vad_filter=True, word_timestamps=word_timestamps)
    out = []
    for s in segs:
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()})
        if progress and info.duration:
            progress(min(1.0, s.end / info.duration))
    return out


def to_srt(segs):
    def ts(t):
        h, r = divmod(t, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    return "\n".join(f"{i + 1}\n{ts(s['start'])} --> {ts(s['end'])}\n{s['text']}\n" for i, s in enumerate(segs))
