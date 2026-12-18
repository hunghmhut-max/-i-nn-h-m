# PyInstaller spec — chạy từ thư mục gốc repo:  pyinstaller packaging/VideoStudio.spec
import os
import sys

from PyInstaller.utils.hooks import collect_all

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
datas = [(os.path.join(ROOT, "videostudio", "assets"), "videostudio/assets")]
binaries = []
hidden = []
for pkg in ("piper_tts", "piper", "onnxruntime", "faster_whisper", "ctranslate2", "av", "tokenizers", "edge_tts"):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hidden += h
    except Exception as e:  # gói tuỳ chọn chưa cài
        print("bỏ qua", pkg, e)

bindir = os.path.join(ROOT, "bin")
if os.path.isdir(bindir):
    for f in os.listdir(bindir):
        binaries.append((os.path.join(bindir, f), "bin"))

a = Analysis([os.path.join(ROOT, "run_app.py")], pathex=[ROOT], binaries=binaries, datas=datas,
             hiddenimports=hidden, excludes=["tkinter", "matplotlib", "scipy", "pandas", "IPython"])
pyz = PYZ(a.pure)
icon = os.path.join(ROOT, "videostudio", "assets", "icon.ico")
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="VideoStudio", console=False,
          icon=icon if sys.platform == "win32" else None, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="VideoStudio", upx=False)
