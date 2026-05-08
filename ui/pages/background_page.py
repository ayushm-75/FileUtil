"""
Background Remover & Changer — scrollable layout + fixed AI save bug.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QGroupBox, QTabWidget, QLineEdit, QSpinBox,
    QColorDialog, QMessageBox, QComboBox, QCheckBox, QTextEdit,
    QScrollArea, QSizePolicy
)
from PySide6.QtGui import QColor
from PySide6.QtCore import QThread, Signal, Qt

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


class BgWorker(QThread):
    done  = Signal(object)   # emits the full result dict (or str on legacy)
    error = Signal(str)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn   = fn
        self.args = args

    def run(self):
        try:
            result = self.fn(*self.args)
            self.done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


def _make_scroll(inner: QWidget) -> QScrollArea:
    """Wrap a widget in a QScrollArea that scrolls vertically."""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    scroll.setWidget(inner)
    # No fixed height — lets the scroll area fill available space
    scroll.setFrameShape(QScrollArea.NoFrame)
    return scroll


def _row(label: str, widget, btn=None) -> QHBoxLayout:
    """Helper: label + widget [+ optional button] in one row."""
    h = QHBoxLayout()
    h.setSpacing(6)
    lbl = QLabel(label)
    lbl.setFixedWidth(90)
    h.addWidget(lbl)
    h.addWidget(widget, stretch=1)
    if btn:
        h.addWidget(btn)
    return h


class BackgroundPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus       = event_bus
        self.safety          = safety
        self._thresh_color   = (255, 255, 255)
        self._rep_color      = (255, 255, 255)
        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        title = QLabel("Background Remover & Changer")
        title.setStyleSheet("font-size:16px; font-weight:bold; color:#fff;")
        layout.addWidget(title)

        note = QLabel(
            "✨ AI tab uses rembg (U2Net) — free, local, no API needed after first download.\n"
            "⚠️  GrabCut/Threshold are algorithmic — inferior to AI on complex images."
        )
        note.setWordWrap(True)
        note.setStyleSheet(
            "color:#ffcc00; background:#252000; border-radius:4px; padding:6px;"
        )
        layout.addWidget(note)

        tabs = QTabWidget()
        tabs.addTab(self._ai_tab(),      "✨  AI Remove")
        tabs.addTab(self._algo_tab(),    "🔧  Algorithmic")
        tabs.addTab(self._replace_tab(), "🖼  Replace BG")
        layout.addWidget(tabs, stretch=1)

    # ── AI Tab ────────────────────────────────────────────────────────────────

    def _ai_tab(self):
        """Return a scroll area wrapping the AI tab content."""
        inner = QWidget()
        # Make inner widget expand horizontally but size to content vertically
        inner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        v = QVBoxLayout(inner)
        v.setContentsMargins(10, 10, 10, 10)
        v.setSpacing(10)

        # ── Source ──────────────────────────────────────────────────────
        src_group = QGroupBox("Input / Output")
        sg = QVBoxLayout(src_group)
        sg.setSpacing(8)

        self.ai_src = QLineEdit()
        self.ai_src.setPlaceholderText("Input image…")
        b1 = QPushButton("Browse")
        b1.setFixedWidth(70)
        b1.clicked.connect(
            lambda: self._pick_open(self.ai_src,
                                    "Images (*.png *.jpg *.jpeg *.bmp *.webp)"))
        sg.addLayout(_row("Input:", self.ai_src, b1))

        self.ai_out = QLineEdit()
        self.ai_out.setPlaceholderText("Output PNG (saved as .png automatically)…")
        b2 = QPushButton("Browse")
        b2.setFixedWidth(70)
        b2.clicked.connect(lambda: self._pick_save(self.ai_out, "PNG (*.png)"))
        sg.addLayout(_row("Output:", self.ai_out, b2))
        v.addWidget(src_group)

        # ── Model / Method ───────────────────────────────────────────────
        opt_group = QGroupBox("Options")
        og = QVBoxLayout(opt_group)
        og.setSpacing(8)

        self.ai_model = QComboBox()
        for key, desc in [
            ("u2net",             "U2Net — General (recommended)"),
            ("u2netp",            "U2Net-P — Faster / lighter"),
            ("u2net_human_seg",   "U2Net Human — Portraits"),
            ("isnet-general-use", "ISNet — Most accurate"),
        ]:
            self.ai_model.addItem(desc, userData=key)
        og.addLayout(_row("Model:", self.ai_model))

        self.ai_method = QComboBox()
        self.ai_method.addItems([
            "Local AI — rembg (offline)",
            "Remove.bg API (key in .env)",
        ])
        og.addLayout(_row("Method:", self.ai_method))
        v.addWidget(opt_group)

        # ── Progress / Run ───────────────────────────────────────────────
        self.ai_progress = ProgressWidget()
        v.addWidget(self.ai_progress)

        run = QPushButton("Remove Background (AI)")
        run.setObjectName("primary")
        run.setMinimumHeight(36)
        run.clicked.connect(self._run_ai)
        v.addWidget(run)

        # ── Log ──────────────────────────────────────────────────────────
        log_group = QGroupBox("Log")
        lg = QVBoxLayout(log_group)
        self.ai_log = QTextEdit()
        self.ai_log.setReadOnly(True)
        self.ai_log.setMinimumHeight(90)
        self.ai_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        lg.addWidget(self.ai_log)
        v.addWidget(log_group)

        # Push content to top so it doesn't stretch weirdly
        v.addStretch(1)

        return _make_scroll(inner)

    def _run_ai(self):
        src = self.ai_src.text().strip()
        out = self.ai_out.text().strip()

        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select a valid input image.")
            return
        if not out:
            QMessageBox.warning(self, "Error", "Set an output path.")
            return

        # Ensure output ends with .png (rembg always writes RGBA PNG)
        if not out.lower().endswith(".png"):
            out = os.path.splitext(out)[0] + ".png"
            self.ai_out.setText(out)

        # Make sure the output directory exists
        out_dir = os.path.dirname(out)
        if out_dir and not os.path.exists(out_dir):
            try:
                os.makedirs(out_dir, exist_ok=True)
            except OSError as e:
                QMessageBox.critical(self, "Error",
                                     f"Cannot create output directory:\n{e}")
                return

        self.ai_progress.set_indeterminate("Running AI…")
        self.ai_log.append(f"▶ Starting AI removal…\n  src={src}\n  out={out}")

        if self.ai_method.currentIndex() == 0:
            from modules.background.ai_remover import remove_background_ai_local
            model = self.ai_model.currentData()
            self.ai_log.append(f"  model={model}")
            self._bg_worker = BgWorker(remove_background_ai_local, src, out, model)
        else:
            from modules.background.ai_remover import remove_background_ai_api
            self._bg_worker = BgWorker(remove_background_ai_api, src, out)

        self._bg_worker.done.connect(self._on_ai_done)
        self._bg_worker.error.connect(self._on_ai_error)
        self._bg_worker.start()

    def _on_ai_done(self, result):
        """Handle completion — result is a dict from ai_remover."""
        # result may be a dict or (legacy) a plain string
        if isinstance(result, dict):
            if result.get("success"):
                saved_path = result.get("output", self.ai_out.text())
                self.ai_progress.set_progress(100, "Done ✅")
                self.ai_log.append(f"✅ Saved → {saved_path}")
                # Verify file actually exists
                if os.path.exists(saved_path):
                    self.ai_log.append(
                        f"   File confirmed on disk "
                        f"({os.path.getsize(saved_path):,} bytes)"
                    )
                else:
                    self.ai_log.append(
                        "⚠️  File NOT found on disk after save — "
                        "check output path permissions."
                    )
                self.event_bus.emit("log", {
                    "level": "success",
                    "msg":   f"AI bg removed → {saved_path}"
                })
            else:
                # Function returned success=False with warnings
                warnings = "\n".join(result.get("warnings", ["Unknown error"]))
                self.ai_progress.reset("Failed ❌")
                self.ai_log.append(f"❌ Failed:\n{warnings}")
                self.event_bus.emit("log", {
                    "level": "error",
                    "msg":   warnings
                })
        else:
            # Unexpected plain string — treat as generic success
            self.ai_progress.set_progress(100, "Done ✅")
            self.ai_log.append(f"✅ {result}")

    def _on_ai_error(self, err: str):
        self.ai_progress.reset("Failed ❌")
        self.ai_log.append(f"❌ Exception: {err}")
        self.event_bus.emit("log", {"level": "error", "msg": err})

    # ── Algorithmic Tab ───────────────────────────────────────────────────────

    def _algo_tab(self):
        inner = QWidget()
        inner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        v = QVBoxLayout(inner)
        v.setContentsMargins(10, 10, 10, 10)
        v.setSpacing(10)

        # ── IO ───────────────────────────────────────────────────────────
        io_group = QGroupBox("Input / Output")
        ig = QVBoxLayout(io_group)
        ig.setSpacing(8)

        self.algo_src = QLineEdit()
        self.algo_src.setPlaceholderText("Input image…")
        b1 = QPushButton("Browse")
        b1.setFixedWidth(70)
        b1.clicked.connect(
            lambda: self._pick_open(self.algo_src,
                                    "Images (*.png *.jpg *.jpeg *.bmp)"))
        ig.addLayout(_row("Input:", self.algo_src, b1))

        self.algo_out = QLineEdit()
        self.algo_out.setPlaceholderText("Output PNG…")
        b2 = QPushButton("Browse")
        b2.setFixedWidth(70)
        b2.clicked.connect(lambda: self._pick_save(self.algo_out, "PNG (*.png)"))
        ig.addLayout(_row("Output:", self.algo_out, b2))
        v.addWidget(io_group)

        # ── Method ───────────────────────────────────────────────────────
        meth_group = QGroupBox("Method & Options")
        mg = QVBoxLayout(meth_group)
        mg.setSpacing(8)

        self.algo_method = QComboBox()
        self.algo_method.addItems([
            "GrabCut — Subject-focused",
            "Color Threshold — Solid background",
            "Edge Detection — High contrast",
        ])
        self.algo_method.currentIndexChanged.connect(self._toggle_algo_opts)
        mg.addLayout(_row("Method:", self.algo_method))

        # GrabCut options
        self.gc_box = QWidget()
        gc_h = QHBoxLayout(self.gc_box)
        gc_h.setContentsMargins(90, 0, 0, 0)   # align under label column
        gc_h.addWidget(QLabel("Iterations:"))
        self.gc_iters = QSpinBox()
        self.gc_iters.setRange(2, 20)
        self.gc_iters.setValue(10)
        self.gc_iters.setFixedWidth(70)
        gc_h.addWidget(self.gc_iters)
        gc_h.addStretch()
        mg.addWidget(self.gc_box)

        # Threshold options
        self.thresh_box = QWidget()
        th_h = QHBoxLayout(self.thresh_box)
        th_h.setContentsMargins(90, 0, 0, 0)
        th_h.addWidget(QLabel("BG Color:"))
        self.color_swatch = QPushButton()
        self.color_swatch.setFixedSize(40, 24)
        self.color_swatch.setStyleSheet("background:white; border:1px solid #888;")
        self.color_swatch.clicked.connect(self._pick_thresh_color)
        th_h.addWidget(self.color_swatch)
        th_h.addWidget(QLabel("  Tolerance:"))
        self.tolerance = QSpinBox()
        self.tolerance.setRange(1, 200)
        self.tolerance.setValue(35)
        self.tolerance.setFixedWidth(70)
        th_h.addWidget(self.tolerance)
        th_h.addStretch()
        self.thresh_box.setVisible(False)
        mg.addWidget(self.thresh_box)
        v.addWidget(meth_group)

        # ── Progress / Run ───────────────────────────────────────────────
        self.algo_progress = ProgressWidget()
        v.addWidget(self.algo_progress)

        run = QPushButton("Remove Background")
        run.setObjectName("primary")
        run.setMinimumHeight(36)
        run.clicked.connect(self._run_algo)
        v.addWidget(run)

        # ── Log ──────────────────────────────────────────────────────────
        log_group = QGroupBox("Log")
        lg2 = QVBoxLayout(log_group)
        self.algo_log = QTextEdit()
        self.algo_log.setReadOnly(True)
        self.algo_log.setMinimumHeight(90)
        self.algo_log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        lg2.addWidget(self.algo_log)
        v.addWidget(log_group)

        v.addStretch(1)

        return _make_scroll(inner)

    def _toggle_algo_opts(self, idx):
        self.gc_box.setVisible(idx == 0)
        self.thresh_box.setVisible(idx == 1)

    def _pick_thresh_color(self):
        c = QColorDialog.getColor(QColor(*self._thresh_color), self)
        if c.isValid():
            self._thresh_color = (c.red(), c.green(), c.blue())
            self.color_swatch.setStyleSheet(
                f"background:rgb{self._thresh_color}; border:1px solid #888;"
            )

    def _run_algo(self):
        src = self.algo_src.text().strip()
        out = self.algo_out.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select input image.")
            return
        if not out:
            QMessageBox.warning(self, "Error", "Set output path.")
            return

        idx = self.algo_method.currentIndex()
        if idx == 0:
            from modules.background.remover import remove_background_grabcut
            fn, args = remove_background_grabcut, (src, out, None, self.gc_iters.value())
        elif idx == 1:
            from modules.background.remover import remove_background_threshold
            fn, args = remove_background_threshold, (src, out, self._thresh_color, self.tolerance.value())
        else:
            from modules.background.remover import remove_background_edge_detection
            fn, args = remove_background_edge_detection, (src, out)

        self.algo_progress.set_indeterminate("Processing…")
        self.algo_log.append(f"▶ {self.algo_method.currentText()}")

        self._algo_worker = BgWorker(fn, *args)
        self._algo_worker.done.connect(
            lambda result: (
                self.algo_progress.set_progress(100, "Done ✅"),
                self.algo_log.append(
                    f"✅ Saved: {result if isinstance(result, str) else out}"
                ),
                self.event_bus.emit("log", {"level": "success", "msg": "BG removed"})
            )
        )
        self._algo_worker.error.connect(
            lambda e: (
                self.algo_progress.reset("Failed ❌"),
                self.algo_log.append("❌ " + e),
                self.event_bus.emit("log", {"level": "error", "msg": e})
            )
        )
        self._algo_worker.start()

    # ── Replace Tab ───────────────────────────────────────────────────────────

    def _replace_tab(self):
        inner = QWidget()
        inner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        v = QVBoxLayout(inner)
        v.setContentsMargins(10, 10, 10, 10)
        v.setSpacing(10)

        info = QLabel(
            "Source must be a PNG with transparent background "
            "(produced by the Remove step above)."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color:#aaa; font-style:italic;")
        v.addWidget(info)

        # ── Source ───────────────────────────────────────────────────────
        src_group = QGroupBox("Source PNG (with alpha)")
        sg = QVBoxLayout(src_group)
        self.rep_src = QLineEdit()
        self.rep_src.setPlaceholderText("PNG with alpha…")
        b1 = QPushButton("Browse")
        b1.setFixedWidth(70)
        b1.clicked.connect(lambda: self._pick_open(self.rep_src, "PNG (*.png)"))
        sg.addLayout(_row("Source:", self.rep_src, b1))
        v.addWidget(src_group)

        # ── New BG ───────────────────────────────────────────────────────
        bg_group = QGroupBox("New Background")
        bg = QVBoxLayout(bg_group)
        bg.setSpacing(8)

        self.rep_type = QComboBox()
        self.rep_type.addItems(["Solid Color", "Image File"])
        self.rep_type.currentIndexChanged.connect(self._toggle_rep_type)
        bg.addLayout(_row("Type:", self.rep_type))

        # Color option
        self.rep_color_widget = QWidget()
        rc = QHBoxLayout(self.rep_color_widget)
        rc.setContentsMargins(90, 0, 0, 0)
        self.rep_color_btn = QPushButton()
        self.rep_color_btn.setFixedSize(80, 24)
        self.rep_color_btn.setStyleSheet("background:white; border:1px solid #888;")
        self.rep_color_btn.clicked.connect(self._pick_rep_color)
        rc.addWidget(QLabel("Color:"))
        rc.addWidget(self.rep_color_btn)
        rc.addStretch()
        bg.addWidget(self.rep_color_widget)

        # Image option
        self.rep_img_widget = QWidget()
        ri = QHBoxLayout(self.rep_img_widget)
        ri.setContentsMargins(90, 0, 0, 0)
        self.rep_bg_img = QLineEdit()
        self.rep_bg_img.setPlaceholderText("Background image…")
        b_bg = QPushButton("Browse")
        b_bg.setFixedWidth(70)
        b_bg.clicked.connect(
            lambda: self._pick_open(self.rep_bg_img,
                                    "Images (*.png *.jpg *.jpeg)"))
        ri.addWidget(self.rep_bg_img)
        ri.addWidget(b_bg)
        self.rep_img_widget.setVisible(False)
        bg.addWidget(self.rep_img_widget)
        v.addWidget(bg_group)

        # ── Output ───────────────────────────────────────────────────────
        out_group = QGroupBox("Output")
        og = QVBoxLayout(out_group)
        self.rep_out = QLineEdit()
        self.rep_out.setPlaceholderText("Output path…")
        b2 = QPushButton("Browse")
        b2.setFixedWidth(70)
        b2.clicked.connect(lambda: self._pick_save(self.rep_out, "Images (*.png *.jpg)"))
        og.addLayout(_row("Output:", self.rep_out, b2))
        v.addWidget(out_group)

        run = QPushButton("Replace Background")
        run.setObjectName("primary")
        run.setMinimumHeight(36)
        run.clicked.connect(self._run_replace)
        v.addWidget(run)

        v.addStretch(1)

        return _make_scroll(inner)

    def _toggle_rep_type(self, idx):
        self.rep_color_widget.setVisible(idx == 0)
        self.rep_img_widget.setVisible(idx == 1)

    def _pick_rep_color(self):
        c = QColorDialog.getColor(QColor(*self._rep_color), self)
        if c.isValid():
            self._rep_color = (c.red(), c.green(), c.blue())
            self.rep_color_btn.setStyleSheet(
                f"background:rgb{self._rep_color}; border:1px solid #888;"
            )

    def _run_replace(self):
        src = self.rep_src.text().strip()
        out = self.rep_out.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select source PNG.")
            return
        if not out:
            QMessageBox.warning(self, "Error", "Set output path.")
            return
        try:
            if self.rep_type.currentIndex() == 0:
                from modules.background.replacer import replace_background_color
                replace_background_color(src, out, self._rep_color)
            else:
                bg = self.rep_bg_img.text().strip()
                if not os.path.exists(bg):
                    QMessageBox.warning(self, "Error", "Select background image.")
                    return
                from modules.background.replacer import replace_background_image
                replace_background_image(src, bg, out)
            self.event_bus.emit("log", {"level": "success", "msg": "BG replaced"})
            QMessageBox.information(self, "Done", f"Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _pick_open(self, le: QLineEdit, filt: str):
        p, _ = QFileDialog.getOpenFileName(self, "Select File", "", filt)
        if p:
            le.setText(p)

    def _pick_save(self, le: QLineEdit, filt: str):
        p, _ = QFileDialog.getSaveFileName(self, "Save File", "", filt)
        if p:
            le.setText(p)