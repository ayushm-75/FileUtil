"""
Converter Page UI.
Handles image, audio, video, document conversions.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QComboBox, QFileDialog, QListWidget,
    QListWidgetItem, QMessageBox, QGroupBox, QCheckBox
)
from PySide6.QtCore import Qt, QThread, Signal

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget
from utils.file_utils import get_extension, get_filename_stem
from utils.path_utils import unique_output_path


# ── Worker thread ─────────────────────────────────────────────────────────────

class ConvertWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(int, int)  # success_count, fail_count
    error    = Signal(str)

    def __init__(self, files, target_fmt, out_dir, safety):
        super().__init__()
        self.files = files
        self.target_fmt = target_fmt
        self.out_dir = out_dir
        self.safety = safety

    def run(self):
        success, fail = 0, 0
        total = len(self.files)

        for i, filepath in enumerate(self.files):
            pct = int((i / total) * 100)
            self.progress.emit(pct, f"Converting {os.path.basename(filepath)}...")
            try:
                self._convert(filepath)
                success += 1
            except Exception as e:
                self.error.emit(f"Failed: {os.path.basename(filepath)} — {e}")
                fail += 1

        self.progress.emit(100, "Done")
        self.finished.emit(success, fail)

    def _convert(self, input_path: str):
        ext    = get_extension(input_path)
        fmt    = self.target_fmt
        stem   = get_filename_stem(input_path)
        out_path = unique_output_path(self.out_dir, stem, fmt)

        # ── Image ↔ Image ──────────────────────────────────────────────────
        if ext in ["png","jpg","jpeg","webp","bmp","tiff"] and \
           fmt in ["png","jpg","jpeg","webp","bmp","tiff"]:
            from modules.converter.image_converter import convert_image
            token, temp = self.safety.create_temp_output(fmt)
            convert_image(input_path, temp, fmt)
            self.safety.approve(token, out_path)

        # ── Audio ↔ Audio ──────────────────────────────────────────────────
        elif ext in ["mp3","wav"] and fmt in ["mp3","wav"]:
            from modules.converter.audio_converter import convert_audio
            token, temp = self.safety.create_temp_output(fmt)
            convert_audio(input_path, temp, fmt)
            self.safety.approve(token, out_path)

        # ── Video ↔ Video ──────────────────────────────────────────────────
        elif ext in ["mp4","avi"] and fmt in ["mp4","avi"]:
            from modules.converter.video_converter import convert_video
            token, temp = self.safety.create_temp_output(fmt)
            convert_video(input_path, temp, fmt)
            self.safety.approve(token, out_path)

        # ── PDF → TXT ──────────────────────────────────────────────────────
        elif ext == "pdf" and fmt == "txt":
            from modules.converter.document_converter import pdf_to_text
            token, temp = self.safety.create_temp_output("txt")
            pdf_to_text(input_path, temp)
            self.safety.approve(token, out_path)

        # ── TXT → PDF ──────────────────────────────────────────────────────
        elif ext == "txt" and fmt == "pdf":
            from modules.converter.document_converter import text_to_pdf
            token, temp = self.safety.create_temp_output("pdf")
            text_to_pdf(input_path, temp)
            self.safety.approve(token, out_path)

        # ── DOCX → PDF ─────────────────────────────────────────────────────
        elif ext == "docx" and fmt == "pdf":
            from modules.converter.document_converter import docx_to_pdf
            token, temp = self.safety.create_temp_output("pdf")
            docx_to_pdf(input_path, temp)
            self.safety.approve(token, out_path)

        # ── PDF → DOCX ─────────────────────────────────────────────────────
        elif ext == "pdf" and fmt == "docx":
            from modules.converter.document_converter import pdf_to_docx
            token, temp = self.safety.create_temp_output("docx")
            pdf_to_docx(input_path, temp)
            self.safety.approve(token, out_path)

        # ── DOCX → TXT ─────────────────────────────────────────────────────
        elif ext == "docx" and fmt == "txt":
            from modules.converter.document_converter import docx_to_text
            token, temp = self.safety.create_temp_output("txt")
            docx_to_text(input_path, temp)
            self.safety.approve(token, out_path)

        # ── TXT → DOCX ─────────────────────────────────────────────────────
        elif ext == "txt" and fmt == "docx":
            from modules.converter.document_converter import text_to_docx
            token, temp = self.safety.create_temp_output("docx")
            text_to_docx(input_path, temp)
            self.safety.approve(token, out_path)

        # ── DOC → PDF ──────────────────────────────────────────────────────
        elif ext == "doc" and fmt == "pdf":
            from modules.converter.document_converter import doc_to_pdf
            token, temp = self.safety.create_temp_output("pdf")
            doc_to_pdf(input_path, temp)
            self.safety.approve(token, out_path)

        # ── DOC → DOCX ─────────────────────────────────────────────────────
        elif ext == "doc" and fmt == "docx":
            from modules.converter.document_converter import doc_to_docx
            token, temp = self.safety.create_temp_output("docx")
            doc_to_docx(input_path, temp)
            self.safety.approve(token, out_path)

        else:
            raise ValueError(f"Unsupported conversion: {ext} → {fmt}")


# ── Page UI ───────────────────────────────────────────────────────────────────

class ConverterPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety = safety
        self.output_dir = os.path.expanduser("~\\Desktop")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(12)

        # Title
        title = QLabel("Ultimate File Converter")
        title.setProperty("heading", True)
        layout.addWidget(title)

        # Drop zone
        self.drop_zone = DropZone("Drag & Drop Files Here  (or click 'Add Files')")
        self.drop_zone.files_dropped.connect(self._add_files)
        layout.addWidget(self.drop_zone)

        # Options row
        opts = QGroupBox("Conversion Options")
        opts_layout = QHBoxLayout()

        opts_layout.addWidget(QLabel("Target Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems([
            "png", "jpg", "webp", "bmp", "tiff",
            "pdf", "txt", "docx",
            "mp3", "wav",
            "mp4", "avi"
        ])
        opts_layout.addWidget(self.format_combo)

        opts_layout.addWidget(QLabel("Output Folder:"))
        self.out_label = QLabel(self.output_dir)
        self.out_label.setStyleSheet("color:#007acc;")
        out_btn = QPushButton("Browse")
        out_btn.clicked.connect(self._browse_output)
        opts_layout.addWidget(self.out_label)
        opts_layout.addWidget(out_btn)
        opts_layout.addStretch()

        opts.setLayout(opts_layout)
        layout.addWidget(opts)

        # File list
        list_box = QGroupBox("Files Queue")
        list_layout = QVBoxLayout()
        self.file_list = QListWidget()
        self.file_list.setAlternatingRowColors(True)

        list_btns = QHBoxLayout()
        add_btn = QPushButton("Add Files")
        add_btn.clicked.connect(self._browse_files)
        clear_btn = QPushButton("Clear List")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.file_list.clear)
        list_btns.addWidget(add_btn)
        list_btns.addWidget(clear_btn)
        list_btns.addStretch()

        list_layout.addLayout(list_btns)
        list_layout.addWidget(self.file_list)
        list_box.setLayout(list_layout)
        layout.addWidget(list_box)

        # Progress
        self.progress = ProgressWidget()
        layout.addWidget(self.progress)

        # Convert button
        self.convert_btn = QPushButton("Convert All")
        self.convert_btn.setObjectName("primary")
        self.convert_btn.setFixedHeight(40)
        self.convert_btn.clicked.connect(self._start_conversion)
        layout.addWidget(self.convert_btn)

        self.setLayout(layout)

    # ── Handlers ──────────────────────────────────────────────────────────────

    def _add_files(self, paths: list):
        for p in paths:
            if self.file_list.findItems(p, Qt.MatchExactly):
                continue
            self.file_list.addItem(p)
        self.event_bus.emit("log", {"level":"info","msg":f"Added {len(paths)} file(s)"})

    def _browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select Files", "", "All Files (*)")
        if files:
            self._add_files(files)

    def _browse_output(self):
        d = QFileDialog.getExistingDirectory(self, "Select Output Folder", self.output_dir)
        if d:
            self.output_dir = d
            self.out_label.setText(d)

    def _start_conversion(self):
        count = self.file_list.count()
        if count == 0:
            QMessageBox.warning(self, "No Files", "Add files to the queue first.")
            return

        files = [self.file_list.item(i).text() for i in range(count)]
        target = self.format_combo.currentText()

        self.convert_btn.setEnabled(False)
        self.progress.set_indeterminate("Starting...")

        self.worker = ConvertWorker(files, target, self.output_dir, self.safety)
        self.worker.progress.connect(lambda v, t: self.progress.set_progress(v, t))
        self.worker.error.connect(lambda m: self.event_bus.emit("log",{"level":"error","msg":m}))
        self.worker.finished.connect(self._on_done)
        self.worker.start()

    def _on_done(self, success: int, fail: int):
        self.convert_btn.setEnabled(True)
        self.progress.set_determinate()
        self.progress.set_progress(100, f"Done — {success} converted, {fail} failed")
        self.event_bus.emit("log", {
            "level": "success",
            "msg": f"Conversion complete: {success} OK, {fail} failed"
        })
        self.event_bus.emit("status", {"msg": f"Conversion done — {success}/{success+fail}"})