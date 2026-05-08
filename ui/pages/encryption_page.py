"""
File Encryption Tool Page.
AES-256-GCM encryption/decryption.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QGroupBox, QTabWidget, QLineEdit, QMessageBox,
    QCheckBox, QSpinBox, QTextEdit
)
from PySide6.QtCore import Qt, QThread, Signal

from core.event_bus import EventBus
from core.safety import SafetyManager
from modules.encryption.aes_tool import encrypt_file, decrypt_file, is_encrypted
from modules.encryption.secure_delete import secure_delete
from ui.components.progress_bar import ProgressWidget


class CryptoWorker(QThread):
    done = Signal(str)
    error = Signal(str)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn = fn
        self.args = args

    def run(self):
        try:
            self.fn(*self.args)
            self.done.emit("OK")
        except Exception as e:
            self.error.emit(str(e))


class EncryptionPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety = safety
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        title = QLabel("File Encryption Tool  (AES-256-GCM)")
        title.setProperty("heading", True)
        layout.addWidget(title)

        layout.addWidget(QLabel(
            "ℹ️  Uses AES-256-GCM with PBKDF2-SHA256 key derivation (480,000 iterations). "
            "100% local, no keys stored anywhere."
        ))

        tabs = QTabWidget()
        tabs.addTab(self._build_encrypt_tab(), "Encrypt")
        tabs.addTab(self._build_decrypt_tab(), "Decrypt")
        tabs.addTab(self._build_delete_tab(), "Secure Delete")
        layout.addWidget(tabs)
        self.setLayout(layout)

    # ── Encrypt Tab ───────────────────────────────────────────────────────────

    def _build_encrypt_tab(self):
        w = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        in_box = QGroupBox("Input File")
        in_layout = QHBoxLayout()
        self.enc_src = QLineEdit()
        self.enc_src.setPlaceholderText("File to encrypt...")
        b1 = QPushButton("Browse")
        b1.clicked.connect(lambda: self._browse_to(self.enc_src, "All Files (*)"))
        in_layout.addWidget(self.enc_src); in_layout.addWidget(b1)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        out_box = QGroupBox("Output File")
        out_layout = QHBoxLayout()
        self.enc_out = QLineEdit()
        self.enc_out.setPlaceholderText("Output .enc file path...")
        b2 = QPushButton("Browse")
        b2.clicked.connect(lambda: self._save_to(self.enc_out, "Encrypted (*.enc);;All Files (*)"))
        out_layout.addWidget(self.enc_out); out_layout.addWidget(b2)
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        pw_box = QGroupBox("Password")
        pw_layout = QVBoxLayout()
        self.enc_pw = QLineEdit()
        self.enc_pw.setEchoMode(QLineEdit.Password)
        self.enc_pw.setPlaceholderText("Enter strong password...")
        self.enc_pw2 = QLineEdit()
        self.enc_pw2.setEchoMode(QLineEdit.Password)
        self.enc_pw2.setPlaceholderText("Confirm password...")
        self.show_pw_enc = QCheckBox("Show password")
        self.show_pw_enc.toggled.connect(lambda v: [
            self.enc_pw.setEchoMode(QLineEdit.Normal if v else QLineEdit.Password),
            self.enc_pw2.setEchoMode(QLineEdit.Normal if v else QLineEdit.Password)
        ])
        pw_layout.addWidget(self.enc_pw)
        pw_layout.addWidget(self.enc_pw2)
        pw_layout.addWidget(self.show_pw_enc)
        pw_box.setLayout(pw_layout)
        layout.addWidget(pw_box)

        self.enc_progress = ProgressWidget()
        layout.addWidget(self.enc_progress)

        enc_btn = QPushButton("Encrypt File")
        enc_btn.setObjectName("primary")
        enc_btn.setFixedHeight(38)
        enc_btn.clicked.connect(self._do_encrypt)
        layout.addWidget(enc_btn)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_encrypt(self):
        src = self.enc_src.text()
        out = self.enc_out.text()
        pw  = self.enc_pw.text()
        pw2 = self.enc_pw2.text()

        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select input file."); return
        if not out:
            QMessageBox.warning(self, "Error", "Set output path."); return
        if not pw:
            QMessageBox.warning(self, "Error", "Enter a password."); return
        if pw != pw2:
            QMessageBox.warning(self, "Error", "Passwords do not match."); return
        if len(pw) < 8:
            QMessageBox.warning(self, "Weak Password", "Password must be at least 8 characters."); return

        self.enc_progress.set_indeterminate("Encrypting...")
        token, temp = self.safety.create_temp_output(".enc")
        self.worker = CryptoWorker(encrypt_file, src, temp, pw)
        self.worker.done.connect(lambda _: self._on_enc_done(token, out))
        self.worker.error.connect(lambda e: self._on_enc_error(token, e))
        self.worker.start()

    def _on_enc_done(self, token, out):
        self.safety.approve(token, out)
        self.enc_progress.set_progress(100, "Encrypted")
        self.event_bus.emit("log", {"level":"success","msg":f"Encrypted: {out}"})
        QMessageBox.information(self, "Done", f"File encrypted.\nSaved: {out}")

    def _on_enc_error(self, token, msg):
        self.safety.discard(token)
        self.enc_progress.reset("Failed")
        self.event_bus.emit("log", {"level":"error","msg":msg})
        QMessageBox.critical(self, "Error", msg)

    # ── Decrypt Tab ───────────────────────────────────────────────────────────

    def _build_decrypt_tab(self):
        w = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        in_box = QGroupBox("Encrypted File")
        in_layout = QHBoxLayout()
        self.dec_src = QLineEdit()
        self.dec_src.setPlaceholderText("Encrypted .enc file...")
        b1 = QPushButton("Browse")
        b1.clicked.connect(lambda: self._browse_to(self.dec_src, "Encrypted (*.enc);;All Files (*)"))
        in_layout.addWidget(self.dec_src); in_layout.addWidget(b1)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        out_box = QGroupBox("Output File")
        out_layout = QHBoxLayout()
        self.dec_out = QLineEdit()
        self.dec_out.setPlaceholderText("Output file path...")
        b2 = QPushButton("Browse")
        b2.clicked.connect(lambda: self._save_to(self.dec_out, "All Files (*)"))
        out_layout.addWidget(self.dec_out); out_layout.addWidget(b2)
        out_box.setLayout(out_layout)
        layout.addWidget(out_box)

        pw_box = QGroupBox("Password")
        pw_layout = QHBoxLayout()
        self.dec_pw = QLineEdit()
        self.dec_pw.setEchoMode(QLineEdit.Password)
        self.dec_pw.setPlaceholderText("Password...")
        self.show_pw_dec = QCheckBox("Show")
        self.show_pw_dec.toggled.connect(
            lambda v: self.dec_pw.setEchoMode(QLineEdit.Normal if v else QLineEdit.Password)
        )
        pw_layout.addWidget(self.dec_pw)
        pw_layout.addWidget(self.show_pw_dec)
        pw_box.setLayout(pw_layout)
        layout.addWidget(pw_box)

        self.dec_progress = ProgressWidget()
        layout.addWidget(self.dec_progress)

        dec_btn = QPushButton("Decrypt File")
        dec_btn.setObjectName("primary")
        dec_btn.setFixedHeight(38)
        dec_btn.clicked.connect(self._do_decrypt)
        layout.addWidget(dec_btn)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_decrypt(self):
        src = self.dec_src.text()
        out = self.dec_out.text()
        pw  = self.dec_pw.text()

        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select encrypted file."); return
        if not out:
            QMessageBox.warning(self, "Error", "Set output path."); return
        if not pw:
            QMessageBox.warning(self, "Error", "Enter password."); return

        self.dec_progress.set_indeterminate("Decrypting...")
        ext = os.path.splitext(out)[1]
        token, temp = self.safety.create_temp_output(ext or ".bin")

        self.worker = CryptoWorker(decrypt_file, src, temp, pw)
        self.worker.done.connect(lambda _: self._on_dec_done(token, out))
        self.worker.error.connect(lambda e: self._on_dec_error(token, e))
        self.worker.start()

    def _on_dec_done(self, token, out):
        self.safety.approve(token, out)
        self.dec_progress.set_progress(100, "Decrypted")
        self.event_bus.emit("log", {"level":"success","msg":f"Decrypted: {out}"})
        QMessageBox.information(self, "Done", f"File decrypted.\nSaved: {out}")

    def _on_dec_error(self, token, msg):
        self.safety.discard(token)
        self.dec_progress.reset("Failed")
        self.event_bus.emit("log", {"level":"error","msg":msg})
        QMessageBox.critical(self, "Error", msg)

    # ── Secure Delete Tab ─────────────────────────────────────────────────────

    def _build_delete_tab(self):
        w = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        layout.addWidget(QLabel(
            "⚠️  Secure delete overwrites file contents before deletion.\n"
            "On SSDs/NVMe: physical erasure is NOT guaranteed due to wear leveling.\n"
            "Effective on HDDs. For SSDs: use full-disk encryption (BitLocker)."
        ))

        in_box = QGroupBox("File to Securely Delete")
        in_layout = QHBoxLayout()
        self.del_src = QLineEdit()
        self.del_src.setPlaceholderText("Select file to permanently delete...")
        b1 = QPushButton("Browse")
        b1.clicked.connect(lambda: self._browse_to(self.del_src, "All Files (*)"))
        in_layout.addWidget(self.del_src)
        in_layout.addWidget(b1)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        opts = QGroupBox("Options")
        opts_layout = QHBoxLayout()
        opts_layout.addWidget(QLabel("Overwrite passes:"))
        self.passes_spin = QSpinBox()
        self.passes_spin.setRange(1, 10)
        self.passes_spin.setValue(3)
        self.passes_spin.setMinimumWidth(90)
        self.passes_spin.setMinimumHeight(34)
        self.passes_spin.setToolTip(
            "Number of random-data overwrite passes.\n"
            "3 passes is recommended.\n"
            "More passes = slower, no real benefit on SSDs."
        )
        opts_layout.addWidget(self.passes_spin)
        opts_layout.addWidget(QLabel("  (3 recommended)"))
        opts_layout.addStretch()
        opts.setLayout(opts_layout)
        layout.addWidget(opts)

        self.del_result = QTextEdit()
        self.del_result.setReadOnly(True)
        self.del_result.setMaximumHeight(80)
        layout.addWidget(self.del_result)

        del_btn = QPushButton("Securely Delete File")
        del_btn.setObjectName("danger")
        del_btn.setFixedHeight(42)
        del_btn.clicked.connect(self._do_delete)
        layout.addWidget(del_btn)

        layout.addStretch()
        w.setLayout(layout)
        return w

    def _do_delete(self):
        src = self.del_src.text()
        if not src or not os.path.exists(src):
            QMessageBox.warning(self, "Error", "Select file."); return

        reply = QMessageBox.warning(
            self, "Confirm Delete",
            f"Permanently delete:\n{src}\n\nThis CANNOT be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            passes = self.passes_spin.value()
            result = secure_delete(src, passes)
            self.del_result.setPlainText(
                f"Deleted: {result['deleted']}\n"
                f"Passes: {result['passes']}\n"
                f"Note: {result['note']}"
            )
            self.del_src.clear()
            self.event_bus.emit("log", {"level":"success","msg":"File securely deleted."})
        except Exception as e:
            self.event_bus.emit("log", {"level":"error","msg":str(e)})
            QMessageBox.critical(self, "Error", str(e))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _browse_to(self, le, filt):
        p, _ = QFileDialog.getOpenFileName(self, "Select", "", filt)
        if p: le.setText(p)

    def _save_to(self, le, filt):
        p, _ = QFileDialog.getSaveFileName(self, "Save", "", filt)
        if p: le.setText(p)