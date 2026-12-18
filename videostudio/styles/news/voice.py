"""Giọng đọc + mốc thời gian từng dòng (marks) cho storyboard.

Cách lấy giọng:
  1. split_recorded(): file giọng có sẵn (Vbee 'HN - Minh Quân', tự thu âm...) — mỗi dòng kịch bản là 1 câu,
     tự tách theo khoảng lặng dài nhất, rút lặng cho nhịp nhanh (như vbee_vo.py của VideoMedic).
  2. tts_piper(): giọng nữ Bắc VAIS1000 chạy OFFLINE (mô hình tải 1 lần ~80MB, hoặc chọn file .onnx có sẵn).
  3. tts_edge(): giọng Microsoft Hoài My / Nam Minh (cần Internet, gói edge-tts).
  4. estimate(): không có giọng — ước lượng 2,6 từ/giây để căn cảnh.
Kết quả: (đường dẫn wav, marks=[{text,start,end}]) và ghi kèm <wav>.json.
"""
import json
import os
import re
import tarfile
import tempfile
import urllib.request

import numpy as np

from ...core import media
from ...core.paths import user_dir

SR = 24000
WIN = 240
PIPER_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-vi_VN-vais1000-medium.tar.bz2"


def read_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip()]


def _trim(y, th=0.01, pre=360, post=720):
    k = np.where(np.abs(y) > th)[0]
    return y[max(k[0] - pre, 0): k[-1] + post] if len(k) else y


