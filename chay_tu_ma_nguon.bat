@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo Chua co Python. Cai tu https://www.python.org/downloads/ (tick "Add python to PATH") & pause & exit /b 1)
where ffmpeg >nul 2>nul || (echo Chua co ffmpeg. Dang cai bang winget... & winget install -e --id Gyan.FFmpeg)
if not exist .venv (
  python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\pip install -r requirements.txt
)
start "" .venv\Scripts\pythonw run_app.py
