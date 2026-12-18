"""Tab 2 — Bản tin số liệu (EditVideoPro đỏ/đen · VideoMedic navy/vàng): giọng đọc + thẻ bật theo từ khoá."""
import copy
import json
import os
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from ..styles.news import plan as P
from ..styles.news import prep, themes, voice as V
from ..styles.news import render as NR
from ..styles.news.elements import TYPE_HELP, TYPES
from .common import (AUDIO_EXT, IMAGE_EXT, MEDIA_EXT, PROJECT_EXT, PathPicker, Preview, Worker, combo,
                     combo_value, num, open_path, rel_to_abs, set_combo, table_text)

ECOLS = ["Loại", "Chữ  (*cụm* = tô màu nhấn)", "Nhãn", "Màu", "Cỡ", "Bật lúc (từ khoá / giây)", "Nền đặc", "Y"]
COLOR_ITEMS = [("", "mặc định"), ("accent", "nhấn (đỏ/vàng)"), ("line", "viền (xám/xanh)"), ("white", "trắng")]
LAYOUTS = [("full", "Full – nền phủ cả khung"), ("split", "Split – ảnh trên, panel dưới")]
PANS = [("", "tự động"), ("lr", "trái → phải"), ("rl", "phải → trái"), ("up", "đi lên"), ("none", "đứng yên")]
VOICE_MODES = [("file", "File giọng có sẵn (Vbee / tự thu âm)"), ("piper", "Giọng offline VAIS1000 (nữ Bắc)"),
               ("hoaimy", "Microsoft Hoài My (cần Internet)"), ("namminh", "Microsoft Nam Minh (cần Internet)"),
               ("none", "Không giọng – ước lượng thời gian")]
SAMPLE_SCRIPT = """Ngày hai mươi tám tháng mười một, bác sĩ chuyên khoa về khám tại Mộc Châu.
Khám và tư vấn các bệnh xương khớp, cột sống.
Giảm mười phần trăm dịch vụ tiêm khớp, khi có chỉ định của bác sĩ.
Gọi ngay để giữ suất khám."""


def dspin(v, lo, hi, step, dec=2):
    s = QDoubleSpinBox()
    s.setRange(lo, hi)
    s.setSingleStep(step)
    s.setDecimals(dec)
    s.setValue(v)
    return s


