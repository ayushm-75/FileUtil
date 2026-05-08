"""
Universal Compressor Page.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QLineEdit, QMessageBox,
    QComboBox, QCheckBox, QListWidget
)
from PySide6.QtCore import QThread, Signal

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


class CompressWorker(QThread):
    progress = Signal(int, str)
    done     = Signal(dict)
    error    = Signal(str)

    def __init__(self, sources, output_path, mode, skip_compressed):
        super().__init__()
        self.sources          = sources
        self.output_path      = output_path
        self.mode             = mode
        self.skip_compressed  = skip_compressed

    def run(self):
        try:
            from modules.compressor.compressor_engine import compress_zip, compress_7z
            cb = lambda p, m: self.progress.emit(p, m)

            if self.mode in ("fast", "balanced"):
                level  = 1 if self.mode == "fast" else 6
                result = compress_zip(
                    self.sources, self.output_path,
                    level=level,
                    skip_compressed=self.skip_compressed,
                    progress_cb=cb
                )
            else:  # maximum
                result = compress_7z(
                    self.sources, self.output_path,
                    skip_compressed=self.skip_compressed,
                    progress_cb=cb
                )
            self.done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class CompressorPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety    = safety
        self._sources  = []
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(8)

        title = QLabel("Universal Compressor")
        title.setStyleSheet("font-size:16px; font-weight:bold; color:#fff;")
        v.addWidget(title)

        drop = DropZone("Drop Files or Folders Here")
        drop.files_dropped.connect(self._add_sources)
        v.addWidget(drop)

        # Source list
        src_grp = QGroupBox("Files / Folders")
        sv = QVBoxLayout(src_grp)
        sv.setSpacing(6)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        add_f = QPushButton("Add Files")
        add_f.clicked.connect(self._browse_files)
        add_d = QPushButton("Add Folder")
        add_d.clicked.connect(self._browse_folder)
        clr   = QPushButton("Clear")
        clr.setObjectName("danger")
        clr.clicked.connect(self._clear)
        btn_row.addWidget(add_f)
        btn_row.addWidget(add_d)
        btn_row.addWidget(clr)
        btn_row.addStretch()
        sv.addLayout(btn_row)
        self.src_list = QListWidget()
        self.src_list.setFixedHeight(100)
        self.src_list.setAlternatingRowColors(True)
        sv.addWidget(self.src_list)
        v.addWidget(src_grp)

        # Mode
        opt_grp = QGroupBox("Options")
        oh = QHBoxLayout(opt_grp)
        oh.setSpacing(10)
        oh.addWidget(QLabel("Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Fast (ZIP lv1)", "Balanced (ZIP lv6)", "Maximum (7z)"])
        self.mode_combo.currentIndexChanged.connect(self._update_output_ext)
        oh.addWidget(self.mode_combo)
        self.skip_cb = QCheckBox("Skip already-compressed")
        self.skip_cb.setChecked(True)
        oh.addWidget(self.skip_cb)
        oh.addStretch()
        v.addWidget(opt_grp)

        # Output
        out_grp = QGroupBox("Output Archive")
        oh2 = QHBoxLayout(out_grp)
        oh2.setSpacing(6)
        self.out_path = QLineEdit()
        self.out_path.setPlaceholderText("Output archive path…")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(self._browse_out)
        oh2.addWidget(self.out_path)
        oh2.addWidget(browse_out)
        v.addWidget(out_grp)

        self.progress = ProgressWidget()
        v.addWidget(self.progress)

        run = QPushButton("Compress")
        run.setObjectName("primary")
        run.clicked.connect(self._do_compress)
        v.addWidget(run)

        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setFixedHeight(100)
        v.addWidget(self.result_view)

        v.addStretch()

    def _update_output_ext(self, idx):
        current = self.out_path.text()
        if not current:
            return
        base = current.rsplit(".", 1)[0] if "." in current else current
        ext  = ".zip" if idx < 2 else ".7z"
        self.out_path.setText(base + ext)

    def _add_sources(self, paths):
        for p in paths:
            if p not in self._sources:
                self._sources.append(p)
                self.src_list.addItem(p)
        self._auto_output()

    def _browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Add Files", "", "All Files (*)")
        self._add_sources(files)

    def _browse_folder(self):
        d = QFileDialog.getExistingDirectory(
            self, "Add Folder", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        if d:
            self._add_sources([d])

    def _clear(self):
        self._sources.clear()
        self.src_list.clear()

    def _auto_output(self):
        if not self._sources:
            return
        first   = self._sources[0]
        stem    = os.path.splitext(first)[0] if os.path.isfile(first) else first
        ext     = ".zip" if self.mode_combo.currentIndex() < 2 else ".7z"
        default = stem + "_compressed" + ext
        self.out_path.setText(default)

    def _browse_out(self):
        idx    = self.mode_combo.currentIndex()
        filt   = "ZIP (*.zip)" if idx < 2 else "7-Zip (*.7z)"
        path, _ = QFileDialog.getSaveFileName(self, "Save Archive", "", filt)
        if path:
            self.out_path.setText(path)

    def _do_compress(self):
        if not self._sources:
            QMessageBox.warning(self, "Error", "Add files or folders first."); return
        out = self.out_path.text().strip()
        if not out:
            QMessageBox.warning(self, "Error", "Set output path."); return

        modes    = ["fast", "balanced", "maximum"]
        mode     = modes[self.mode_combo.currentIndex()]
        skip     = self.skip_cb.isChecked()

        # Safety: operate on temp output
        ext             = ".zip" if mode != "maximum" else ".7z"
        token, temp_out = self.safety.create_temp_output(ext)

        self.progress.set_indeterminate("Compressing...")
        self.worker = CompressWorker(self._sources, temp_out, mode, skip)
        self.worker.progress.connect(lambda v, m: self.progress.set_progress(v, m))
        self.worker.done.connect(lambda r: self._on_done(r, token, out))
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_done(self, result, token, out):
        self.progress.set_progress(100, "Done")
        if result.get("success"):
            self.safety.approve(token, out)
            size = os.path.getsize(out) if os.path.exists(out) else 0
            from utils.file_utils import human_size
            lines = [
                f"✅ Success",
                f"Output:  {out}",
                f"Size:    {human_size(size)}",
                f"Added:   {result['files_added']} files",
                f"Skipped: {result['files_skipped']} (already compressed)",
            ]
            self.result_view.setPlainText("\n".join(lines))
            self.event_bus.emit("log",{"level":"success","msg":f"Compressed: {out}"})
            QMessageBox.information(self, "Done", f"Archive created:\n{out}")
        else:
            self.safety.discard(token)
            errs = "\n".join(result.get("errors",[]))
            self.result_view.setPlainText(f"❌ Failed:\n{errs}")
            self.event_bus.emit("log",{"level":"error","msg":"Compression failed"})

    def _on_error(self, msg):
        self.progress.reset("Failed")
        self.event_bus.emit("log",{"level":"error","msg":msg})
        QMessageBox.critical(self, "Error", msg)