"""Đường dẫn tài nguyên (chạy từ mã nguồn hoặc từ bản đóng gói PyInstaller) và thư mục dữ liệu người dùng."""
import os
import sys

PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_dir(*parts):
    base = getattr(sys, "_MEIPASS", None)
    if base:
        cand = os.path.join(base, "videostudio", *parts)
        if os.path.exists(cand):
            return cand
        return os.path.join(base, *parts)
    return os.path.join(PKG_DIR, *parts)


def asset(*parts):
    return resource_dir("assets", *parts)


def user_dir(*parts):
    """Thư mục lưu mô hình giọng, cấu hình... (~/.videostudio hoặc %APPDATA%/VideoStudio)."""
    if sys.platform == "win32":
        base = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "VideoStudio")
    else:
        base = os.path.join(os.path.expanduser("~"), ".videostudio")
    p = os.path.join(base, *parts)
    os.makedirs(p if not os.path.splitext(p)[1] else os.path.dirname(p), exist_ok=True)
    return p
