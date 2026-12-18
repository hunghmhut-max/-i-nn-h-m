"""Cửa sổ chính VideoStudio Offline."""
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPlainTextEdit,
                               QProgressBar, QSplitter, QTabWidget, QVBoxLayout, QWidget)

from .. import __version__
from ..core import media
from ..core.paths import asset
from .common import Bus
from .neon_tab import NeonTab
from .news_tab import NewsTab
from .tools_tab import ToolsTab

QSS = """
* { font-size: 13px; }
QMainWindow, QWidget { background: #16161d; color: #e8e8ee; }
QGroupBox { border: 1px solid #2d2d3a; border-radius: 8px; margin-top: 14px; padding: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #ff5fae; font-weight: 600; }
QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QListWidget, QTableWidget {
  background: #1f1f29; border: 1px solid #33334a; border-radius: 5px; padding: 3px; selection-background-color: #ff2e96; }
QTableWidget { gridline-color: #2d2d3a; }
QHeaderView::section { background: #262633; color: #c9c9d6; border: none; padding: 4px; }
QPushButton { background: #2a2a38; border: 1px solid #3a3a50; border-radius: 6px; padding: 6px 10px; }
QPushButton:hover { background: #343447; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #ff2e96, stop:1 #d628c8);
  border: none; color: white; font-weight: 700; font-size: 15px; padding: 10px; }
QPushButton#primary:disabled { background: #555; }
QTabWidget::pane { border: 1px solid #2d2d3a; border-radius: 6px; }
QTabBar::tab { background: #1f1f29; padding: 8px 16px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 2px; }
QTabBar::tab:selected { background: #2e2e40; color: #ff5fae; font-weight: 600; }
QProgressBar { border: 1px solid #33334a; border-radius: 5px; text-align: center; background: #1f1f29; }
QProgressBar::chunk { background: #ff2e96; border-radius: 4px; }
"""


class Main(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"VideoStudio Offline {__version__} — dựng video dọc 9:16")
        ico = asset("icon.png")
        if os.path.exists(ico):
            self.setWindowIcon(QIcon(ico))
        self.bus = Bus()
        central = QWidget()
        v = QVBoxLayout(central)
        split = QSplitter(Qt.Vertical)
        tabs = QTabWidget()
        self.neon = NeonTab(self.bus)
        self.news = NewsTab(self.bus)
        self.tools = ToolsTab(self.bus)
        tabs.addTab(self.neon, "🎙  Talking-head · CEO Neon")
        tabs.addTab(self.news, "📊  Bản tin số liệu · EditVideoPro / VideoMedic")
        tabs.addTab(self.tools, "🧰  Công cụ")
        self.tabs = tabs
        split.addWidget(tabs)
        bottom = QWidget()
        bv = QVBoxLayout(bottom)
        bv.setContentsMargins(0, 0, 0, 0)
        hb = QHBoxLayout()
        self.status = QLabel("Sẵn sàng")
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFormat("%p%")
        hb.addWidget(self.status)
        hb.addWidget(self.bar, 1)
        bv.addLayout(hb)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFont("Consolas" if sys.platform == "win32" else "Monospace", 9))
        bv.addWidget(self.log)
        split.addWidget(bottom)
        split.setSizes([760, 140])
        v.addWidget(split)
        self.setCentralWidget(central)
        self.bus.log.connect(self.add_log)
        self.bus.progress.connect(lambda x: self.bar.setValue(int(x * 1000)))
        self.bus.busy.connect(self.set_busy)
        self.resize(1500, 950)
        self.check_ffmpeg()

    def add_log(self, s):
        self.log.appendPlainText(s.rstrip())
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def set_busy(self, b):
        self.status.setText("⏳ Đang xử lý…" if b else "Sẵn sàng")
        for btn in (self.neon.render_btn, self.news.render_btn):
            btn.setEnabled(not b)
        if b:
            self.bar.setValue(0)

    def check_ffmpeg(self):
        try:
            p = media.ffmpeg()
            self.add_log(f"ffmpeg: {p}")
        except media.FFmpegMissing as e:
            QMessageBox.warning(self, "Thiếu ffmpeg", str(e))


def run():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("VideoStudio.Offline")
        except Exception:
            pass
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("VideoStudio Offline")
    app.setStyleSheet(QSS)
    w = Main()
    w.show()
    sys.exit(app.exec())
