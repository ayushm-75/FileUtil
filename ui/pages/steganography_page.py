"""
Steganography Tool Page.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QFileDialog, QTextEdit, QGroupBox, QTabWidget,
    QLineEdit, QMessageBox, QCheckBox
)
from core.event_bus import EventBus
from core.safety import SafetyManager
from modules.steganography.image_stego import hide_data, extract_data, get_capacity
from modules.steganography.audio_stego import hide_data_wav, extract_data_wav
from modules.steganography.watermark import embed_watermark, extract_watermark
from modules.steganography.detector import detect_lsb_image, detect_lsb_wav


class SteganographyPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety = safety
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Steganography Tool")
        title.setProperty("heading", True)
        layout.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_hide_tab(), "Hide Data")
        tabs.addTab(self._build_extract_tab(), "Extract Data")
        tabs.addTab(self._build_watermark_tab(), "Watermark")
        tabs.addTab(self._build_detect_tab(), "Detect")

        layout.addWidget(tabs)
        self.setLayout(layout)

    # ── Hide Tab ──────────────────────────────────────────────────────────────

    def _build_hide_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        # Medium
        med_box = QGroupBox("Cover File (carrier)")
        med_layout = QHBoxLayout()
        self.hide_cover = QLineEdit()
        self.hide_cover.setPlaceholderText("Image (PNG) or Audio (WAV)...")
        browse_cover = QPushButton("Browse")
        browse_cover.clicked.connect(lambda: self._browse_to(self.hide_cover, "Image/Audio (*.png *.wav)"))
        med_layout.addWidget(self.hide_cover)
        med_layout.addWidget(browse_cover)
        med_box.setLayout(med_layout)
        layout.addWidget(med_box)

        # Secret
        sec_box = QGroupBox("Secret Data")
        sec_layout = QVBoxLayout()
        self.secret_type = QComboBox()
        self.secret_type.addItems(["Text Message", "File"])
        self.secret_type.currentIndexChanged.connect(self._toggle_secret_type)
        sec_layout.addWidget(self.secret_type)

        self.secret_text = QTextEdit()
        self.secret_text.setPlaceholderText("Enter secret message here...")
        self.secret_text.setMaximumHeight(80)
        sec_layout.addWidget(self.secret_text)

        self.secret_file_row = QWidget()
        sf_layout = QHBoxLayout()
        sf_layout.setContentsMargins(0,0,0,0)
        self.secret_file = QLineEdit()
        self.secret_file.setPlaceholderText("Secret file path...")
        browse_secret = QPushButton("Browse")
        browse_secret.clicked.connect(lambda: self._browse_to(self.secret_file, "All Files (*)"))
        sf_layout.addWidget(self.secret_file)
        sf_layout.addWidget(browse_secret)
        self.secret_file_row.setLayout(sf_layout)
        self.secret_file_row.setVisible(False)
        sec_layout.addWidget(self.secret_file_row)
        sec_box.setLayout(sec_layout)
        layout.addWidget(sec_box)

        # Output
        out_box = QGroupBox("Output")
        out_layout = QHBoxLayout()
        self.hide_output = QLineEdit()
        self.hide_output.setPlaceholderText("Output file path...")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(lambda: self._save_to(self.hide_output, "PNG/WAV (*.png *.wav)"))
        out_layout.addWidget(self.hide_output)
        out_layout.addWidget(browse_out)
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        # Capacity label
        self.capacity_label = QLabel("Capacity: select a cover file")
        layout.addWidget(self.capacity_label)
        self.hide_cover.textChanged.connect(self._update_capacity)

        hide_btn = QPushButton("Embed Hidden Data")
        hide_btn.setObjectName("primary")
        hide_btn.clicked.connect(self._do_hide)
        layout.addWidget(hide_btn)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _toggle_secret_type(self, idx):
        self.secret_text.setVisible(idx == 0)
        self.secret_file_row.setVisible(idx == 1)

    def _update_capacity(self, path):
        if os.path.exists(path) and path.lower().endswith(".png"):
            cap = get_capacity(path)
            self.capacity_label.setText(f"Capacity: {cap:,} bytes ({cap//1024} KB)")

    def _do_hide(self):
        cover = self.hide_cover.text()
        out = self.hide_output.text()
        if not cover or not os.path.exists(cover):
            QMessageBox.warning(self, "Error", "Select a valid cover file.")
            return
        if not out:
            QMessageBox.warning(self, "Error", "Select output path.")
            return

        # Get secret bytes
        if self.secret_type.currentIndex() == 0:
            secret = self.secret_text.toPlainText().encode("utf-8")
        else:
            sf = self.secret_file.text()
            if not os.path.exists(sf):
                QMessageBox.warning(self, "Error", "Select a valid secret file.")
                return
            with open(sf, "rb") as f:
                secret = f.read()

        try:
            token, temp = self.safety.create_temp_output(os.path.splitext(out)[1])
            ext = cover.lower().split(".")[-1]
            if ext == "png":
                result_path = hide_data(cover, temp, secret)
            elif ext == "wav":
                hide_data_wav(cover, temp, secret)
                result_path = temp
            else:
                raise ValueError("Only PNG and WAV cover files supported.")

            self.safety.approve(token, out)
            self.event_bus.emit("log", {"level":"success","msg":f"Data hidden in: {out}"})
            QMessageBox.information(self, "Done", f"Data successfully hidden.\nOutput: {out}")
        except Exception as e:
            self.event_bus.emit("log", {"level":"error","msg":str(e)})
            QMessageBox.critical(self, "Error", str(e))

    # ── Extract Tab ───────────────────────────────────────────────────────────

    def _build_extract_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        src_box = QGroupBox("Stego File")
        src_layout = QHBoxLayout()
        self.extract_src = QLineEdit()
        self.extract_src.setPlaceholderText("Select stego image or audio...")
        browse = QPushButton("Browse")
        browse.clicked.connect(lambda: self._browse_to(self.extract_src, "PNG/WAV (*.png *.wav)"))
        src_layout.addWidget(self.extract_src)
        src_layout.addWidget(browse)
        src_box.setLayout(src_layout)
        layout.addWidget(src_box)

        save_box = QGroupBox("Save Extracted Data As")
        save_layout = QHBoxLayout()
        self.extract_out = QLineEdit()
        self.extract_out.setPlaceholderText("Leave blank to show as text...")
        browse_out = QPushButton("Browse")
        browse_out.clicked.connect(lambda: self._save_to(self.extract_out, "All Files (*)"))
        save_layout.addWidget(self.extract_out)
        save_layout.addWidget(browse_out)
        save_box.setLayout(save_layout)
        layout.addWidget(save_box)

        extract_btn = QPushButton("Extract Hidden Data")
        extract_btn.setObjectName("primary")
        extract_btn.clicked.connect(self._do_extract)
        layout.addWidget(extract_btn)

        self.extract_result = QTextEdit()
        self.extract_result.setReadOnly(True)
        self.extract_result.setPlaceholderText("Extracted data will appear here...")
        layout.addWidget(self.extract_result)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_extract(self):
        src = self.extract_src.text().strip()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select a stego file.")
            return
        try:
            ext = src.lower().split(".")[-1]
            if ext == "png":
                data = extract_data(src)
            elif ext == "wav":
                data = extract_data_wav(src)
            else:
                raise ValueError("Only PNG and WAV supported.")

            if not data:
                self.extract_result.setText("No hidden data found.")
                return

            # ── Smart detection: text or binary? ──────────────────────────────
            # Check ratio of printable bytes
            printable = sum(1 for b in data if 32 <= b < 127 or b in (9, 10, 13))
            ratio     = printable / len(data)

            if ratio >= 0.85:
                # Looks like text — show directly
                try:
                    decoded = data.decode("utf-8")
                except Exception:
                    decoded = data.decode("latin-1", errors="replace")

                self.extract_result.setPlainText(decoded)
                self.event_bus.emit("log", {
                    "level": "success",
                    "msg": f"Text data extracted ({len(data)} bytes)"
                })

            else:
                # Binary data — must save as file
                self.extract_result.setPlainText(
                    f"Binary data detected ({len(data):,} bytes).\n"
                    f"First 32 bytes (hex): {data[:32].hex()}\n\n"
                    "This appears to be a file. Use the save button below to export it."
                )
                # Offer save dialog immediately
                out, _ = QFileDialog.getSaveFileName(
                    self, "Save Extracted File", "", "All Files (*)"
                )
                if out:
                    with open(out, "wb") as f:
                        f.write(data)
                    self.extract_result.append(f"\n✅ Saved to: {out}")
                    self.event_bus.emit("log", {
                        "level": "success",
                        "msg": f"Binary data saved: {out}"
                    })

        except Exception as e:
            self.event_bus.emit("log", {"level": "error", "msg": str(e)})
            QMessageBox.critical(self, "Error", str(e))

    # ── Watermark Tab ─────────────────────────────────────────────────────────

    def _build_watermark_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        # Embed
        embed_box = QGroupBox("Embed Watermark")
        embed_layout = QVBoxLayout()
        r1 = QHBoxLayout()
        self.wm_src = QLineEdit()
        self.wm_src.setPlaceholderText("Source image (PNG)...")
        b1 = QPushButton("Browse")
        b1.clicked.connect(lambda: self._browse_to(self.wm_src, "PNG (*.png)"))
        r1.addWidget(self.wm_src); r1.addWidget(b1)
        embed_layout.addLayout(r1)

        r2 = QHBoxLayout()
        self.wm_out = QLineEdit()
        self.wm_out.setPlaceholderText("Output image (PNG)...")
        b2 = QPushButton("Browse")
        b2.clicked.connect(lambda: self._save_to(self.wm_out, "PNG (*.png)"))
        r2.addWidget(self.wm_out); r2.addWidget(b2)
        embed_layout.addLayout(r2)

        self.wm_text = QLineEdit()
        self.wm_text.setPlaceholderText("Watermark text...")
        embed_layout.addWidget(self.wm_text)

        embed_btn = QPushButton("Embed Watermark")
        embed_btn.setObjectName("primary")
        embed_btn.clicked.connect(self._do_embed_wm)
        embed_layout.addWidget(embed_btn)
        embed_box.setLayout(embed_layout)
        layout.addWidget(embed_box)

        # Extract
        extract_box = QGroupBox("Extract Watermark")
        extract_layout = QVBoxLayout()
        r3 = QHBoxLayout()
        self.wm_check_src = QLineEdit()
        self.wm_check_src.setPlaceholderText("Watermarked image...")
        b3 = QPushButton("Browse")
        b3.clicked.connect(lambda: self._browse_to(self.wm_check_src, "PNG (*.png)"))
        r3.addWidget(self.wm_check_src); r3.addWidget(b3)
        extract_layout.addLayout(r3)

        check_btn = QPushButton("Extract Watermark")
        check_btn.clicked.connect(self._do_extract_wm)
        extract_layout.addWidget(check_btn)

        self.wm_result = QLabel("Result will appear here.")
        self.wm_result.setWordWrap(True)
        extract_layout.addWidget(self.wm_result)
        extract_box.setLayout(extract_layout)
        layout.addWidget(extract_box)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_embed_wm(self):
        src = self.wm_src.text()
        out = self.wm_out.text()
        txt = self.wm_text.text()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select source image."); return
        if not out:
            QMessageBox.warning(self, "Error", "Select output path."); return
        if not txt:
            QMessageBox.warning(self, "Error", "Enter watermark text."); return
        try:
            embed_watermark(src, out, txt)
            QMessageBox.information(self, "Done", f"Watermark embedded in:\n{out}")
            self.event_bus.emit("log", {"level":"success","msg":"Watermark embedded."})
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _do_extract_wm(self):
        src = self.wm_check_src.text()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select image."); return
        result = extract_watermark(src)
        if result:
            self.wm_result.setText(f"✅ Watermark found:\n{result}")
        else:
            self.wm_result.setText("❌ No watermark found.")

    # ── Detect Tab ────────────────────────────────────────────────────────────

    def _build_detect_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        layout.addWidget(QLabel(
            "ℹ️  Statistical detection — not 100% accurate. "
            "Based on LSB distribution analysis."
        ))

        src_box = QGroupBox("File to Analyze")
        src_layout = QHBoxLayout()
        self.detect_src = QLineEdit()
        self.detect_src.setPlaceholderText("PNG or WAV file...")
        browse = QPushButton("Browse")
        browse.clicked.connect(lambda: self._browse_to(self.detect_src, "PNG/WAV (*.png *.wav)"))
        src_layout.addWidget(self.detect_src)
        src_layout.addWidget(browse)
        src_box.setLayout(src_layout)
        layout.addWidget(src_box)

        detect_btn = QPushButton("Run Detection Analysis")
        detect_btn.setObjectName("primary")
        detect_btn.clicked.connect(self._do_detect)
        layout.addWidget(detect_btn)

        self.detect_result = QTextEdit()
        self.detect_result.setReadOnly(True)
        layout.addWidget(self.detect_result)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_detect(self):
        src = self.detect_src.text()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select a file to analyze.")
            return
        try:
            ext = src.lower().split(".")[-1]
            if ext == "png":
                result = detect_lsb_image(src)
            elif ext == "wav":
                result = detect_lsb_wav(src)
            else:
                raise ValueError("Only PNG and WAV supported for detection.")

            lines = [f"{k}: {v}" for k, v in result.items()]
            self.detect_result.setText("\n".join(lines))
            self.event_bus.emit("log", {
                "level":"info",
                "msg": f"Detection: {result.get('verdict','?')}"
            })
        except Exception as e:
            self.event_bus.emit("log", {"level":"error","msg":str(e)})
            QMessageBox.critical(self, "Error", str(e))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _browse_to(self, line_edit: QLineEdit, filt: str):
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", filt)
        if path:
            line_edit.setText(path)

    def _save_to(self, line_edit: QLineEdit, filt: str):
        path, _ = QFileDialog.getSaveFileName(self, "Save File", "", filt)
        if path:
            line_edit.setText(path)