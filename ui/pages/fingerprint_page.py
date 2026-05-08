"""
Fingerprint Page — fixed spinbox sizing and folder dialog.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QTabWidget, QListWidget,
    QSpinBox, QLineEdit, QMessageBox, QSizePolicy
)
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QColor, QFont

from core.event_bus import EventBus
from modules.fingerprint.hasher import hash_file, perceptual_hash
from modules.fingerprint.duplicate_finder import find_exact_duplicates, find_near_duplicate_images
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget
from utils.file_utils import get_extension


class HashWorker(QThread):
    done  = Signal(dict)
    error = Signal(str)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def run(self):
        try:
            result = hash_file(self.path)
            ext = get_extension(self.path)
            if ext in ["png","jpg","jpeg","webp","bmp","gif","tiff"]:
                result["__perceptual__"] = perceptual_hash(self.path)
            self.done.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class DupWorker(QThread):
    done  = Signal(dict, list)
    error = Signal(str)

    def __init__(self, files, threshold):
        super().__init__()
        self.files     = files
        self.threshold = threshold

    def run(self):
        try:
            exact = find_exact_duplicates(self.files)
            near  = find_near_duplicate_images(self.files, self.threshold)
            self.done.emit(exact, near)
        except Exception as e:
            self.error.emit(str(e))


class FingerprintPage(QWidget):
    def __init__(self, event_bus: EventBus):
        super().__init__()
        self.event_bus = event_bus
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        title = QLabel("File Fingerprinting System")
        title.setProperty("heading", True)
        layout.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_hash_tab(), "Hash Single File")
        tabs.addTab(self._build_dup_tab(), "Find Duplicates")
        layout.addWidget(tabs)
        self.setLayout(layout)

    # ── Hash Tab ──────────────────────────────────────────────────────────────

    def _build_hash_tab(self):
        w = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        in_box = QGroupBox("File to Hash")
        in_layout = QHBoxLayout()
        self.hash_src = QLineEdit()
        self.hash_src.setPlaceholderText("Select any file...")
        b = QPushButton("Browse")
        b.clicked.connect(self._browse_hash)
        hash_btn = QPushButton("Generate Hashes")
        hash_btn.setObjectName("primary")
        hash_btn.clicked.connect(self._do_hash)
        in_layout.addWidget(self.hash_src)
        in_layout.addWidget(b)
        in_layout.addWidget(hash_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        self.hash_progress = ProgressWidget()
        layout.addWidget(self.hash_progress)

        self.hash_result = QTextEdit()
        self.hash_result.setReadOnly(True)
        self.hash_result.setFont(QFont("Consolas", 10))
        self.hash_result.setPlaceholderText("Hash results will appear here...")
        layout.addWidget(self.hash_result)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _browse_hash(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select File", "", "All Files (*)")
        if p:
            self.hash_src.setText(p)

    def _do_hash(self):
        p = self.hash_src.text().strip()
        if not p or not os.path.exists(p):
            QMessageBox.warning(self, "Error", "Select a valid file."); return
        self.hash_progress.set_indeterminate("Hashing...")
        self.worker = HashWorker(p)
        self.worker.done.connect(self._show_hashes)
        self.worker.error.connect(
            lambda e: self.event_bus.emit("log",{"level":"error","msg":e})
        )
        self.worker.start()

    def _show_hashes(self, result: dict):
        self.hash_progress.set_progress(100, "Done")
        lines = [
            "═" * 64,
            "CRYPTOGRAPHIC HASHES",
            "═" * 64,
            f"MD5    : {result.get('md5','')}",
            f"SHA1   : {result.get('sha1','')}",
            f"SHA256 : {result.get('sha256','')}",
            f"SHA512 : {result.get('sha512','')}",
        ]
        if "__perceptual__" in result:
            p = result["__perceptual__"]
            lines += [
                "",
                "═" * 64,
                "PERCEPTUAL HASHES  (images — detect near-duplicates)",
                "═" * 64,
                f"pHash  : {p.get('phash','')}",
                f"dHash  : {p.get('dhash','')}",
                f"aHash  : {p.get('ahash','')}",
                f"wHash  : {p.get('whash','')}",
                "",
                "ℹ  Hamming distance < 10 = near-duplicate",
                "ℹ  Hamming distance = 0  = visually identical",
            ]
        self.hash_result.setPlainText("\n".join(lines))
        self.event_bus.emit("log", {"level":"success","msg":"Hashes generated."})

    # ── Duplicates Tab ────────────────────────────────────────────────────────

    def _build_dup_tab(self):
        w = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        drop = DropZone("Drop Files or Folders Here to Check for Duplicates")
        drop.files_dropped.connect(self._add_dup_files)
        layout.addWidget(drop)

        list_box = QGroupBox("Files to Compare")
        list_layout = QVBoxLayout()

        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add Files")
        add_btn.clicked.connect(self._browse_dup_files)
        add_dir_btn = QPushButton("Add Folder")
        add_dir_btn.clicked.connect(self._browse_dup_dir)
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self._clear_dup_list)
        count_btn = QPushButton("Files: 0")
        count_btn.setEnabled(False)
        self.dup_count_btn = count_btn
        btn_row.addWidget(add_btn)
        btn_row.addWidget(add_dir_btn)
        btn_row.addWidget(clear_btn)
        btn_row.addWidget(self.dup_count_btn)
        btn_row.addStretch()

        self.dup_list = QListWidget()
        self.dup_list.setAlternatingRowColors(True)
        self.dup_list.setMaximumHeight(150)

        list_layout.addLayout(btn_row)
        list_layout.addWidget(self.dup_list)
        list_box.setLayout(list_layout)
        layout.addWidget(list_box)

        # Options — spinbox properly sized
        opts_box = QGroupBox("Options")
        opts_layout = QHBoxLayout()
        opts_layout.addWidget(QLabel("Near-duplicate threshold (images):"))

        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(0, 30)
        self.threshold_spin.setValue(10)
        self.threshold_spin.setMinimumWidth(90)
        self.threshold_spin.setMinimumHeight(34)
        self.threshold_spin.setToolTip(
            "Hamming distance threshold.\n"
            "0 = identical only\n"
            "10 = near-duplicate (slight edits, compression)\n"
            "20 = loose match (similar images)\n"
            "30 = very loose"
        )
        opts_layout.addWidget(self.threshold_spin)
        opts_layout.addWidget(QLabel("  (0=identical, 10=near-dup, 30=loose)"))
        opts_layout.addStretch()
        opts_box.setLayout(opts_layout)
        layout.addWidget(opts_box)

        self.dup_progress = ProgressWidget()
        layout.addWidget(self.dup_progress)

        scan_btn = QPushButton("Scan for Duplicates")
        scan_btn.setObjectName("primary")
        scan_btn.setFixedHeight(40)
        scan_btn.clicked.connect(self._do_scan)
        layout.addWidget(scan_btn)

        self.dup_result = QTextEdit()
        self.dup_result.setReadOnly(True)
        self.dup_result.setFont(QFont("Consolas", 10))
        layout.addWidget(self.dup_result)

        w.setLayout(layout)
        return w

    # ── File/Folder adding — FIXED ────────────────────────────────────────────

    def _add_dup_files(self, paths: list):
        added = 0
        for p in paths:
            if os.path.isfile(p):
                existing = [self.dup_list.item(i).text()
                            for i in range(self.dup_list.count())]
                if p not in existing:
                    self.dup_list.addItem(p)
                    added += 1
        self._update_count()
        self.event_bus.emit("log", {
            "level":"info","msg":f"Added {added} file(s) to duplicate scanner."
        })

    def _browse_dup_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Files to Compare", "", "All Files (*)"
        )
        if files:
            self._add_dup_files(files)

    def _browse_dup_dir(self):
        """Fixed: properly walks directory and adds all files."""
        d = QFileDialog.getExistingDirectory(
            self, "Select Folder to Scan", "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontResolveSymlinks
        )
        if not d:
            return

        all_files = []
        for root, dirs, files in os.walk(d):
            # Skip hidden directories
            dirs[:] = [x for x in dirs if not x.startswith(".")]
            for fname in files:
                if not fname.startswith("."):
                    all_files.append(os.path.join(root, fname))

        if not all_files:
            QMessageBox.information(self, "Empty", f"No files found in:\n{d}")
            return

        self._add_dup_files(all_files)
        self.event_bus.emit("log", {
            "level":"info",
            "msg": f"Folder added: {len(all_files)} files from {d}"
        })

    def _clear_dup_list(self):
        self.dup_list.clear()
        self._update_count()

    def _update_count(self):
        n = self.dup_list.count()
        self.dup_count_btn.setText(f"Files: {n}")

    def _do_scan(self):
        count = self.dup_list.count()
        if count < 2:
            QMessageBox.warning(self, "Too Few Files", "Add at least 2 files to compare.")
            return

        files = [self.dup_list.item(i).text() for i in range(count)]
        self.dup_progress.set_indeterminate(f"Scanning {count} files...")
        self.dup_result.setPlainText("Scanning... please wait.")

        self.dup_worker = DupWorker(files, self.threshold_spin.value())
        self.dup_worker.done.connect(self._show_dup_results)
        self.dup_worker.error.connect(
            lambda e: self.event_bus.emit("log",{"level":"error","msg":e})
        )
        self.dup_worker.start()

    def _show_dup_results(self, exact: dict, near: list):
        self.dup_progress.set_progress(100, "Scan complete")
        lines = []

        if exact:
            lines.append(f"{'═'*60}")
            lines.append(f"EXACT DUPLICATES — {len(exact)} group(s) found")
            lines.append(f"{'═'*60}")
            for h, files in exact.items():
                lines.append(f"\nSHA256: {h}")
                for f in files:
                    lines.append(f"  ├─ {f}")
            lines.append("")
        else:
            lines.append("✅ No exact duplicates found.\n")

        if near:
            lines.append(f"{'═'*60}")
            lines.append(f"NEAR-DUPLICATE IMAGES — {len(near)} pair(s) found")
            lines.append(f"{'═'*60}")
            for a, b, dist in near:
                lines.append(
                    f"\nDistance: {dist}  "
                    f"({'identical' if dist==0 else 'near-duplicate' if dist<10 else 'similar'})"
                )
                lines.append(f"  ├─ {a}")
                lines.append(f"  └─ {b}")
        else:
            lines.append("✅ No near-duplicate images found.")

        self.dup_result.setPlainText("\n".join(lines))
        self.event_bus.emit("log", {
            "level": "info" if not exact and not near else "warning",
            "msg": (
                f"Scan complete: {len(exact)} exact dup group(s), "
                f"{len(near)} near-dup pair(s)"
            )
        })