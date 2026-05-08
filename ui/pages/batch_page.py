"""
Batch Processing Page.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QListWidget, QComboBox, QGroupBox, QMessageBox,
    QLineEdit
)
from PySide6.QtCore import QThread, Signal
from core.event_bus import EventBus
from core.safety import SafetyManager
from modules.batch.rules import BUILTIN_RULES
from modules.batch.batch_engine import BatchEngine
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


class BatchWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(dict)

    def __init__(self, engine, files, rule, out_dir):
        super().__init__()
        self.engine = engine
        self.files = files
        self.rule = rule
        self.out_dir = out_dir

    def run(self):
        def cb(pct, msg):
            self.progress.emit(pct, msg)
        self.engine.progress_cb = cb
        result = self.engine.run(self.files, self.rule, self.out_dir)
        self.finished.emit(result)


class BatchPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety = safety
        self.engine = BatchEngine(safety)
        self.output_dir = os.path.expanduser("~\\Desktop")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)

        title = QLabel("Batch Processing Engine")
        title.setProperty("heading", True)
        layout.addWidget(title)

        drop = DropZone("Drag & Drop Files or Folders Here")
        drop.files_dropped.connect(self._add_files)
        layout.addWidget(drop)

        # File list
        list_box = QGroupBox("File Queue")
        list_layout = QVBoxLayout()
        self.file_list = QListWidget()
        self.file_list.setAlternatingRowColors(True)
        list_btns = QHBoxLayout()
        add_btn = QPushButton("Add Files")
        add_btn.clicked.connect(self._browse_files)
        add_dir_btn = QPushButton("Add Folder")
        add_dir_btn.clicked.connect(self._browse_folder)
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.file_list.clear)
        list_btns.addWidget(add_btn)
        list_btns.addWidget(add_dir_btn)
        list_btns.addWidget(clear_btn)
        list_btns.addStretch()
        list_layout.addLayout(list_btns)
        list_layout.addWidget(self.file_list)
        list_box.setLayout(list_layout)
        layout.addWidget(list_box)

        # Rule
        rule_box = QGroupBox("Rule")
        rule_layout = QHBoxLayout()
        self.rule_combo = QComboBox()
        for r in BUILTIN_RULES:
            self.rule_combo.addItem(r.name)
        self.rule_combo.currentIndexChanged.connect(self._update_desc)
        self.rule_desc = QLabel()
        self.rule_desc.setStyleSheet("color:#888;")
        self._update_desc(0)
        rule_layout.addWidget(self.rule_combo)
        rule_layout.addWidget(self.rule_desc)
        rule_layout.addStretch()
        rule_box.setLayout(rule_layout)
        layout.addWidget(rule_box)

        # Output
        out_box = QGroupBox("Output Folder")
        out_layout = QHBoxLayout()
        self.out_label = QLabel(self.output_dir)
        self.out_label.setStyleSheet("color:#007acc;")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(self._browse_output)
        out_layout.addWidget(self.out_label)
        out_layout.addWidget(browse_out)
        out_layout.addStretch()
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        self.progress = ProgressWidget()
        layout.addWidget(self.progress)

        run_btn = QPushButton("Run Batch")
        run_btn.setObjectName("primary")
        run_btn.setFixedHeight(40)
        run_btn.clicked.connect(self._run)
        layout.addWidget(run_btn)

        self.setLayout(layout)

    def _update_desc(self, idx):
        if 0 <= idx < len(BUILTIN_RULES):
            self.rule_desc.setText(BUILTIN_RULES[idx].description)

    def _add_files(self, paths):
        for p in paths:
            if not self.file_list.findItems(p, 0):
                self.file_list.addItem(p)

    def _browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Add Files", "", "All Files (*)")
        self._add_files(files)

    def _browse_folder(self):
        """Fixed: properly walks directory and collects all files."""
        d = QFileDialog.getExistingDirectory(
            self, "Select Folder", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        if not d:
            return

        all_files = []
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if not x.startswith(".")]
            for fname in files:
                if not fname.startswith("."):
                    all_files.append(os.path.join(root, fname))

        if not all_files:
            QMessageBox.information(self, "Empty Folder", f"No files found in:\n{d}")
            return

        self._add_files(all_files)
        self.event_bus.emit("log", {
            "level": "info",
            "msg": f"Folder added: {len(all_files)} file(s) from {d}"
        })

    def _browse_output(self):
        d = QFileDialog.getExistingDirectory(self, "Output Folder", self.output_dir)
        if d:
            self.output_dir = d
            self.out_label.setText(d)

    def _run(self):
        count = self.file_list.count()
        if count == 0:
            QMessageBox.warning(self, "Empty", "Add files first."); return

        files = [self.file_list.item(i).text() for i in range(count)]
        rule = BUILTIN_RULES[self.rule_combo.currentIndex()]

        self.progress.set_indeterminate(f"Running: {rule.name}...")
        self.worker = BatchWorker(self.engine, files, rule, self.output_dir)
        self.worker.progress.connect(lambda v, t: self.progress.set_progress(v, t))
        self.worker.finished.connect(self._on_done)
        self.worker.start()

    def _on_done(self, result):
        s = len(result["success"])
        f = len(result["failed"])
        self.progress.set_progress(100, f"Done: {s} ok, {f} failed")
        self.event_bus.emit("log", {
            "level": "success" if f == 0 else "warning",
            "msg": f"Batch done: {s} success, {f} failed"
        })
        if result["failed"]:
            msg = "\n".join(f"{os.path.basename(fp)}: {err}" for fp,err in result["failed"][:5])
            QMessageBox.warning(self, "Some Failed", msg)