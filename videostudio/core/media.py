"""Tìm ffmpeg, chạy lệnh không bật cửa sổ console (Windows), đọc thời lượng, giải mã âm thanh."""
import os
import re
import shutil
import subprocess
import sys

import numpy as np

from .paths import resource_dir

_FFMPEG = None
_FFPROBE = None
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW


class FFmpegMissing(RuntimeError):
    pass


def _exe(name):
    ext = ".exe" if sys.platform == "win32" else ""
    for d in (resource_dir("bin"), os.path.join(os.path.dirname(sys.executable), "bin")):
        p = os.path.join(d, name + ext)
        if os.path.isfile(p):
            return p
    p = shutil.which(name)
    if p:
        return p
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg  # tuỳ chọn
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            pass
    return None


def ffmpeg():
    global _FFMPEG
    if _FFMPEG is None:
        _FFMPEG = _exe("ffmpeg")
        if not _FFMPEG:
            raise FFmpegMissing("Không tìm thấy ffmpeg. Bản cài .exe đã kèm sẵn; nếu chạy từ mã nguồn hãy cài ffmpeg "
                                "(Windows: winget install Gyan.FFmpeg).")
    return _FFMPEG


def ffprobe():
    global _FFPROBE
    if _FFPROBE is None:
        _FFPROBE = _exe("ffprobe") or ""
    return _FFPROBE or None


def run(cmd, log=None, **kw):
    """Chạy lệnh; cmd[0] == 'ffmpeg' được thay bằng đường dẫn thật. Lỗi -> RuntimeError kèm stderr."""
    cmd = list(cmd)
    if cmd[0] == "ffmpeg":
        cmd[0] = ffmpeg()
    elif cmd[0] == "ffprobe":
        cmd[0] = ffprobe() or "ffprobe"
    r = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, **kw)
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace")[-3000:]
        raise RuntimeError(f"Lệnh lỗi ({os.path.basename(cmd[0])}):\n{err}")
    return r


def duration(path):
    """Thời lượng (giây) của file media."""
    if ffprobe():
        try:
            out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout
            return float(out.decode().strip())
        except Exception:
            pass
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], capture_output=True, creationflags=NO_WINDOW)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr.decode("utf-8", "replace"))
    if not m:
        raise RuntimeError("Không đọc được thời lượng: " + path)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def video_size(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", path], capture_output=True, creationflags=NO_WINDOW)
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", r.stderr.decode("utf-8", "replace"))
    return (int(m[1]), int(m[2])) if m else None


def pcm(path, sr=24000):
    """Mọi file âm thanh/video -> float32 mono."""
    r = run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"])
    return np.frombuffer(r.stdout, dtype=np.float32)


def write_wav(path, x, sr=24000, channels=1):
    import wave
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes())


def frame_at(path, t, out_png):
    """Trích 1 khung hình tại giây t."""
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path, "-frames:v", "1", out_png])
    return out_png


def concat_list_line(p):
    """Dòng cho file list của concat demuxer (an toàn với đường dẫn Windows / dấu nháy)."""
    p = os.path.abspath(p).replace("\\", "/").replace("'", "'\\''")
    return f"file '{p}'\n"


_VER = None


def ffmpeg_major():
    global _VER
    if _VER is None:
        r = subprocess.run([ffmpeg(), "-version"], capture_output=True, creationflags=NO_WINDOW)
        m = re.search(r"version n?(\d+)", r.stdout.decode("utf-8", "replace"))
        _VER = int(m[1]) if m else 7
    return _VER


def filter_args(fc, tmpdir, name="graph.txt"):
    """-filter_complex an toàn với giới hạn độ dài dòng lệnh Windows (ghi ra file khi dài)."""
    if len(fc) < 6000:
        return ["-filter_complex", fc]
    p = os.path.join(tmpdir, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(fc)
    return (["-/filter_complex", p] if ffmpeg_major() >= 7 else ["-filter_complex_script", p])


def run_progress(cmd, total=None, cb=None):
    """Chạy ffmpeg, gọi cb(0..1) theo 'time=' trong stderr."""
    cmd = list(cmd)
    if cmd[0] == "ffmpeg":
        cmd[0] = ffmpeg()
    if total and cb and "-stats" not in cmd:
        cmd.insert(1, "-stats")
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
    tail, buf = [], b""
    while True:
        ch = p.stderr.read(256)
        if not ch:
            break
        buf += ch
        parts = re.split(rb"[\r\n]", buf)
        buf = parts.pop()
        for ln in parts:
            s = ln.decode("utf-8", "replace")
            if s.strip():
                tail = (tail + [s])[-40:]
            m = re.search(r"time=(\d+):(\d+):([\d.]+)", s)
            if m and total and cb:
                t = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
                cb(min(1.0, t / total))
    p.wait()
    if p.returncode != 0:
        raise RuntimeError("ffmpeg lỗi:\n" + "\n".join(t for t in tail if "time=" not in t)[-3000:])
