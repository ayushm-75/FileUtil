"""
Polyglot Builder + Viewer Page.
Fixed: file picker slots now have enforced heights and correct browse behavior.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QFileDialog, QTextEdit, QGroupBox, QTabWidget,
    QLineEdit, QMessageBox, QScrollArea, QSizePolicy, QDialog
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPixmap

from core.event_bus import EventBus
from core.safety import SafetyManager
from modules.polyglot.builder import PolyglotBuilder
from modules.polyglot.validator import PolyglotValidator
from modules.polyglot.structure_viewer import PolyglotStructureViewer


class PolyglotPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus  = event_bus
        self.safety     = safety
        self.builder    = PolyglotBuilder()
        self.validator  = PolyglotValidator()
        self.viewer     = PolyglotStructureViewer()
        self.file_slots: dict[str, QLineEdit] = {}
        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout()
        root.setSpacing(10)
        root.setContentsMargins(12, 12, 12, 12)

        title = QLabel("Polyglot File Builder")
        title.setProperty("heading", True)
        root.addWidget(title)

        warn = QLabel(
            "ℹ️  Double polyglots are reliable. "
            "Triple polyglots are EXPERIMENTAL — may not work in all readers."
        )
        warn.setWordWrap(True)
        warn.setStyleSheet(
            "color:#ffcc00; padding:8px; background:#2a2000; border-radius:4px;"
        )
        root.addWidget(warn)

        tabs = QTabWidget()
        tabs.addTab(self._build_builder_tab(), "🔨  Builder")
        tabs.addTab(self._build_viewer_tab(),  "🔍  Polyglot Viewer")
        root.addWidget(tabs)

        self.setLayout(root)

    # ── Builder Tab ───────────────────────────────────────────────────────────

    def _build_builder_tab(self):
        w      = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(12)

        # Mode selector
        mode_box    = QGroupBox("Polyglot Type")
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Mode:"))

        self.mode_combo = QComboBox()
        self.mode_combo.setMinimumHeight(36)
        self.mode_combo.addItems([
            "ZIP + PNG   (Reliable)",
            "ZIP + PDF   (Reliable)",
            "HTML + ZIP  (Reliable)",
            "ZIP + PDF + PNG   [EXPERIMENTAL]",
        ])
        self.mode_combo.currentIndexChanged.connect(self._update_slots)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch()
        mode_box.setLayout(mode_layout)
        layout.addWidget(mode_box)

        # Dynamic file slots
        self.slots_box    = QGroupBox("Input Files")
        self.slots_layout = QVBoxLayout()
        self.slots_layout.setSpacing(8)
        self.slots_box.setLayout(self.slots_layout)
        layout.addWidget(self.slots_box)

        # Output path
        out_box    = QGroupBox("Output File")
        out_layout = QHBoxLayout()
        self.out_path = QLineEdit()
        self.out_path.setPlaceholderText("Output file path...")
        self.out_path.setMinimumHeight(36)
        browse_out = QPushButton("Browse…")
        browse_out.setMinimumHeight(36)
        browse_out.clicked.connect(self._browse_output)
        out_layout.addWidget(self.out_path)
        out_layout.addWidget(browse_out)
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        build_btn = QPushButton("🔨  Build Polyglot")
        build_btn.setObjectName("primary")
        build_btn.setMinimumHeight(40)
        build_btn.clicked.connect(self._build)

        validate_btn = QPushButton("✅  Validate File")
        validate_btn.setMinimumHeight(40)
        validate_btn.clicked.connect(self._validate)

        analyze_btn = QPushButton("🔍  Structure View")
        analyze_btn.setMinimumHeight(40)
        analyze_btn.clicked.connect(self._analyze)

        btn_row.addWidget(build_btn)
        btn_row.addWidget(validate_btn)
        btn_row.addWidget(analyze_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Result view
        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setMinimumHeight(120)
        self.result_view.setPlaceholderText("Results will appear here…")
        layout.addWidget(self.result_view)

        w.setLayout(layout)
        self._update_slots(0)   # populate initial slots
        return w

    # ── Slot management ───────────────────────────────────────────────────────

    def _clear_slots(self):
        while self.slots_layout.count():
            item = self.slots_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.file_slots.clear()

    def _add_slot(self, label: str, key: str, file_filter: str = "All Files (*)"):
        """Add one file-input row with a properly wired browse button."""
        row_widget  = QWidget()
        row_layout  = QHBoxLayout()
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)

        lbl = QLabel(f"{label}:")
        lbl.setFixedWidth(100)
        lbl.setStyleSheet("color:#dcdcdc; font-weight:bold;")

        path_edit = QLineEdit()
        path_edit.setPlaceholderText(f"Select {label}…")
        path_edit.setMinimumHeight(36)

        btn = QPushButton("Browse…")
        btn.setMinimumHeight(36)
        btn.setMinimumWidth(90)

        # ── Critical: capture by value to avoid closure bug ───────────────────
        def _make_handler(le=path_edit, lbl_name=label, filt=file_filter):
            def _handler():
                path, _ = QFileDialog.getOpenFileName(
                    self, f"Select {lbl_name}", "", filt
                )
                if path:
                    le.setText(path)
            return _handler

        btn.clicked.connect(_make_handler())

        row_layout.addWidget(lbl)
        row_layout.addWidget(path_edit, stretch=1)
        row_layout.addWidget(btn)
        row_widget.setLayout(row_layout)

        self.slots_layout.addWidget(row_widget)
        self.file_slots[key] = path_edit

    def _update_slots(self, index: int):
        self._clear_slots()
        if index == 0:    # ZIP + PNG
            self._add_slot("ZIP File", "zip", "ZIP Archive (*.zip)")
            self._add_slot("PNG File", "png", "PNG Image (*.png)")
        elif index == 1:  # ZIP + PDF
            self._add_slot("ZIP File", "zip", "ZIP Archive (*.zip)")
            self._add_slot("PDF File", "pdf", "PDF Document (*.pdf)")
        elif index == 2:  # HTML + ZIP
            self._add_slot("HTML File", "html", "HTML File (*.html *.htm)")
            self._add_slot("ZIP File",  "zip",  "ZIP Archive (*.zip)")
        elif index == 3:  # Triple
            self._add_slot("ZIP File", "zip", "ZIP Archive (*.zip)")
            self._add_slot("PDF File", "pdf", "PDF Document (*.pdf)")
            self._add_slot("PNG File", "png", "PNG Image (*.png)")

    def _browse_output(self):
        idx     = self.mode_combo.currentIndex()
        ext_map = {0: "*.png", 1: "*.pdf", 2: "*.html", 3: "*.png"}
        filt    = f"Output File ({ext_map.get(idx,'*.*')});;All Files (*)"
        path, _ = QFileDialog.getSaveFileName(self, "Save Polyglot Output", "", filt)
        if path:
            self.out_path.setText(path)

    # ── Actions ───────────────────────────────────────────────────────────────

    def _get_paths(self) -> dict:
        return {k: v.text().strip() for k, v in self.file_slots.items()}

    def _build(self):
        paths = self._get_paths()
        out   = self.out_path.text().strip()
        if not out:
            QMessageBox.warning(self, "Error", "Set output path first."); return
        for k, v in paths.items():
            if not v or not os.path.exists(v):
                QMessageBox.warning(self, "Error", f"Missing or invalid file: {k}"); return

        idx = self.mode_combo.currentIndex()
        try:
            if idx == 0:
                r = self.builder.build_zip_png(paths["zip"], paths["png"], out)
            elif idx == 1:
                r = self.builder.build_zip_pdf(paths["zip"], paths["pdf"], out)
            elif idx == 2:
                r = self.builder.build_html_zip(paths["html"], paths["zip"], out)
            elif idx == 3:
                r = self.builder.build_triple_zip_pdf_png(
                    paths["zip"], paths["pdf"], paths["png"], out
                )
            text = "\n".join(f"{k}: {v}" for k, v in r.items())
            self.result_view.setText(f"✅ Build successful!\n\n{text}")
            self.event_bus.emit("log", {"level":"success","msg":f"Polyglot built: {out}"})
        except Exception as e:
            self.result_view.setText(f"❌ Error: {e}")
            self.event_bus.emit("log", {"level":"error","msg":str(e)})

    def _validate(self):
        out = self.out_path.text().strip()
        if not out or not os.path.exists(out):
            QMessageBox.warning(self, "Error", "Build a polyglot first."); return
        result = self.validator.detect_polyglot(out)
        lines  = [
            f"Formats detected: {result['detected_formats']}",
            f"Is polyglot:      {result['is_polyglot']}",
        ]
        self.result_view.setText("\n".join(lines))

    def _analyze(self):
        out = self.out_path.text().strip()
        if not out or not os.path.exists(out):
            QMessageBox.warning(self, "Error", "Build a polyglot first."); return
        analysis = self.viewer.analyze(out)
        report   = self.viewer.format_report(analysis)
        self.result_view.setText(report)

    # ── Viewer Tab ────────────────────────────────────────────────────────────

    def _build_viewer_tab(self):
        w      = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(12)

        in_box    = QGroupBox("Analyze Any File for Polyglot Signatures")
        in_layout = QHBoxLayout()
        self.view_src = QLineEdit()
        self.view_src.setPlaceholderText("Select any file to analyze…")
        self.view_src.setMinimumHeight(36)
        browse = QPushButton("Browse…")
        browse.setMinimumHeight(36)
        browse.clicked.connect(self._browse_view)
        analyze_btn = QPushButton("Analyze")
        analyze_btn.setObjectName("primary")
        analyze_btn.setMinimumHeight(36)
        analyze_btn.clicked.connect(self._do_view_analyze)
        in_layout.addWidget(self.view_src)
        in_layout.addWidget(browse)
        in_layout.addWidget(analyze_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        self.view_result = QTextEdit()
        self.view_result.setReadOnly(True)
        self.view_result.setMinimumHeight(200)
        layout.addWidget(self.view_result)

        open_box    = QGroupBox("Open File As")
        open_layout = QHBoxLayout()
        open_img = QPushButton("🖼️  Open as Image")
        open_img.setMinimumHeight(36)
        open_img.clicked.connect(self._open_as_image)
        open_hex = QPushButton("🔢  Open as Hex")
        open_hex.setMinimumHeight(36)
        open_hex.clicked.connect(self._open_as_hex)
        open_layout.addWidget(open_img)
        open_layout.addWidget(open_hex)
        open_layout.addStretch()
        open_box.setLayout(open_layout)
        layout.addWidget(open_box)

        w.setLayout(layout)
        return w

    def _browse_view(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", "All Files (*)")
        if path:
            self.view_src.setText(path)

    def _do_view_analyze(self):
        path = self.view_src.text().strip()
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Error", "Select a file."); return
        analysis = self.viewer.analyze(path)
        report   = self.viewer.format_report(analysis)
        self.view_result.setPlainText(report)

    def _open_as_image(self):
        path = self.view_src.text().strip()
        if not path:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Image View")
        dlg.resize(820, 620)
        lbl = QLabel()
        lbl.setAlignment(Qt.AlignCenter)
        px = QPixmap(path)
        if px.isNull():
            lbl.setText("Cannot render as image.")
        else:
            lbl.setPixmap(px.scaled(800, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        vl = QVBoxLayout()
        vl.addWidget(lbl)
        dlg.setLayout(vl)
        dlg.exec()

    def _open_as_hex(self):
        path = self.view_src.text().strip()
        if not path:
            return
        from modules.previewer.hex_viewer import generate_hex_dump
        with open(path, "rb") as f:
            data = f.read(8192)
        dlg = QDialog(self)
        dlg.setWindowTitle("Hex View — first 8 KB")
        dlg.resize(920, 640)
        te = QTextEdit()
        te.setReadOnly(True)
        te.setFont(QFont("Consolas", 10))
        te.setStyleSheet("background:#111; color:#00ff88;")
        te.setPlainText(generate_hex_dump(data))
        vl = QVBoxLayout()
        vl.addWidget(te)
        dlg.setLayout(vl)
        dlg.exec()