class NewsTab(QWidget):
    def __init__(self, bus, parent=None):
        super().__init__(parent)
        self.bus = bus
        self.worker = None
        self.tmp = tempfile.mkdtemp(prefix="vs_news_")
        self.sb = {"scenes": []}
        self.cur = -1
        self.marks = []
        self.voice_path = None
        self.project_path = None

        root = QHBoxLayout(self)
        split = QSplitter(Qt.Horizontal)
        root.addWidget(split)

        # ================= cột trái: style, kịch bản, giọng
        left = QTabWidget()
        # --- style
        w = QWidget()
        f = QFormLayout(w)
        self.theme = combo([(k, v["name"]) for k, v in themes.THEMES.items()], "medic")
        self.theme.currentIndexChanged.connect(self.theme_changed)
        f.addRow("Style:", self.theme)
        self.logo = PathPicker(IMAGE_EXT, placeholder="Logo PNG trong suốt (góc phải trên)")
        f.addRow("Logo:", self.logo)
        self.logo_h = QSpinBox()
        self.logo_h.setRange(40, 400)
        self.logo_h.setValue(130)
        f.addRow("Cao logo (px):", self.logo_h)
        self.music = PathPicker(AUDIO_EXT, placeholder="(tuỳ chọn) nhạc nền, tự duck dưới giọng")
        f.addRow("Nhạc nền:", self.music)
        b = QPushButton("🎵 Tự tạo nhạc nền nhẹ (không bản quyền)")
        b.clicked.connect(self.make_bed)
        f.addRow(b)
        self.music_vol = dspin(0.25, 0.0, 1.0, 0.05)
        f.addRow("Âm lượng nhạc:", self.music_vol)
        self.sfx = QCheckBox("Tiếng tick khi thẻ bật + whoosh khi chuyển cảnh")
        self.sfx.setChecked(True)
        f.addRow(self.sfx)
        self.tail = dspin(1.8, 0, 6, 0.1, 1)
        f.addRow("Giữ cảnh cuối (s):", self.tail)
        self.hq = QCheckBox("Chất lượng cao (chậm hơn)")
        f.addRow(self.hq)
        left.addTab(w, "Style")

        # --- kịch bản + giọng
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("<b>Kịch bản</b> — mỗi dòng 1 câu/ý 5–20 từ. Số viết bằng chữ (\"bảy mươi\"), bỏ %, viết tắt."))
        self.script = QPlainTextEdit()
        self.script.setPlainText(SAMPLE_SCRIPT)
        v.addWidget(self.script, 1)
        g = QGroupBox("Giọng đọc")
        gf = QFormLayout(g)
        self.vmode = combo(VOICE_MODES, "piper")
        self.vmode.currentIndexChanged.connect(self._vmode_changed)
        gf.addRow("Nguồn:", self.vmode)
        self.vfile = PathPicker(AUDIO_EXT, placeholder="File MP3/WAV: đọc đúng các dòng trên, ngừng ~1s giữa câu")
        gf.addRow("File giọng:", self.vfile)
        self.speed = dspin(1.0, 0.7, 1.5, 0.05)
        gf.addRow("Tốc độ:", self.speed)
        b = QPushButton("🎙  Tạo giọng + mốc thời gian")
        b.clicked.connect(self.do_voice)
        gf.addRow(b)
        self.vinfo = QLabel("Chưa có giọng.")
        self.vinfo.setWordWrap(True)
        gf.addRow(self.vinfo)
        hb = QHBoxLayout()
        b = QPushButton("▶ Nghe thử")
        b.clicked.connect(lambda: self.voice_path and open_path(self.voice_path))
        hb.addWidget(b)
        self.per_scene = QSpinBox()
        self.per_scene.setRange(1, 4)
        self.per_scene.setValue(2)
        hb.addWidget(QLabel("dòng/cảnh"))
        hb.addWidget(self.per_scene)
        b = QPushButton("✨ Tạo storyboard nháp")
        b.clicked.connect(self.draft)
        hb.addWidget(b)
        gf.addRow(hb)
        v.addWidget(g)
        left.addTab(w, "Kịch bản && giọng")
        self._vmode_changed()
        split.addWidget(left)

        # ================= cột giữa: cảnh + element
        mid = QWidget()
        mv = QVBoxLayout(mid)
        top = QHBoxLayout()
        sv = QVBoxLayout()
        sv.addWidget(QLabel("<b>Cảnh</b>"))
        self.slist = QListWidget()
        self.slist.setFixedWidth(210)
        self.slist.currentRowChanged.connect(self.select_scene)
        sv.addWidget(self.slist, 1)
        hb = QHBoxLayout()
        for txt, fn, tip in (("＋", self.add_scene, "Thêm cảnh"), ("⧉", self.dup_scene, "Nhân bản"),
                             ("－", self.del_scene, "Xoá cảnh"), ("↑", lambda: self.move_scene(-1), "Lên"),
                             ("↓", lambda: self.move_scene(1), "Xuống")):
            b = QPushButton(txt)
            b.setToolTip(tip)
            b.setFixedWidth(36)
            b.clicked.connect(fn)
            hb.addWidget(b)
        sv.addLayout(hb)
        top.addLayout(sv)

        g = QGroupBox("Thiết lập cảnh")
        sf = QFormLayout(g)
        hb = QHBoxLayout()
        self.l_from, self.l_to = QSpinBox(), QSpinBox()
        for s_ in (self.l_from, self.l_to):
            s_.setRange(1, 999)
        hb.addWidget(QLabel("từ dòng"))
        hb.addWidget(self.l_from)
        hb.addWidget(QLabel("đến"))
        hb.addWidget(self.l_to)
        self.dur = QLineEdit()
        self.dur.setPlaceholderText("tự theo giọng")
        self.dur.setFixedWidth(90)
        hb.addWidget(QLabel("hoặc dài (s)"))
        hb.addWidget(self.dur)
        sf.addRow("Lời đọc:", hb)
        self.bg = PathPicker(MEDIA_EXT, placeholder="Ảnh / clip nền (trống = panel trơn)")
        sf.addRow("Nền:", self.bg)
        hb = QHBoxLayout()
        b = QPushButton("Tạo nền minh hoạ…")
        b.clicked.connect(self.make_bg)
        self.bgkind = combo([("plain", "trơn"), ("road", "đường đèo"), ("village", "bản làng"), ("map", "bản đồ + ghim")])
        hb.addWidget(self.bgkind)
        hb.addWidget(b)
        self.bg_start = QLineEdit()
        self.bg_start.setPlaceholderText("0")
        self.bg_start.setFixedWidth(60)
        hb.addWidget(QLabel("clip bắt đầu từ (s)"))
        hb.addWidget(self.bg_start)
        sf.addRow("", hb)
        hb = QHBoxLayout()
        self.layout_c = combo(LAYOUTS)
        self.pan = combo(PANS)
        hb.addWidget(self.layout_c, 1)
        hb.addWidget(QLabel("Chuyển động:"))
        hb.addWidget(self.pan)
        sf.addRow("Bố cục:", hb)
        hb = QHBoxLayout()
        self.dim, self.blur, self.split_h, self.y0 = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        for e, ph, tip in ((self.dim, "auto", "Làm tối nền 0–1"), (self.blur, "0", "Làm mờ nền (5–10; poster chữ to ≥25)"),
                           (self.split_h, "760", "Chiều cao ảnh trên (split)"), (self.y0, "auto", "Y bắt đầu xếp thẻ")):
            e.setPlaceholderText(ph)
            e.setToolTip(tip)
            e.setFixedWidth(60)
        for lab, e in (("Tối", self.dim), ("Mờ", self.blur), ("Cao ảnh", self.split_h), ("Y thẻ", self.y0)):
            hb.addWidget(QLabel(lab))
            hb.addWidget(e)
        sf.addRow("Nền:", hb)
        self.source = QLineEdit()
        self.source.setPlaceholderText("ẢNH: … / NGUỒN: … (cảnh nào cũng nên có)")
        sf.addRow("Chip nguồn:", self.source)
        self.wm = QCheckBox("Hiện logo góc (tắt ở cảnh CTA có logo lớn)")
        self.wm.setChecked(True)
        sf.addRow(self.wm)
        top.addWidget(g, 1)
        mv.addLayout(top)

        mv.addWidget(QLabel("<b>Thẻ trong cảnh</b> (bật lần lượt; tối đa ~6). Chỉ đưa con số, tên riêng, mốc thời gian, kết luận."))
        self.et = QTableWidget(0, len(ECOLS))
        self.et.setHorizontalHeaderLabels(ECOLS)
        self.et.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.et.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for c, wd in enumerate([100, 300, 110, 120, 50, 160, 70, 50]):
            if c != 1:
                self.et.setColumnWidth(c, wd)
        mv.addWidget(self.et, 1)
        hb = QHBoxLayout()
        self.etype = combo([(t, f"{t} – {TYPE_HELP[t]}") for t in TYPES if t != "source"])
        hb.addWidget(self.etype, 1)
        for txt, fn in (("＋ Thêm thẻ", lambda: self.add_el({"type": combo_value(self.etype)})), ("－ Xoá", self.del_el),
                        ("↑", lambda: self.move_el(-1)), ("↓", lambda: self.move_el(1))):
            b = QPushButton(txt)
            b.clicked.connect(fn)
            hb.addWidget(b)
        mv.addLayout(hb)
        hb = QHBoxLayout()
        for txt, fn in (("📂 Mở dự án / storyboard", self.load_project), ("💾 Lưu dự án", self.save_project),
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

        # ================= cột phải: xem trước
        right = QWidget()
        rv = QVBoxLayout(right)
        self.pv = Preview(300)
        rv.addWidget(self.pv, 0, Qt.AlignHCenter)
        b = QPushButton("👁 Xem trước cảnh (khung cuối)")
        b.clicked.connect(self.preview)
        rv.addWidget(b)
        self.pinfo = QLabel("")
        self.pinfo.setWordWrap(True)
        rv.addWidget(self.pinfo)
        rv.addStretch(1)
        split.addWidget(right)
        split.setSizes([360, 820, 330])

        self.draft(confirm=False)

    # ================= style
    def theme_changed(self):
        th = themes.get(combo_value(self.theme))
        self.sfx.setChecked(bool(th.get("sfx")))

    def _vmode_changed(self):
        m = combo_value(self.vmode)
        self.vfile.setEnabled(m == "file")
        self.speed.setEnabled(m in ("piper", "hoaimy", "namminh"))

    def lines(self):
        return V.read_lines(self.script.toPlainText())

    def workdir(self):
        return os.path.dirname(self.project_path) if self.project_path else self.tmp

    # ================= worker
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

    # ================= giọng
    def do_voice(self):
        lines = self.lines()
        if not lines:
            QMessageBox.warning(self, "Thiếu kịch bản", "Nhập kịch bản trước (mỗi dòng 1 câu).")
            return
        m = combo_value(self.vmode)
        out = os.path.join(self.workdir(), "giong_doc.wav")
        sp = self.speed.value()
        if m == "file" and not os.path.exists(self.vfile.text()):
            QMessageBox.warning(self, "Thiếu file", "Chọn file giọng đọc (MP3/WAV).")
            return

        def job(log, prog):
            if m == "file":
                return V.split_recorded(self.vfile.text(), lines, out, log=log)
            if m == "piper":
                return V.tts_piper(lines, out, sp, log=log, progress=prog)
            if m in ("hoaimy", "namminh"):
                return V.tts_edge(lines, out, m, sp, log=log, progress=prog)
            return V.estimate(lines)

        def done(res):
            self.voice_path, self.marks = res
            dur = self.marks[-1]["end"] if self.marks else 0
            self.vinfo.setText(("✔ Giọng: " + os.path.basename(self.voice_path) if self.voice_path else "✔ Ước lượng (không giọng)")
                               + f" · {len(self.marks)} dòng · {dur:.1f}s")
            self.bus.log.emit(self.vinfo.text())
        self._start(job, done)

    def make_bed(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lưu nhạc nền", os.path.join(self.workdir(), "nhac_nen.wav"), "WAV (*.wav)")
        if p:
            self._start(lambda log, prog: prep.bed(p, 120.0, 112.0), lambda r: self.music.setText(p))

    def make_bg(self):
        kind = combo_value(self.bgkind)
        p, _ = QFileDialog.getSaveFileName(self, "Lưu nền minh hoạ", os.path.join(self.workdir(), f"nen_{kind}.png"), "PNG (*.png)")
        if p:
            def done(_):
                self.bg.setText(p)
                if not self.source.text():
                    self.source.setText("ĐỒ HOẠ: MINH HOẠ")
            self._start(lambda log, prog: prep.bg(kind, p), done)

    # ================= storyboard
    def draft(self, confirm=True):
        lines = self.lines()
        if not lines:
            return
        if confirm and self.sb["scenes"] and QMessageBox.question(
                self, "Tạo nháp", "Thay storyboard hiện tại bằng bản nháp mới?") != QMessageBox.Yes:
            return
        self.sb = P.draft_storyboard(lines, self.per_scene.value(), combo_value(self.theme))
        self.cur = -1
        self.refresh_list(0)

    def refresh_list(self, select=None):
        self.slist.blockSignals(True)
        self.slist.clear()
        for i, sc in enumerate(self.sb["scenes"]):
            ln = sc.get("lines")
            first = next((e.get("text") for e in sc.get("elements", []) if e.get("type") in ("headline", "bignum") and e.get("text")), "")
            lab = f"{i + 1}. " + (f"[dòng {ln[0]}–{ln[-1]}] " if ln else f"[{sc.get('dur', '?')}s] ") + first[:22]
            self.slist.addItem(lab)
        self.slist.blockSignals(False)
        if select is not None and self.sb["scenes"]:
            self.cur = -1
            self.slist.setCurrentRow(max(0, min(select, len(self.sb["scenes"]) - 1)))

    def select_scene(self, i):
        self.flush()
        self.cur = i
        if i < 0 or i >= len(self.sb["scenes"]):
            return
        sc = self.sb["scenes"][i]
        ln = sc.get("lines") or [0, 0]
        self.l_from.setValue(max(1, int(ln[0]) or 1))
        self.l_to.setValue(max(1, int(ln[-1]) or 1))
        self.dur.setText("" if sc.get("lines") else str(sc.get("dur", "")))
        self.bg.setText(sc.get("bg", ""))
        self.bg_start.setText(str(sc.get("bg_start", "")) if sc.get("bg_start") not in (None, 0, "0") else "")
        set_combo(self.layout_c, sc.get("layout", "full"))
        set_combo(self.pan, sc.get("pan", ""))
        for e, k in ((self.dim, "dim"), (self.blur, "blur"), (self.split_h, "split_h"), (self.y0, "y")):
            e.setText("" if sc.get(k) in (None, "") else str(sc.get(k)))
        self.source.setText(sc.get("source", ""))
        self.wm.setChecked(sc.get("watermark", True))
        self.et.setRowCount(0)
        for el in sc.get("elements", []):
            self.add_el(el, select=False)
        self.preview()

    def flush(self):
        """Ghi form vào cảnh đang chọn."""
        i = self.cur
        if i < 0 or i >= len(self.sb["scenes"]):
            return
        sc = {}
        if self.dur.text().strip():
            sc["dur"] = num(self.dur.text(), 4.0)
        else:
            a, b = self.l_from.value(), self.l_to.value()
            sc["lines"] = [min(a, b), max(a, b)]
        if self.bg.text():
            sc["bg"] = self.bg.text()
            if num(self.bg_start.text()):
                sc["bg_start"] = num(self.bg_start.text())
        sc["layout"] = combo_value(self.layout_c)
        if combo_value(self.pan):
            sc["pan"] = combo_value(self.pan)
        for e, k in ((self.dim, "dim"), (self.blur, "blur"), (self.split_h, "split_h"), (self.y0, "y")):
            v = num(e.text())
            if v is not None:
                sc[k] = v
        if self.source.text().strip():
            sc["source"] = self.source.text().strip()
        if not self.wm.isChecked():
            sc["watermark"] = False
        sc["elements"] = self.elements()
        self.sb["scenes"][i] = sc
        item = self.slist.item(i)
        if item:
            ln = sc.get("lines")
            first = next((e.get("text") for e in sc["elements"] if e.get("type") in ("headline", "bignum") and e.get("text")), "")
            item.setText(f"{i + 1}. " + (f"[dòng {ln[0]}–{ln[-1]}] " if ln else f"[{sc.get('dur')}s] ") + first[:22])

    def add_scene(self):
        self.flush()
        n = len(self.lines()) or 1
        last = self.sb["scenes"][-1].get("lines", [0, 0])[-1] if self.sb["scenes"] else 0
        a = min(n, last + 1)
        self.sb["scenes"].append({"lines": [a, a], "layout": "full", "elements": [{"type": "headline", "text": "Tiêu đề *nhấn*"}]})
        self.refresh_list(len(self.sb["scenes"]) - 1)

    def dup_scene(self):
        self.flush()
        if self.cur < 0:
            return
        self.sb["scenes"].insert(self.cur + 1, copy.deepcopy(self.sb["scenes"][self.cur]))
        self.refresh_list(self.cur + 1)

    def del_scene(self):
        if self.cur < 0:
            return
        i = self.cur
        self.cur = -1
        del self.sb["scenes"][i]
        self.refresh_list(i)

    def move_scene(self, d):
        self.flush()
        i, j = self.cur, self.cur + d
        if i < 0 or not (0 <= j < len(self.sb["scenes"])):
            return
        s = self.sb["scenes"]
        s[i], s[j] = s[j], s[i]
        self.refresh_list(j)

    # ================= element
    def add_el(self, el, select=True):
        r = self.et.rowCount()
        self.et.insertRow(r)
        self.et.setCellWidget(r, 0, combo(TYPES, el.get("type", "headline")))
        txt = el.get("text", "")
        if el.get("type") == "bars" and el.get("items") and not txt:
            txt = " ; ".join(f"{it['label']} = {it['value']} = {it['num']}{' !' if it.get('color') in ('accent', 'red', 'sun') else ''}"
                             for it in el["items"])
        if el.get("type") == "logo" and el.get("path") and not txt:
            txt = el["path"]
        self.et.setItem(r, 1, QTableWidgetItem(txt))
        self.et.setItem(r, 2, QTableWidgetItem(el.get("label", "")))
        self.et.setCellWidget(r, 3, combo(COLOR_ITEMS, el.get("color", "")))
        self.et.setItem(r, 4, QTableWidgetItem("" if el.get("size") in (None, "") else str(el.get("size", el.get("h", "")))))
        cue = el.get("cue", el.get("at", ""))
        self.et.setItem(r, 5, QTableWidgetItem("" if cue is None else str(cue)))
        self.et.setCellWidget(r, 6, combo([("", "không"), ("1", "có")], "1" if el.get("fill") else ""))
        self.et.setItem(r, 7, QTableWidgetItem("" if el.get("y") in (None, "") else str(el.get("y"))))
        if select:
            self.et.selectRow(r)

    def elements(self):
        out = []
        for r in range(self.et.rowCount()):
            t = table_text(self.et, r, 0)
            el = {"type": t, "text": table_text(self.et, r, 1)}
            for c, k in ((2, "label"), (3, "color"), (5, "cue")):
                v = table_text(self.et, r, c)
                if v:
                    el[k] = v
            sz = num(table_text(self.et, r, 4))
            if sz:
                el["h" if t == "logo" else "size"] = sz
            if table_text(self.et, r, 6):
                el["fill"] = True
            y = num(table_text(self.et, r, 7))
            if y is not None:
                el["y"] = y
            if t == "logo":
                el["path"] = el["text"]
            out.append(el)
        return out

    def del_el(self):
        for r in sorted({i.row() for i in self.et.selectedIndexes()}, reverse=True):
            self.et.removeRow(r)

    def move_el(self, d):
        r = self.et.currentRow()
        els = self.elements()
        j = r + d
        if r < 0 or not (0 <= j < len(els)):
            return
        els[r], els[j] = els[j], els[r]
        self.et.setRowCount(0)
        for e in els:
            self.add_el(e, select=False)
        self.et.selectRow(j)

    # ================= plan / xem trước / render
    def storyboard(self):
        self.flush()
        sb = copy.deepcopy(self.sb)
        sb.update({"w": 1080, "h": 1920, "fps": 30, "theme": combo_value(self.theme), "tail": self.tail.value(),
                   "sfx": self.sfx.isChecked(), "music_vol": self.music_vol.value(),
                   "quality": "high" if self.hq.isChecked() else "fast"})
        for k, wdg in (("logo", self.logo), ("music", self.music)):
            if wdg.text():
                sb[k] = wdg.text()
            else:
                sb.pop(k, None)
        sb["logo_h"] = self.logo_h.value()
        return sb

    def build_plan(self, log=None):
        sb = self.storyboard()
        marks = self.marks or V.estimate(self.lines())[1]
        n = len(marks)
        for i, sc in enumerate(sb["scenes"]):
            if sc.get("lines"):
                sc["lines"] = [min(max(1, int(x)), max(1, n)) for x in sc["lines"]]
        plan = P.build(sb, marks, log or self.bus.log.emit)
        if self.voice_path and os.path.exists(self.voice_path):
            plan["voice"] = self.voice_path
        return plan

    def preview(self):
        if self.cur < 0:
            return
        try:
            plan = self.build_plan(log=lambda m: None)
            im = NR.preview(plan, self.cur, self.tmp)
            self.pv.show_pil(im)
            sc = plan["scenes"][self.cur]
            self.pinfo.setText(f"Cảnh {self.cur + 1}: dài {sc['dur']:.2f}s · thẻ bật lúc " +
                               ", ".join(f"{e['at']:.2f}" for e in sc["elements"]))
        except Exception as e:  # noqa: BLE001
            self.pinfo.setText(f"Lỗi xem trước: {e}")

    def do_render(self):
        if not self.sb["scenes"]:
            QMessageBox.warning(self, "Trống", "Chưa có cảnh nào.")
            return
        if not self.marks and combo_value(self.vmode) != "none":
            if QMessageBox.question(self, "Chưa có giọng",
                                    "Chưa tạo giọng đọc. Render không có giọng (thời lượng ước lượng)?") != QMessageBox.Yes:
                return
        out, _ = QFileDialog.getSaveFileName(self, "Lưu video", os.path.join(self.workdir(), "video_ban_tin.mp4"), "Video MP4 (*.mp4)")
        if not out:
            return
        plan = self.build_plan()
        self._start(lambda log, prog: NR.render(plan, out, log, prog),
                    lambda r: (self.bus.log.emit("🎉 Hoàn tất: " + out), open_path(os.path.dirname(out))))

    def export_pngs(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu PNG")
        if not d:
            return
        from ..styles.news.elements import render as draw_el
        plan = self.build_plan()
        th = themes.get(plan.get("theme"))
        rows = ["cảnh,bắt đầu cảnh,dài,thẻ,bật lúc (s trong cảnh),file"]
        t0 = 0.0
        for si, sc in enumerate(plan["scenes"]):
            layers, _ = NR.layers_for(plan, sc, si, th, 1080, 1920)
            for li, (el, ey, at) in enumerate(layers):
                p = os.path.join(d, f"canh{si + 1:02d}_the{li + 1:02d}_{el['type']}.png")
                draw_el(el, th, 1080, 1920, ey)[0].save(p)
                rows.append(f"{si + 1},{t0:.2f},{sc['dur']},{el['type']},{at:.2f},{os.path.basename(p)}")
            t0 += float(sc["dur"])
        with open(os.path.join(d, "edit_plan.csv"), "w", encoding="utf-8-sig") as fh:
            fh.write("\n".join(rows))
        self.bus.log.emit(f"Đã xuất PNG + edit_plan.csv vào {d}. CapCut: nền giảm sáng −55%, scale 100→108%, chữ Fade in + Slide up 0,2s.")
        open_path(d)

    # ================= dự án
    def save_project(self):
        p, _ = QFileDialog.getSaveFileName(self, "Lưu dự án", self.project_path or "du_an_ban_tin.json", PROJECT_EXT)
        if not p:
            return
        d = self.storyboard()
        d["style"] = "news"
        d["script"] = self.lines()
        d["voice"] = self.voice_path
        d["voice_mode"] = combo_value(self.vmode)
        d["voice_file"] = self.vfile.text()
        d["marks"] = self.marks
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=1)
        self.project_path = p
        self.bus.log.emit("Đã lưu dự án: " + p)

    def load_project(self, p=None):
        if not p:
            p, _ = QFileDialog.getOpenFileName(self, "Mở dự án / storyboard.json / plan.json", "", PROJECT_EXT)
        if not p:
            return
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        base = os.path.dirname(os.path.abspath(p))
        rel_to_abs(d, base, ["logo", "music", "voice", "voice_file"])
        for sc in d.get("scenes", []):
            rel_to_abs(sc, base, ["bg"])
            for el in sc.get("elements", []):
                rel_to_abs(el, base, ["path"])
        self.project_path = p
        th = d.get("theme")
        if not th:  # storyboard của skill: đoán theo màu
            th = "medic" if d.get("logo") or d.get("tint") == "0x082442" else "viettimes"
        set_combo(self.theme, th if isinstance(th, str) else "viettimes")
        self.logo.setText(d.get("logo", ""))
        self.logo_h.setValue(int(d.get("logo_h", 130)))
        self.music.setText(d.get("music", ""))
        self.music_vol.setValue(float(d.get("music_vol", 0.25)))
        self.sfx.setChecked(bool(d.get("sfx", themes.get(th).get("sfx"))))
        self.tail.setValue(float(d.get("tail", 1.8)))
        self.hq.setChecked(d.get("quality") == "high")
        if d.get("script"):
            self.script.setPlainText("\n".join(d["script"]))
        self.marks = d.get("marks") or []
        self.voice_path = d.get("voice") if d.get("voice") and os.path.exists(d.get("voice")) else None
        if not self.marks and self.voice_path and os.path.exists(self.voice_path + ".json"):
            with open(self.voice_path + ".json", encoding="utf-8") as fh:
                self.marks = json.load(fh).get("marks", [])
            if not d.get("script"):
                self.script.setPlainText("\n".join(m["text"] for m in self.marks))
        set_combo(self.vmode, d.get("voice_mode", "file" if self.voice_path else "piper"))
        self.vfile.setText(d.get("voice_file", ""))
        self.vinfo.setText(f"✔ {len(self.marks)} dòng có mốc thời gian" if self.marks else "Chưa có giọng.")
        for sc in d.get("scenes", []):  # plan.json của skill: 'at' -> cue
            for el in sc.get("elements", []):
                if "cue" not in el and "at" in el:
                    el["cue"] = el.pop("at")
        self.sb = {"scenes": d.get("scenes", [])}
        self.cur = -1
        self.refresh_list(0)
        self.bus.log.emit("Đã mở: " + p)