def _squeeze(y, max_pause, th=0.008):
    m = len(y) // WIN
    if m < 3:
        return y
    fr = y[:m * WIN].reshape(m, WIN)
    q = np.sqrt((fr ** 2).mean(1)) < th
    keep = np.ones(m, bool)
    mf = max(1, int(max_pause * SR / WIN))
    k = 0
    while k < m:
        if q[k]:
            j = k
            while j < m and q[j]:
                j += 1
            if j - k > mf:
                keep[k + mf // 2: j - (mf - mf // 2)] = False
            k = j
        else:
            k += 1
    return np.concatenate([fr[keep].reshape(-1), y[m * WIN:]])


def _assemble(chunks, lines, out, gap, gap_comma, meta):
    buf, marks, t = [], [], 0.0
    for x, s in zip(chunks, lines):
        d = len(x) / SR
        marks.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        buf.append(x)
        g = gap if re.search(r"[.!?…\"”]$", s) else gap_comma
        buf.append(np.zeros(int(g * SR), np.float32))
        t += d + g
    media.write_wav(out, np.concatenate(buf) if buf else np.zeros(1, np.float32), SR)
    meta = dict(meta, marks=marks)
    with open(out + ".json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return out, marks


def split_recorded(audio, lines, out, gap=0.16, gap_comma=0.08, max_pause=0.17, log=print):
    """File giọng đọc liền (mỗi dòng = 1 câu, giữa các câu ngừng rõ) -> tách đúng số dòng + rút lặng."""
    x = media.pcm(audio, SR)
    n = len(x) // WIN
    rms = np.sqrt((x[:n * WIN].reshape(n, WIN) ** 2).mean(1))
    th = max(0.008, float(np.percentile(rms, 30)) * 1.5)
    q = rms < th
    runs, i = [], 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]:
                j += 1
            if i > 5 and j < n - 5:
                runs.append((i * WIN / SR, (j - i) * WIN / SR))
            i = j
        else:
            i += 1
    runs.sort(key=lambda r: -r[1])
    need = len(lines) - 1
    if len(runs) < need:
        raise RuntimeError(f"Chỉ thấy {len(runs)} khoảng lặng nhưng kịch bản có {len(lines)} dòng. "
                           "Kiểm tra kịch bản đúng y như file giọng (mỗi câu 1 dòng), khi thu âm ngừng ~1 giây giữa các câu.")
    picked = sorted(runs[:need])
    if picked:
        nxt = runs[need][1] if len(runs) > need else 0
        log(f"Ranh giới câu ngắn nhất {min(d for _, d in picked):.2f}s; khoảng lặng kế tiếp {nxt:.2f}s")
    cuts = [0.0] + [s + d / 2 for s, d in picked] + [len(x) / SR]
    chunks = [_squeeze(_trim(x[int(cuts[k] * SR): int(cuts[k + 1] * SR)]), max_pause) for k in range(len(lines))]
    return _assemble(chunks, lines, out, gap, gap_comma, {"voice": "recorded", "source": os.path.basename(audio)})


# ---------------- Piper (offline) ----------------
def piper_model_path():
    from ...core.paths import asset
    for d in (user_dir("voices"), asset("voices")):
        found = _find_onnx(d)
        if found:
            return found
    return None


def _find_onnx(d):
    if not os.path.isdir(d):
        return None
    for root, _, files in os.walk(d):
        for f in files:
            if f.endswith(".onnx") and os.path.exists(os.path.join(root, f + ".json")):
                return os.path.join(root, f)
    return None


def download_piper(log=print, progress=None):
    d = user_dir("voices")
    tmp = os.path.join(d, "vais1000.tar.bz2")
    log("Đang tải giọng VAIS1000 (~65MB, chỉ 1 lần)...")

    def hook(b, bs, total):
        if progress and total > 0:
            progress(min(1.0, b * bs / total))
    urllib.request.urlretrieve(PIPER_URL, tmp, hook)
    with tarfile.open(tmp, "r:bz2") as tf:
        tf.extractall(d, filter="data") if hasattr(tarfile, "data_filter") else tf.extractall(d)
    os.remove(tmp)
    return piper_model_path()


_piper = {}


def _piper_say(text, model, speed):
    try:
        import piper_tts as pp
    except ImportError:
        import piper as pp
    PiperVoice = pp.PiperVoice
    SynthesisConfig = getattr(pp, "SynthesisConfig", None)
    if model not in _piper:
        _piper[model] = PiperVoice.load(model, config_path=model + ".json")
    v = _piper[model]
    if SynthesisConfig:
        ch = list(v.synthesize(text, syn_config=SynthesisConfig(length_scale=1 / speed)))
        y = np.concatenate([c.audio_float_array for c in ch]).astype(np.float32)
    else:  # piper-tts cũ
        import io
        import wave
        bio = io.BytesIO()
        with wave.open(bio, "wb") as w:
            v.synthesize(text, w, length_scale=1 / speed)
        bio.seek(0)
        with wave.open(bio) as w:
            y = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    sr = v.config.sample_rate
    if sr != SR:
        idx = np.arange(0, len(y), sr / SR)
        y = np.interp(idx, np.arange(len(y)), y).astype(np.float32)
    return y


def tts_piper(lines, out, speed=1.0, model=None, gap=0.30, gap_comma=0.12, max_pause=0.2, log=print, progress=None):
    model = model or piper_model_path() or download_piper(log)
    chunks = []
    for i, s in enumerate(lines):
        chunks.append(_squeeze(_trim(_piper_say(s, model, speed)), max_pause))
        if progress:
            progress((i + 1) / len(lines))
    return _assemble(chunks, lines, out, gap, gap_comma, {"voice": "vais1000", "speed": speed})


# ---------------- Microsoft edge-tts (online) ----------------
EDGE = {"hoaimy": "vi-VN-HoaiMyNeural", "namminh": "vi-VN-NamMinhNeural"}


def tts_edge(lines, out, voice="hoaimy", speed=1.0, gap=0.2, gap_comma=0.08, max_pause=0.18, log=print, progress=None):
    import asyncio
    import edge_tts
    rate = f"{round((speed - 1) * 100):+d}%"
    chunks = []
    for i, s in enumerate(lines):
        f = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
        asyncio.run(edge_tts.Communicate(s, EDGE[voice], rate=rate).save(f))
        x = media.pcm(f, SR)
        os.remove(f)
        chunks.append(_squeeze(_trim(x), max_pause))
        if progress:
            progress((i + 1) / len(lines))
    return _assemble(chunks, lines, out, gap, gap_comma, {"voice": voice, "speed": speed})


def estimate(lines, wps=2.6, gap=0.25):
    marks, t = [], 0.0
    for s in lines:
        d = max(0.8, len(s.split()) / wps)
        marks.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        t += d + gap
    return None, marks


def pad(wav, seconds, out):
    media.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"apad=pad_dur={seconds}", out])
    return out
