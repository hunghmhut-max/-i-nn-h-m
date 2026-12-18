"""Thành phần dùng chung cho giao diện."""
import os
import traceback

from PySide6.QtCore import QObject, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QImage, QPixmap
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QSizePolicy, QTableWidget, QWidget)

VIDEO_EXT = "Video (*.mp4 *.mov *.mkv *.avi *.m4v *.webm);;Tất cả (*.*)"
AUDIO_EXT = "Âm thanh (*.mp3 *.wav *.m4a *.aac *.ogg *.flac);;Tất cả (*.*)"
IMAGE_EXT = "Ảnh (*.png *.jpg *.jpeg *.webp *.bmp);;Tất cả (*.*)"
MEDIA_EXT = "Ảnh/Video (*.png *.jpg *.jpeg *.webp *.mp4 *.mov *.mkv *.m4v);;Tất cả (*.*)"
PROJECT_EXT = "Dự án VideoStudio (*.json)"


class Worker(QThread):
    """Chạy fn(log, progress) ở luồng nền."""
    log = Signal(str)
    progress = Signal(float)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn

    def run(self):
        try:
            res = self.fn(self.log.emit, self.progress.emit)
            self.done.emit(res)
        except Exception as e:  # noqa: BLE001
            self.log.emit(traceback.format_exc())
            self.failed.emit(str(e))


class Bus(QObject):
    """Kênh chung: log + thanh tiến độ + trạng thái bận."""
    log = Signal(str)
    progress = Signal(float)
    busy = Signal(bool)


class PathPicker(QWidget):
    changed = Signal(str)

    def __init__(self, filt="", save=False, placeholder="", dir_mode=False, parent=None):
        super().__init__(parent)
        self.filt, self.save, self.dir_mode = filt, save, dir_mode
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.edit.textChanged.connect(self.changed.emit)
        b = QPushButton("Chọn…")
        b.setFixedWidth(64)
        b.clicked.connect(self.pick)
        x = QPushButton("✕")
        x.setFixedWidth(28)
        x.setToolTip("Bỏ chọn")
        x.clicked.connect(lambda: self.edit.setText(""))
        lay.addWidget(self.edit, 1)
        lay.addWidget(b)
        lay.addWidget(x)

    def pick(self):
        start = os.path.dirname(self.text()) if self.text() else ""
        if self.dir_mode:
            p = QFileDialog.getExistingDirectory(self, "Chọn thư mục", start)
        elif self.save:
            p, _ = QFileDialog.getSaveFileName(self, "Lưu thành", self.text() or start, self.filt)
        else:
            p, _ = QFileDialog.getOpenFileName(self, "Chọn file", start, self.filt)
        if p:
            self.edit.setText(p)

    def text(self):
        return self.edit.text().strip()

    def setText(self, t):
        self.edit.setText(t or "")


class Preview(QLabel):
    """Khung xem trước 9:16."""

    def __init__(self, w=330, parent=None):
        super().__init__(parent)
        self.setFixedSize(w, int(w * 16 / 9))
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background:#0b0b10;border:1px solid #333;border-radius:6px;color:#777")
        self.setText("Xem trước\n9:16")
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def show_pil(self, im):
        im = im.convert("RGB")
        data = im.tobytes("raw", "RGB")
        q = QImage(data, im.width, im.height, im.width * 3, QImage.Format_RGB888).copy()
        self.setPixmap(QPixmap.fromImage(q).scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))


def combo(items, current=None):
    c = QComboBox()
    for it in items:
        if isinstance(it, tuple):
            c.addItem(it[1], it[0])
        else:
            c.addItem(it, it)
    if current is not None:
        set_combo(c, current)
    return c


def set_combo(c, value):
    i = c.findData(value)
    if i < 0:
        i = c.findText(str(value))
    if i >= 0:
        c.setCurrentIndex(i)


def combo_value(c):
    d = c.currentData()
    return d if d is not None else c.currentText()


def open_path(p):
    QDesktopServices.openUrl(QUrl.fromLocalFile(p))


def table_text(t: QTableWidget, r, c):
    w = t.cellWidget(r, c)
    if isinstance(w, QComboBox):
        return combo_value(w)
    it = t.item(r, c)
    return it.text().strip() if it else ""


def num(v, default=None):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return default


def rel_to_abs(d, base, keys):
    """Đường dẫn tương đối trong file dự án -> tuyệt đối."""
    for k in keys:
        v = d.get(k)
        if isinstance(v, str) and v and not os.path.isabs(v) and os.path.exists(os.path.join(base, v)):
            d[k] = os.path.normpath(os.path.join(base, v))
