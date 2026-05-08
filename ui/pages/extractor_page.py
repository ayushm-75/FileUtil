"""
Universal Extractor++ Page.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QLineEdit, QMessageBox,
    QCheckBox, QSpinBox
)
from PySide6.QtCore import QThread, Signal

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


class ExtractWorker(QThread):
    progress = Signal(int, str)
    done     = Signal(dict)
    error    = Signal(str)

    def __init__(self, filepath, output_dir, recursive, max_depth):
        super().__init__()
        self.filepath   = filepath
        self.output_dir = output_dir
        self.recursive  = recursive
        self.max_depth  = max_depth

    def run(self):
        try:
            from modules.extractor.extractor_engine import extract
            result = extract(
                self.filepath,
                self.output_dir,
                recursive=self.recursive,
                max_depth=self.max_depth,
                progress_cb=lambda p, m: self.progress.emit(p, m),
            )
            self.done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class ExtractorPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety    = safety
        self.output_dir = os.path.expanduser("~\\Desktop")
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(8)

        title = QLabel("Universal Extractor++")
        title.setStyleSheet("font-size:16px; font-weight:bold; color:#fff;")
        v.addWidget(title)

        v.addWidget(QLabel(
            "ZIP · 7z · RAR* · TAR · GZ · BZ2 · XZ · APK · EXE/SFX* · ISO*\n"
            "* RAR needs UnRAR on PATH · EXE/ISO need 7-Zip installed"
        ))

        drop = DropZone("Drop Archive Here")
        drop.files_dropped.connect(lambda p: self._set_file(p[0]) if p else None)
        v.addWidget(drop)

        # Source
        src_grp = QGroupBox("Archive File")
        sh = QHBoxLayout(src_grp)
        sh.setSpacing(6)
        self.src = QLineEdit()
        self.src.setPlaceholderText("Select archive…")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        sh.addWidget(self.src)
        sh.addWidget(browse)
        v.addWidget(src_grp)

        self.fmt_label = QLabel("Format: —")
        self.fmt_label.setStyleSheet("color:#007acc; font-size:12px;")
        v.addWidget(self.fmt_label)

        # Output
        out_grp = QGroupBox("Output Folder")
        oh = QHBoxLayout(out_grp)
        oh.setSpacing(6)
        self.out_label = QLabel(self.output_dir)
        self.out_label.setStyleSheet("color:#007acc;")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(self._browse_out)
        oh.addWidget(self.out_label, stretch=1)
        oh.addWidget(browse_out)
        v.addWidget(out_grp)

        # Options
        opt_grp = QGroupBox("Options")
        opt_h = QHBoxLayout(opt_grp)
        opt_h.setSpacing(12)
        self.recursive_cb = QCheckBox("Recursive")
        self.recursive_cb.setChecked(True)
        opt_h.addWidget(self.recursive_cb)
        opt_h.addWidget(QLabel("Max depth:"))
        self.depth_spin = QSpinBox()
        self.depth_spin.setRange(1, 10)
        self.depth_spin.setValue(3)
        self.depth_spin.setFixedWidth(60)
        opt_h.addWidget(self.depth_spin)
        opt_h.addStretch()
        v.addWidget(opt_grp)

        self.progress = ProgressWidget()
        v.addWidget(self.progress)

        run = QPushButton("Extract")
        run.setObjectName("primary")
        run.clicked.connect(self._do_extract)
        v.addWidget(run)

        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        v.addWidget(self.result_view, stretch=1)

    def _set_file(self, path: str):
        self.src.setText(path)
        from modules.extractor.extractor_engine import detect_archive_format
        fmt = detect_archive_format(path)
        self.fmt_label.setText(f"Detected Format: {fmt.upper()}")
        # Auto output dir
        stem = os.path.splitext(path)[0]
        self.output_dir = stem + "_extracted"
        self.out_label.setText(self.output_dir)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Archive", "",
            "Archives (*.zip *.7z *.rar *.tar *.gz *.bz2 *.xz *.tgz *.apk *.exe *.iso);;All Files (*)"
        )
        if path:
            self._set_file(path)

    def _browse_out(self):
        d = QFileDialog.getExistingDirectory(self, "Output Folder")
        if d:
            self.output_dir = d
            self.out_label.setText(d)

    def _do_extract(self):
        src = self.src.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select a valid archive."); return

        self.progress.set_indeterminate("Extracting...")
        self.result_view.clear()

        self.worker = ExtractWorker(
            src,
            self.output_dir,
            self.recursive_cb.isChecked(),
            self.depth_spin.value()
        )
        self.worker.progress.connect(lambda v, m: self.progress.set_progress(v, m))
        self.worker.done.connect(self._on_done)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_done(self, result: dict):
        self.progress.set_progress(100, "Done")
        lines = [
            f"Format:  {result.get('format', '?')}",
            f"Result:  {'✅ Success' if result.get('success') else '❌ Failed'}",
            f"Files:   {len(result.get('files', []))} extracted",
            f"Output:  {self.output_dir}",
        ]
        if result.get("errors"):
            lines.append(f"\nErrors ({len(result['errors'])}):")
            for e in result["errors"][:10]:
                lines.append(f"  ✘ {e}")
        if result.get("files"):
            lines.append(f"\nExtracted ({min(20,len(result['files']))} of {len(result['files'])}):")
            for f in result["files"][:20]:
                lines.append(f"  ✔ {f}")

        self.result_view.setPlainText("\n".join(lines))
        lvl = "success" if result.get("success") else "warning"
        self.event_bus.emit("log", {"level":lvl, "msg":f"Extraction: {len(result.get('files',[]))} files"})

    def _on_error(self, msg):
        self.progress.reset("Failed")
        self.event_bus.emit("log", {"level":"error","msg":msg})
        QMessageBox.critical(self, "Error", msg)