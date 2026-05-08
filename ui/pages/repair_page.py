"""
File Repair Tool Page.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QLineEdit, QMessageBox,
    QTabWidget, QComboBox
)
from PySide6.QtCore import QThread, Signal

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


class RepairWorker(QThread):
    done  = Signal(dict)
    error = Signal(str)

    def __init__(self, mode: str, input_path: str, output_path: str):
        super().__init__()
        self.mode        = mode
        self.input_path  = input_path
        self.output_path = output_path

    def run(self):
        try:
            if self.mode == "image":
                from modules.repair.image_repair import repair_image
                result = repair_image(self.input_path, self.output_path)
            elif self.mode == "zip":
                from modules.repair.zip_repair import repair_zip
                result = repair_zip(self.input_path, self.output_path)
            elif self.mode == "pdf":
                from modules.repair.pdf_repair import repair_pdf
                result = repair_pdf(self.input_path, self.output_path)
            else:
                result = {"success": False, "notes": ["Unknown mode"], "warnings": []}
            self.done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class RepairPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus   = event_bus
        self.safety      = safety
        self._temp_token = None
        self._temp_path  = None
        self._orig_path  = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)

        title = QLabel("File Repair Tool")
        title.setProperty("heading", True)
        layout.addWidget(title)

        layout.addWidget(QLabel(
            "ℹ️  Repairs are attempted on a temp copy first. "
            "You review the result before applying to original."
        ))

        # Drop zone
        drop = DropZone("Drop Corrupted File Here")
        drop.files_dropped.connect(lambda paths: self._set_file(paths[0]) if paths else None)
        layout.addWidget(drop)

        # File input
        in_box = QGroupBox("Corrupted File")
        in_layout = QHBoxLayout()
        self.src = QLineEdit()
        self.src.setPlaceholderText("Select corrupted file...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        in_layout.addWidget(self.src)
        in_layout.addWidget(browse)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        # Mode auto-detect label
        self.mode_label = QLabel("Mode: (select a file)")
        self.mode_label.setStyleSheet("color:#888; padding:4px;")
        layout.addWidget(self.mode_label)

        # Output
        out_box = QGroupBox("Repaired Output")
        out_layout = QHBoxLayout()
        self.out = QLineEdit()
        self.out.setPlaceholderText("Output path (auto-filled)...")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(self._browse_out)
        out_layout.addWidget(self.out)
        out_layout.addWidget(browse_out)
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        self.progress = ProgressWidget()
        layout.addWidget(self.progress)

        # Buttons
        btn_row = QHBoxLayout()
        self.repair_btn = QPushButton("Attempt Repair (Preview)")
        self.repair_btn.setObjectName("primary")
        self.repair_btn.setFixedHeight(38)
        self.repair_btn.clicked.connect(self._do_repair)

        self.apply_btn = QPushButton("Apply to Original")
        self.apply_btn.setEnabled(False)
        self.apply_btn.setFixedHeight(38)
        self.apply_btn.clicked.connect(self._apply)

        self.discard_btn = QPushButton("Discard")
        self.discard_btn.setObjectName("danger")
        self.discard_btn.setEnabled(False)
        self.discard_btn.setFixedHeight(38)
        self.discard_btn.clicked.connect(self._discard)

        btn_row.addWidget(self.repair_btn)
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(self.discard_btn)
        layout.addLayout(btn_row)

        # Result log
        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setPlaceholderText("Repair results will appear here...")
        layout.addWidget(self.result_view)

        self.setLayout(layout)

    def _set_file(self, path: str):
        self.src.setText(path)
        ext = os.path.splitext(path)[1].lower()
        if ext in [".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tiff"]:
            mode = "image"
        elif ext == ".zip":
            mode = "zip"
        elif ext == ".pdf":
            mode = "pdf"
        else:
            mode = "unknown"
        self.mode_label.setText(f"Mode: {mode.upper()}")
        self._mode = mode

        # Auto-set output path
        stem    = os.path.splitext(path)[0]
        if mode == "zip":
            self.out.setText(stem + "_recovered")
        else:
            self.out.setText(stem + "_repaired" + os.path.splitext(path)[1])

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Corrupted File", "",
            "All Files (*);;Images (*.png *.jpg *.jpeg);;ZIP (*.zip);;PDF (*.pdf)"
        )
        if path:
            self._set_file(path)

    def _browse_out(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Repaired File", "", "All Files (*)")
        if path:
            self.out.setText(path)

    def _do_repair(self):
        src  = self.src.text().strip()
        out  = self.out.text().strip()
        mode = getattr(self, "_mode", "unknown")

        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select a valid file."); return
        if not out:
            QMessageBox.warning(self, "Error", "Set output path."); return
        if mode == "unknown":
            QMessageBox.warning(
                self, "Unsupported",
                "Only PNG, JPG, ZIP, PDF repair is supported."
            ); return

        # Create temp output
        ext = os.path.splitext(out)[1] or ""
        self._temp_token, self._temp_path = self.safety.create_temp_output(ext or ".tmp")
        self._orig_path = src

        self.progress.set_indeterminate("Repairing...")
        self.repair_btn.setEnabled(False)

        # ZIP uses directory output
        if mode == "zip":
            import tempfile
            self._temp_path = tempfile.mkdtemp(dir="temp")

        self.worker = RepairWorker(mode, src, self._temp_path)
        self.worker.done.connect(lambda r: self._on_done(r, out))
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_done(self, result: dict, final_out: str):
        self.progress.set_progress(100, "Done")
        self.repair_btn.setEnabled(True)

        lines = []
        status = "✅ SUCCESS" if result.get("success") else "⚠️  PARTIAL / FAILED"
        lines.append(f"Result: {status}")
        if result.get("method"):
            lines.append(f"Method: {result['method']}")
        if result.get("pages"):
            lines.append(f"Pages:  {result['pages']}")
        if result.get("recovered_files"):
            lines.append(f"\nRecovered files ({len(result['recovered_files'])}):")
            for f in result["recovered_files"][:20]:
                lines.append(f"  ✔ {f}")
        if result.get("failed_files"):
            lines.append(f"\nFailed ({len(result['failed_files'])}):")
            for name, err in result["failed_files"][:5]:
                lines.append(f"  ✘ {name}: {err}")
        if result.get("notes"):
            lines.append("\nNotes:")
            for n in result["notes"]:
                lines.append(f"  • {n}")
        if result.get("warnings"):
            lines.append("\nWarnings:")
            for w in result["warnings"]:
                lines.append(f"  ⚠ {w}")

        self.result_view.setPlainText("\n".join(lines))
        self._final_out = final_out

        if result.get("success"):
            self.apply_btn.setEnabled(True)
            self.discard_btn.setEnabled(True)
            self.event_bus.emit("log", {"level":"success","msg":"Repair succeeded (preview ready)"})
        else:
            self.event_bus.emit("log", {"level":"warning","msg":"Repair partially failed"})

    def _apply(self):
        """Move temp result to final output path."""
        if not self._temp_path or not self._final_out:
            return
        try:
            import shutil
            if os.path.isdir(self._temp_path):
                if os.path.exists(self._final_out):
                    shutil.rmtree(self._final_out)
                shutil.move(self._temp_path, self._final_out)
            else:
                self.safety.approve(self._temp_token, self._final_out)

            self.apply_btn.setEnabled(False)
            self.discard_btn.setEnabled(False)
            self.result_view.append(f"\n✅ Saved to: {self._final_out}")
            self.event_bus.emit("log", {"level":"success","msg":f"Repair saved: {self._final_out}"})
            QMessageBox.information(self, "Done", f"Repaired file saved:\n{self._final_out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _discard(self):
        if self._temp_token:
            self.safety.discard(self._temp_token)
        self.apply_btn.setEnabled(False)
        self.discard_btn.setEnabled(False)
        self.result_view.append("\n🗑️  Temp file discarded.")
        self.event_bus.emit("log", {"level":"info","msg":"Repair discarded."})

    def _on_error(self, msg: str):
        self.progress.reset("Failed")
        self.repair_btn.setEnabled(True)
        self.event_bus.emit("log", {"level":"error","msg":msg})
        QMessageBox.critical(self, "Repair Error", msg)