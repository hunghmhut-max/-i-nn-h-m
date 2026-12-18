"""Tab 1 — Talking-head 'CEO neon hồng': cắt lặng, zoom xen kẽ, thẻ chữ hồng phát sáng, thanh tiêu đề."""
import json
import os
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QSlider, QSplitter, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from .. import transcribe as TR
from ..styles.neon import cards, silence
from ..styles.neon import render as NR
from .common import (AUDIO_EXT, PROJECT_EXT, VIDEO_EXT, PathPicker, Preview, Worker, combo, num, open_path,
                     rel_to_abs, table_text)

COLS = ["Bắt đầu (s)", "Kết thúc (s)", "Dòng nhỏ (trắng)", "Dòng to (hồng)", "Kiểu", "Vị trí X", "Y (px)"]
STYLE_ITEMS = [("card", "Thẻ tối viền hồng"), ("badge", "Badge nền hồng"), ("text", "Chữ trần")]
X_ITEMS = [("right", "Phải"), ("left", "Trái"), ("center", "Giữa")]


def spin(v, lo, hi, step, dec=2, suffix=""):
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setSingleStep(step)
    s.setDecimals(dec)
    s.setValue(v)
    if suffix:
        s.setSuffix(suffix)
    return s


class NeonTab(QWidget):
    def __init__(self, bus, parent=None):
        super().__init__(parent)
        self.bus = bus
        self.segments = []
        self.transcript = []
        self.worker = None
        self.tmp = tempfile.mkdtemp(prefix="vs_neon_")
        self.project_path = None

        root = QHBoxLayout(self)
        split = QSplitter(Qt.Horizontal)
        root.addWidget(split)

        # ---------- cột trái: thiết lập
        left = QWidget()
        lv = QVBoxLayout(left)
        g = QGroupBox("1. Video gốc (người nói trước máy)")
        f = QFormLayout(g)
        self.inp = PathPicker(VIDEO_EXT, placeholder="Chọn video quay thô…")
        f.addRow("Video:", self.inp)
        self.th = spin(-35, -60, -15, 1, 0, " dB")
        self.md = spin(0.30, 0.10, 2.0, 0.05, 2, " s")
        self.zoom = spin(1.15, 1.0, 1.5, 0.01, 2, "×")
        row = QHBoxLayout()
        for lab, w in (("Ngưỡng lặng", self.th), ("Lặng ≥", self.md), ("Zoom xen kẽ", self.zoom)):
            row.addWidget(QLabel(lab))
            row.addWidget(w)
        f.addRow(row)
        b = QPushButton("✂  Cắt khoảng lặng")
        b.clicked.connect(self.do_cut)
        self.cut_info = QLabel("Chưa cắt — nếu bỏ qua, app dùng nguyên video.")
        self.cut_info.setWordWrap(True)
        f.addRow(b, self.cut_info)
        lv.addWidget(g)

        g = QGroupBox("2. Thanh tiêu đề && âm thanh")
        f = QFormLayout(g)
        self.t_white = QLineEdit("Ứng dụng iOS và Android ")
        self.t_pink = QLineEdit("xây kênh cho CEO")
        f.addRow("Phần trắng:", self.t_white)
        f.addRow("Cụm hồng:", self.t_pink)
        self.focus = spin(0.35, 0, 1, 0.05)
        self.focus.setToolTip("Vị trí cắt dọc khi zoom (0 = trên cùng, 1 = dưới cùng). Tăng nếu bị cắt mất cằm, giảm nếu mất đầu.")
        f.addRow("Tâm khung dọc:", self.focus)
        self.music = PathPicker(AUDIO_EXT, placeholder="(tuỳ chọn) nhạc nền, tự hạ dưới giọng")
        f.addRow("Nhạc nền:", self.music)
        self.music_db = spin(-30, -45, -15, 1, 0, " dB")
        f.addRow("Âm lượng nhạc:", self.music_db)
        self.sfx = QCheckBox("Tiếng 'pop' mỗi khi thẻ bật")
        self.hq = QCheckBox("Chất lượng cao (render chậm hơn)")
        f.addRow(self.sfx)
        f.addRow(self.hq)
        lv.addWidget(g)

        g = QGroupBox("3. Lời thoại (tuỳ chọn, offline)")
        v = QVBoxLayout(g)
        hb = QHBoxLayout()
        self.wmodel = combo([("small", "Whisper small (khuyên dùng)"), ("base", "Whisper base (nhanh)"),
                             ("medium", "Whisper medium (chính xác)")])
        bt = QPushButton("🗣  Chép lời")
        bt.clicked.connect(self.do_transcribe)
        hb.addWidget(self.wmodel, 1)
        hb.addWidget(bt)
        v.addLayout(hb)
        self.tlist = QListWidget()
        self.tlist.setToolTip("Nhấp đúp một câu để thêm thẻ chữ đúng lúc câu đó được nói")
        self.tlist.itemDoubleClicked.connect(self.add_from_transcript)
        v.addWidget(self.tlist, 1)
        if not TR.available():
            v.addWidget(QLabel("<i>Chưa có faster-whisper: bản cài đầy đủ đã kèm sẵn; chạy từ mã nguồn thì "
                               "pip install faster-whisper.</i>"))
        lv.addWidget(g, 1)
        split.addWidget(left)

        # ---------- cột giữa: bảng thẻ chữ
        mid = QWidget()
        mv = QVBoxLayout(mid)
        mv.addWidget(QLabel("<b>4. Thẻ chữ theo ý nói</b> — thời gian theo video ĐÃ CẮT; chữ 1–4 từ, IN HOA tự động"))
        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        for c, w in enumerate([80, 80, 170, 170, 140, 80, 70]):
            self.table.setColumnWidth(c, w)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.itemSelectionChanged.connect(self.preview_selected)
        mv.addWidget(self.table, 1)
        hb = QHBoxLayout()
        for txt, fn in (("＋ Thêm thẻ", lambda: self.add_row()), ("⧉ Nhân bản", self.dup_row),
                        ("－ Xoá", self.del_row), ("⇅ Sắp xếp theo thời gian", self.sort_rows)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            hb.addWidget(b)
        mv.addLayout(hb)
        hb = QHBoxLayout()
        for txt, fn in (("📂 Mở dự án", self.load_project), ("💾 Lưu dự án", self.save_project),
                        ("🖼 Xuất PNG cho CapCut", self.export_pngs)):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            hb.addWidget(b)
        mv.addLayout(hb)
        self.render_btn = QPushButton("🎬  RENDER VIDEO")
        self.render_btn.setObjectName("primary")
        self.render_btn.clicked.connect(self.do_render)
        mv.addWidget(self.render_btn)
        split.addWidget(mid)

        # ---------- cột phải: xem trước
        right = QWidget()
        rv = QVBoxLayout(right)
        self.pv = Preview(300)
        rv.addWidget(self.pv, 0, Qt.AlignHCenter)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.sliderReleased.connect(self.preview_slider)
        self.tlabel = QLabel("0.0 s")
        rv.addWidget(self.slider)
        rv.addWidget(self.tlabel, 0, Qt.AlignHCenter)
        b = QPushButton("👁 Xem trước tại thời điểm này")
        b.clicked.connect(self.preview_slider)
        rv.addWidget(b)
        rv.addStretch(1)
        split.addWidget(right)
        split.setSizes([380, 760, 330])

    # ---------------- bảng
    def add_row(self, start=None, end=None, top="", big="CHỮ CHÍNH", style="card", x="right", y=380):
        if start is None:
            last = num(table_text(self.table, self.table.rowCount() - 1, 1), 0) if self.table.rowCount() else 0.5
            start, end = last + 0.3, last + 2.6
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate([f"{start:.2f}", f"{end:.2f}", top, big]):
            self.table.setItem(r, c, QTableWidgetItem(v))
        self.table.setCellWidget(r, 4, combo(STYLE_ITEMS, style))
        self.table.setCellWidget(r, 5, combo(X_ITEMS, x if x in ("left", "right", "center") else "center"))
        self.table.setItem(r, 6, QTableWidgetItem(str(y)))
        self.table.selectRow(r)

    def dup_row(self):
        r = self.table.currentRow()
        if r < 0:
            return
        o = self.row(r)
        self.add_row(o["end"] + 0.2, o["end"] + 2.2, o["top"], o["big"], o["style"], o["x"], o["y"])

    def del_row(self):
        for r in sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(r)

    def sort_rows(self):
        ovs = sorted(self.overlays(), key=lambda o: o["start"])
        self.set_overlays(ovs)

    def row(self, r):
        return {"start": num(table_text(self.table, r, 0), 0), "end": num(table_text(self.table, r, 1), 0),
                "top": table_text(self.table, r, 2), "big": table_text(self.table, r, 3),
                "style": table_text(self.table, r, 4), "x": table_text(self.table, r, 5),
                "y": int(num(table_text(self.table, r, 6), 380))}

    def overlays(self):
        return [self.row(r) for r in range(self.table.rowCount())]

    def set_overlays(self, ovs):
        self.table.setRowCount(0)
        for o in ovs:
            self.add_row(float(o["start"]), float(o["end"]), o.get("top", ""), o.get("big", ""),
                         o.get("style", "card"), o.get("x", "right"), o.get("y", 380))

    # ---------------- plan
    def plan(self):
        return {"input": self.inp.text(), "w": 1080, "h": 1920, "fps": 30,
                "title": {"white": self.t_white.text(), "pink": self.t_pink.text()},
                "segments": self.segments, "overlays": self.overlays(), "focus_y": self.focus.value(),
                "music": self.music.text() or None, "music_db": self.music_db.value(), "sfx": self.sfx.isChecked(),
                "quality": "high" if self.hq.isChecked() else "fast"}

    def total(self):
        if self.segments:
            return silence.total(self.segments)
        try:
            from ..core import media
            return media.duration(self.inp.text())
        except Exception:
            return 0

    # ---------------- hành động
    def _need_input(self):
        if not self.inp.text() or not os.path.exists(self.inp.text()):
            QMessageBox.warning(self, "Thiếu video", "Hãy chọn video gốc trước.")
            return False
        return True

    def _start(self, fn, on_done=None):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "Đang bận", "Đợi việc hiện tại xong đã nhé.")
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

    def do_cut(self):
        if not self._need_input():
            return
        src, th, md, z = self.inp.text(), self.th.value(), self.md.value(), self.zoom.value()

        def job(log, prog):
            log("Đang tìm khoảng lặng…")
            return silence.cut_silence(src, th, md, (1.0, z))

        def done(res):
            self.segments, dur = res
            tot = silence.total(self.segments)
            self.cut_info.setText(f"✔ {len(self.segments)} đoạn · {dur:.1f}s → {tot:.1f}s (bỏ {dur - tot:.1f}s lặng)")
            if len(self.segments) == 1:
                self.cut_info.setText(self.cut_info.text() + "\nChỉ 1 đoạn: thử tăng ngưỡng (vd -30 dB) nếu có nhạc/ồn nền.")
            self.bus.log.emit(self.cut_info.text())
            self._remap_transcript()
        self._start(job, done)

    def do_transcribe(self):
        if not self._need_input():
            return
        if not TR.available():
            QMessageBox.warning(self, "Thiếu Whisper", "Máy chưa có faster-whisper.\nChạy từ mã nguồn: pip install faster-whisper")
            return
        src, model = self.inp.text(), self.wmodel.currentData()

        def done(segs):
            self.transcript = segs
            self._remap_transcript()
            srt = os.path.splitext(src)[0] + ".srt"
            try:
                with open(srt, "w", encoding="utf-8") as fh:
                    fh.write(TR.to_srt(segs))
                self.bus.log.emit("Đã lưu phụ đề: " + srt)
            except OSError:
                pass
        self._start(lambda log, prog: TR.transcribe(src, model, log, prog), done)

    def _remap_transcript(self):
        self.tlist.clear()
        for s in self.transcript:
            t = silence.src_to_cut(self.segments, s["start"] + 0.05) if self.segments else s["start"]
            if t is None:
                t = silence.src_to_cut(self.segments, s["end"] - 0.05) or 0
            it = QListWidgetItem(f"[{t:6.1f}s] {s['text']}")
            it.setData(Qt.UserRole, (t, s))
            self.tlist.addItem(it)

    def add_from_transcript(self, it):
        t, s = it.data(Qt.UserRole)
        words = s["text"].replace(",", " ").split()
        big = " ".join(words[:3]).upper()
        self.add_row(round(t + 0.1, 2), round(t + min(3.0, max(1.5, s["end"] - s["start"])), 2), "", big)

    def preview_at(self, t):
        if not self._need_input():
            return
        try:
            im = NR.preview(self.plan(), t, self.tmp)
            self.pv.show_pil(im)
            self.tlabel.setText(f"{t:.2f} s")
        except Exception as e:  # noqa: BLE001
            self.bus.log.emit(f"Xem trước lỗi: {e}")

    def preview_selected(self):
        r = self.table.currentRow()
        if r < 0 or not self.inp.text():
            return
        o = self.row(r)
        t = (o["start"] + o["end"]) / 2
        tot = self.total() or 1
        self.slider.blockSignals(True)
        self.slider.setValue(int(1000 * t / tot))
        self.slider.blockSignals(False)
        self.preview_at(t)

    def preview_slider(self):
        tot = self.total()
        self.preview_at(tot * self.slider.value() / 1000)

    def do_render(self):
        if not self._need_input():
            return
        base = os.path.splitext(self.inp.text())[0] + "_neon.mp4"
        out, _ = QFileDialog.getSaveFileName(self, "Lưu video", base, "Video MP4 (*.mp4)")
        if not out:
            return
        plan = self.plan()
        self._start(lambda log, prog: NR.render(plan, out, log, prog),
                    lambda res: (self.bus.log.emit("🎉 Hoàn tất: " + out), open_path(os.path.dirname(out))))

    def export_pngs(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu PNG")
        if not d:
            return
        rows = ["#,bắt đầu,kết thúc,file,vị trí x,y"]
        for i, o in enumerate(self.overlays()):
            p = os.path.join(d, f"the_{i + 1:02d}.png")
            NR.overlay_image(o, 1080).save(p)
            rows.append(f"{i + 1},{o['start']},{o['end']},{os.path.basename(p)},{o['x']},{o['y']}")
        cards.title_bar(self.t_white.text(), self.t_pink.text()).save(os.path.join(d, "thanh_tieu_de.png"))
        with open(os.path.join(d, "edit_plan.csv"), "w", encoding="utf-8-sig") as fh:
            fh.write("\n".join(rows))
        self.bus.log.emit(f"Đã xuất {self.table.rowCount()} PNG + edit_plan.csv vào {d}. Trong CapCut: Pop in/Slide up 0,2s, zoom 115% xen kẽ.")
        open_path(d)

    # ---------------- dự án
    def save_project(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lưu dự án", self.project_path or "du_an_neon.json", PROJECT_EXT)
        if not p:
            return
        d = self.plan()
        d["style"] = "neon"
        d["cut"] = {"threshold_db": self.th.value(), "min_silence": self.md.value(), "zoom": self.zoom.value()}
        d["transcript"] = self.transcript
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        self.project_path = p
        self.bus.log.emit("Đã lưu dự án: " + p)

    def load_project(self, p=None):
        if not p:
            p, _ = QFileDialog.getOpenFileName(self, "Mở dự án / plan.json", "", PROJECT_EXT)
        if not p:
            return
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        base = os.path.dirname(os.path.abspath(p))
        rel_to_abs(d, base, ["input", "music"])
        for o in d.get("overlays", []):
            rel_to_abs(o, base, ["png"])
        self.inp.setText(d.get("input", ""))
        t = d.get("title") or {}
        self.t_white.setText(t.get("white", ""))
        self.t_pink.setText(t.get("pink", ""))
        self.segments = d.get("segments") or []
        self.focus.setValue(float(d.get("focus_y", 0.35)))
        self.music.setText(d.get("music") or "")
        self.music_db.setValue(float(d.get("music_db", -30)))
        self.sfx.setChecked(bool(d.get("sfx")))
        self.hq.setChecked(d.get("quality") == "high")
        c = d.get("cut") or {}
        self.th.setValue(float(c.get("threshold_db", -35)))
        self.md.setValue(float(c.get("min_silence", 0.3)))
        self.zoom.setValue(float(c.get("zoom", 1.15)))
        self.set_overlays(d.get("overlays", []))
        self.transcript = d.get("transcript") or []
        self._remap_transcript()
        self.cut_info.setText(f"✔ {len(self.segments)} đoạn · {silence.total(self.segments):.1f}s" if self.segments else "Chưa cắt")
        self.project_path = p
        self.bus.log.emit("Đã mở: " + p)
