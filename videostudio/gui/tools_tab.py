"""Tab 3 — Công cụ: tách nền logo, nhạc nền, nền minh hoạ, phụ đề SRT, giọng offline."""
import os

from PySide6.QtWidgets import (QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

from .. import transcribe as TR
from ..styles.news import prep, voice as V
from .common import IMAGE_EXT, VIDEO_EXT, PathPicker, Preview, Worker, combo, combo_value, open_path


class ToolsTab(QWidget):
    def __init__(self, bus, parent=None):
        super().__init__(parent)
        self.bus = bus
        self.worker = None
        root = QHBoxLayout(self)
        col = QVBoxLayout()
        root.addLayout(col, 1)
        self.pv = Preview(260)
        root.addWidget(self.pv)

        g = QGroupBox("Tách nền trắng của logo → PNG trong suốt")
        f = QFormLayout(g)
        self.logo_in = PathPicker(IMAGE_EXT, placeholder="Ảnh logo nền trắng (JPG/PNG)")
        f.addRow("Logo gốc:", self.logo_in)
        b = QPushButton("Tách nền")
        b.clicked.connect(self.do_logo)
        f.addRow(b)
        col.addWidget(g)

        g = QGroupBox("Nhạc nền nhẹ tự tạo (không lo bản quyền)")
        f = QFormLayout(g)
        hb = QHBoxLayout()
        self.bed_len = QDoubleSpinBox()
        self.bed_len.setRange(10, 600)
        self.bed_len.setValue(90)
        self.bed_len.setSuffix(" s")
        self.bpm = QDoubleSpinBox()
        self.bpm.setRange(60, 160)
        self.bpm.setValue(112)
        self.bpm.setSuffix(" bpm")
        hb.addWidget(self.bed_len)
        hb.addWidget(self.bpm)
        b = QPushButton("Tạo nhạc")
        b.clicked.connect(self.do_bed)
        hb.addWidget(b)
        f.addRow(hb)
        col.addWidget(g)

        g = QGroupBox("Nền minh hoạ tông navy (khi chưa có ảnh thật)")
        f = QFormLayout(g)
        hb = QHBoxLayout()
        self.kind = combo([("plain", "Trơn"), ("road", "Đường đèo"), ("village", "Bản làng đồi chè"), ("map", "Bản đồ + ghim")])
        hb.addWidget(self.kind, 1)
        b = QPushButton("Tạo nền")
        b.clicked.connect(self.do_bg)
        hb.addWidget(b)
        f.addRow(hb)
        col.addWidget(g)

        g = QGroupBox("Phụ đề tiếng Việt (.srt) bằng Whisper offline")
        f = QFormLayout(g)
        self.srt_in = PathPicker(VIDEO_EXT + ";;Âm thanh (*.mp3 *.wav *.m4a)", placeholder="Video / audio")
        f.addRow("File:", self.srt_in)
        hb = QHBoxLayout()
        self.wmodel = combo([("small", "small"), ("base", "base"), ("medium", "medium")])
        hb.addWidget(self.wmodel)
        b = QPushButton("Tạo phụ đề")
        b.clicked.connect(self.do_srt)
        hb.addWidget(b)
        f.addRow(hb)
        if not TR.available():
            f.addRow(QLabel("<i>Cần gói faster-whisper (bản cài đầy đủ có sẵn).</i>"))
        col.addWidget(g)

        g = QGroupBox("Giọng đọc offline VAIS1000")
        f = QFormLayout(g)
        self.vstat = QLabel()
        self._vstat()
        f.addRow(self.vstat)
        hb = QHBoxLayout()
        b = QPushButton("Tải giọng (1 lần, cần mạng)")
        b.clicked.connect(self.do_dl)
        hb.addWidget(b)
        b = QPushButton("Mở thư mục giọng")
        b.clicked.connect(lambda: open_path(os.path.dirname(V.piper_model_path() or "") or __import__(
            "videostudio.core.paths", fromlist=["user_dir"]).user_dir("voices")))
        hb.addWidget(b)
        f.addRow(hb)
        col.addWidget(g)
        col.addStretch(1)

    def _vstat(self):
        p = V.piper_model_path()
        self.vstat.setText(("✔ Đã có: " + os.path.basename(p)) if p else
                           "Chưa có mô hình giọng. Bấm tải (≈65MB) — hoặc chép thư mục 'vits-piper-vi_VN-vais1000-medium' vào thư mục giọng.")

    def _start(self, fn, on_done=None):
        if self.worker and self.worker.isRunning():
            return
        self.worker = Worker(fn, self)
        self.worker.log.connect(self.bus.log.emit)
        self.worker.progress.connect(self.bus.progress.emit)
        self.bus.busy.emit(True)
        self.worker.finished.connect(lambda: self.bus.busy.emit(False))
        self.worker.failed.connect(lambda e: QMessageBox.critical(self, "Lỗi", e[:1500]))
        if on_done:
            self.worker.done.connect(on_done)
        self.worker.start()

    def _show(self, p):
        from PIL import Image
        self.pv.show_pil(Image.open(p).convert("RGBA").convert("RGB") if not p.endswith(".png") else
                         _on_checker(Image.open(p).convert("RGBA")))
        self.bus.log.emit("Đã lưu: " + p)

    def do_logo(self):
        src = self.logo_in.text()
        if not os.path.exists(src):
            return
        p, _ = QFileDialog.getSaveFileName(self, "Lưu logo", os.path.splitext(src)[0] + "_trong_suot.png", "PNG (*.png)")
        if p:
            self._start(lambda log, prog: prep.logo(src, p), self._show)

    def do_bed(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lưu nhạc", "nhac_nen.wav", "WAV (*.wav)")
        if p:
            d, b = self.bed_len.value(), self.bpm.value()
            self._start(lambda log, prog: prep.bed(p, d, b), lambda r: self.bus.log.emit("Đã lưu: " + p))

    def do_bg(self):
        k = combo_value(self.kind)
        p, _ = QFileDialog.getSaveFileName(self, "Lưu nền", f"nen_{k}.png", "PNG (*.png)")
        if p:
            self._start(lambda log, prog: prep.bg(k, p), self._show)

    def do_srt(self):
        src = self.srt_in.text()
        if not os.path.exists(src) or not TR.available():
            QMessageBox.warning(self, "Không chạy được", "Chọn file và cần có faster-whisper.")
            return
        m = combo_value(self.wmodel)

        def job(log, prog):
            segs = TR.transcribe(src, m, log, prog)
            out = os.path.splitext(src)[0] + ".srt"
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(TR.to_srt(segs))
            return out
        self._start(job, lambda out: (self.bus.log.emit("Đã lưu phụ đề: " + out), open_path(os.path.dirname(out))))

    def do_dl(self):
        self._start(lambda log, prog: V.download_piper(log, prog), lambda r: self._vstat())


def _on_checker(im):
    from PIL import Image, ImageDraw
    bg = Image.new("RGB", im.size, (200, 200, 200))
    d = ImageDraw.Draw(bg)
    s = 16
    for y in range(0, im.height, s):
        for x in range(0, im.width, s):
            if (x // s + y // s) % 2:
                d.rectangle([x, y, x + s, y + s], fill=(240, 240, 240))
    bg.paste(im, (0, 0), im)
    return bg
