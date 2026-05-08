"""
PDF Unlocker Page — Subprocess-based for maximum stability.
"""
import os
import sys
import json
import subprocess
import traceback
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QLineEdit, QMessageBox,
    QCheckBox, QTabWidget, QScrollArea, QFrame, QSizePolicy
)
from PySide6.QtCore import QThread, Signal, Qt

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.drop_zone import DropZone
from ui.components.progress_bar import ProgressWidget


# ── Workers ───────────────────────────────────────────────────────────────────

class UnlockWorker(QThread):
    done  = Signal(str)
    error = Signal(str)

    def __init__(self, input_path: str, output_path: str, password: str):
        super().__init__()
        self.input_path  = input_path
        self.output_path = output_path
        self.password    = password

    def run(self):
        try:
            import sys
            import subprocess
            import json

            if getattr(sys, 'frozen', False):
                # In frozen build — call unlocker directly (no subprocess)
                # because sys.executable is the .exe, not python
                try:
                    from modules.pdf_unlocker.unlocker import unlock_pdf
                    result = unlock_pdf(
                        self.input_path, self.output_path, self.password
                    )
                    self.done.emit(
                        json.dumps(result, ensure_ascii=False, default=str)
                    )
                except Exception as e:
                    import traceback
                    self.error.emit(traceback.format_exc())
            else:
                # In dev — use subprocess for crash isolation
                cmd = [
                    sys.executable,
                    '-m', 'modules.pdf_unlocker.cli_tool',
                    'unlock',
                    self.input_path,
                    self.output_path,
                    self.password,
                ]
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if proc.returncode == 0:
                    self.done.emit(proc.stdout.strip())
                else:
                    self.error.emit(
                        proc.stderr.strip() or proc.stdout.strip()
                        or 'Process failed'
                    )

        except subprocess.TimeoutExpired:
            self.error.emit('Operation timed out after 120 seconds.')
        except Exception as e:
            import traceback
            self.error.emit(f'Worker error: {traceback.format_exc()}')


class InspectWorker(QThread):
    done  = Signal(str)
    error = Signal(str)

    def __init__(self, input_path: str, password: str):
        super().__init__()
        self.input_path = input_path
        self.password   = password

    def run(self):
        try:
            import sys
            import subprocess
            import json

            if getattr(sys, 'frozen', False):
                try:
                    from modules.pdf_unlocker.unlocker import inspect_pdf_security
                    result = inspect_pdf_security(self.input_path, self.password)
                    self.done.emit(
                        json.dumps(result, ensure_ascii=False, default=str)
                    )
                except Exception:
                    import traceback
                    self.error.emit(traceback.format_exc())
            else:
                cmd = [
                    sys.executable,
                    '-m', 'modules.pdf_unlocker.cli_tool',
                    'inspect',
                    self.input_path,
                    '',
                    self.password,
                ]
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if proc.returncode == 0:
                    self.done.emit(proc.stdout.strip())
                else:
                    self.error.emit(
                        proc.stderr.strip() or proc.stdout.strip()
                        or 'Process failed'
                    )

        except subprocess.TimeoutExpired:
            self.error.emit('Operation timed out.')
        except Exception:
            import traceback
            self.error.emit(f'Worker error: {traceback.format_exc()}')


# ── Helpers ───────────────────────────────────────────────────────────────────

def _scroll_wrap(widget: QWidget) -> QScrollArea:
    sc = QScrollArea()
    sc.setWidget(widget)
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sc.setStyleSheet("background: transparent;")
    return sc


def _file_row(label: str, line_edit: QLineEdit, button: QPushButton) -> QHBoxLayout:
    h = QHBoxLayout()
    h.setSpacing(6)
    lbl = QLabel(label)
    lbl.setFixedWidth(80)
    h.addWidget(lbl)
    h.addWidget(line_edit, stretch=1)
    h.addWidget(button)
    return h


# ── Page ──────────────────────────────────────────────────────────────────────

class PdfUnlockerPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus  = event_bus
        self.safety     = safety
        self.worker     = None
        self.ins_worker = None
        self._token     = None
        self._temp_path = None
        self._final_out = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        title = QLabel("PDF Unlocker")
        title.setStyleSheet("font-size:16px; font-weight:bold; color:#fff;")
        root.addWidget(title)

        info = QLabel(
            "Removes print / edit / copy restrictions and encryption.\n"
            "Owner-password locks are removed automatically.\n"
            "User open-password: provide only if the file won't open at all.\n"
            "⚠  Only unlock PDFs you own or have permission to modify."
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "color:#ffcc00; background:#252000; border-radius:4px; padding:6px;"
        )
        root.addWidget(info)

        tabs = QTabWidget()
        tabs.addTab(_scroll_wrap(self._build_unlock_inner()), "🔓  Unlock PDF")
        tabs.addTab(_scroll_wrap(self._build_inspect_inner()), "🔍  Inspect Security")
        root.addWidget(tabs, stretch=1)

    def _build_unlock_inner(self) -> QWidget:
        w = QWidget()
        w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        v = QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)

        try:
            drop = DropZone("Drop PDF Here")
            drop.files_dropped.connect(
                lambda paths: self._set_file(paths[0]) if paths else None
            )
            v.addWidget(drop)
        except Exception:
            pass

        in_grp = QGroupBox("Locked PDF File")
        in_v = QVBoxLayout(in_grp)
        in_v.setSpacing(6)
        self.src = QLineEdit()
        self.src.setPlaceholderText("Path to locked PDF…")
        b_src = QPushButton("Browse…")
        b_src.setFixedWidth(80)
        b_src.clicked.connect(self._browse_src)
        in_v.addLayout(_file_row("PDF:", self.src, b_src))
        v.addWidget(in_grp)

        pw_grp = QGroupBox("Password — only if file won't open without one")
        pw_v = QVBoxLayout(pw_grp)
        pw_v.setSpacing(6)
        pw_row = QHBoxLayout()
        pw_row.setSpacing(6)
        pw_lbl = QLabel("Password:")
        pw_lbl.setFixedWidth(80)
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.Password)
        self.pw.setPlaceholderText("Leave empty for print/edit locked PDFs…")
        self.show_pw = QCheckBox("Show")
        self.show_pw.toggled.connect(
            lambda on: self.pw.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password)
        )
        pw_row.addWidget(pw_lbl)
        pw_row.addWidget(self.pw, stretch=1)
        pw_row.addWidget(self.show_pw)
        pw_v.addLayout(pw_row)
        v.addWidget(pw_grp)

        out_grp = QGroupBox("Output (Unlocked PDF)")
        out_v = QVBoxLayout(out_grp)
        out_v.setSpacing(6)
        self.out = QLineEdit()
        self.out.setPlaceholderText("Where to save the unlocked PDF…")
        b_out = QPushButton("Browse…")
        b_out.setFixedWidth(80)
        b_out.clicked.connect(self._browse_out)
        out_v.addLayout(_file_row("Save as:", self.out, b_out))
        v.addWidget(out_grp)

        self.progress = ProgressWidget()
        v.addWidget(self.progress)

        unlock_btn = QPushButton("🔓  Unlock PDF")
        unlock_btn.setObjectName("primary")
        unlock_btn.setMinimumHeight(36)
        unlock_btn.clicked.connect(self._do_unlock)
        v.addWidget(unlock_btn)

        result_grp = QGroupBox("Result")
        res_v = QVBoxLayout(result_grp)
        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setMinimumHeight(150)
        self.result_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        res_v.addWidget(self.result_view)
        v.addWidget(result_grp)

        v.addStretch(1)
        return w

    def _build_inspect_inner(self) -> QWidget:
        w = QWidget()
        w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        v = QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(10)

        in_grp = QGroupBox("PDF to Inspect")
        in_v = QVBoxLayout(in_grp)
        in_v.setSpacing(6)
        self.ins_src = QLineEdit()
        self.ins_src.setPlaceholderText("Select PDF…")
        b_ins = QPushButton("Browse…")
        b_ins.setFixedWidth(80)
        b_ins.clicked.connect(lambda: self._browse_to(self.ins_src, "PDF (*.pdf)"))
        in_v.addLayout(_file_row("PDF:", self.ins_src, b_ins))
        v.addWidget(in_grp)

        pw_grp2 = QGroupBox("Password (if needed to open)")
        pw_v2 = QVBoxLayout(pw_grp2)
        pw_v2.setSpacing(6)
        pw_row2 = QHBoxLayout()
        pw_row2.setSpacing(6)
        pw_lbl2 = QLabel("Password:")
        pw_lbl2.setFixedWidth(80)
        self.ins_pw = QLineEdit()
        self.ins_pw.setEchoMode(QLineEdit.Password)
        self.ins_pw.setPlaceholderText("Leave empty if not needed…")
        self.show_ins_pw = QCheckBox("Show")
        self.show_ins_pw.toggled.connect(
            lambda on: self.ins_pw.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password)
        )
        pw_row2.addWidget(pw_lbl2)
        pw_row2.addWidget(self.ins_pw, stretch=1)
        pw_row2.addWidget(self.show_ins_pw)
        pw_v2.addLayout(pw_row2)
        v.addWidget(pw_grp2)

        ins_btn = QPushButton("🔍  Inspect Security")
        ins_btn.setObjectName("primary")
        ins_btn.setMinimumHeight(36)
        ins_btn.clicked.connect(self._do_inspect)
        v.addWidget(ins_btn)

        result_grp2 = QGroupBox("Security Report")
        res_v2 = QVBoxLayout(result_grp2)
        self.inspect_view = QTextEdit()
        self.inspect_view.setReadOnly(True)
        self.inspect_view.setMinimumHeight(220)
        self.inspect_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        res_v2.addWidget(self.inspect_view)
        v.addWidget(result_grp2)

        v.addStretch(1)
        return w

    def _set_file(self, path: str):
        try:
            self.src.setText(path)
            self.ins_src.setText(path)
            stem = os.path.splitext(path)[0]
            self.out.setText(stem + "_unlocked.pdf")
        except Exception as e:
            self._show_error(str(e))

    def _browse_src(self):
        try:
            p, _ = QFileDialog.getOpenFileName(self, "Select Locked PDF", "", "PDF Files (*.pdf)")
            if p:
                self._set_file(p)
        except Exception as e:
            self._show_error(str(e))

    def _browse_out(self):
        try:
            p, _ = QFileDialog.getSaveFileName(self, "Save Unlocked PDF As", "", "PDF Files (*.pdf)")
            if p:
                if not p.lower().endswith(".pdf"):
                    p += ".pdf"
                self.out.setText(p)
        except Exception as e:
            self._show_error(str(e))

    def _browse_to(self, le: QLineEdit, filt: str):
        try:
            p, _ = QFileDialog.getOpenFileName(self, "Select File", "", filt)
            if p:
                le.setText(p)
        except Exception as e:
            self._show_error(str(e))

    def _do_unlock(self):
        try:
            src = self.src.text().strip()
            out = self.out.text().strip()
            pw = self.pw.text()

            if not src:
                QMessageBox.warning(self, "Missing Input", "Select a PDF file.")
                return
            if not os.path.isfile(src):
                QMessageBox.warning(self, "File Not Found", f"Cannot find:\n{src}")
                return
            if not out:
                QMessageBox.warning(self, "Missing Output", "Set an output path.")
                return

            if not out.lower().endswith(".pdf"):
                out += ".pdf"
                self.out.setText(out)

            if os.path.abspath(src) == os.path.abspath(out):
                QMessageBox.warning(self, "Same Path", "Input and output are the same file.")
                return

            try:
                self._token, self._temp_path = self.safety.create_temp_output(".pdf")
            except Exception as e:
                self._token = None
                self._temp_path = out
                self.result_view.append(f"⚠ SafetyManager error: {e} — writing directly.")

            self._final_out = out

            self.progress.set_indeterminate("Unlocking…")
            self.result_view.clear()
            self.result_view.append(f"Input:  {src}")
            self.result_view.append(f"Output: {out}")
            self.result_view.append(f"Temp:   {self._temp_path}")
            self.result_view.append("")

            self.worker = UnlockWorker(src, self._temp_path, pw)
            self.worker.done.connect(self._on_unlock_done)
            self.worker.error.connect(self._on_worker_error)
            self.worker.start()

        except Exception:
            self._show_error(traceback.format_exc())

    def _on_unlock_done(self, result_json: str):
        try:
            self.progress.set_progress(100, "Done")
            result = json.loads(result_json)

            if result.get("success"):
                moved_ok = False
                if self._token is not None:
                    try:
                        moved_ok = self.safety.approve(self._token, self._final_out)
                        if not moved_ok and self._temp_path and os.path.exists(self._temp_path):
                            import shutil
                            shutil.copy2(self._temp_path, self._final_out)
                            moved_ok = True
                    except Exception as e:
                        self.result_view.append(f"⚠ Safety approve failed: {e}")
                else:
                    moved_ok = os.path.isfile(self._final_out)

                if not os.path.isfile(self._final_out):
                    result["success"] = False
                    result.setdefault("warnings", []).append(f"Output file not found: {self._final_out}")

            if result.get("success"):
                lines = [
                    "✅  PDF unlocked successfully!",
                    "",
                    f"Was encrypted:    {result.get('was_encrypted', '?')}",
                    f"Had restrictions: {result.get('had_restrictions', '?')}",
                    f"Output:           {self._final_out}",
                    "",
                ]
                for note in result.get("notes", []):
                    lines.append(f"• {note}")

                self.result_view.setPlainText("\n".join(lines))
                self.event_bus.emit("log", {"level": "success", "msg": f"PDF unlocked → {self._final_out}"})
                QMessageBox.information(self, "Done", f"PDF unlocked!\nSaved to:\n{self._final_out}")
            else:
                if self._token is not None:
                    try:
                        self.safety.discard(self._token)
                    except Exception:
                        pass
                warnings = result.get("warnings", ["Unknown error"])
                notes = result.get("notes", [])
                text = "❌  Unlock failed:\n\n" + "\n".join(warnings)
                if notes:
                    text += "\n\nDiagnostics:\n" + "\n".join(f"• {n}" for n in notes)
                self.result_view.setPlainText(text)
                self.event_bus.emit("log", {"level": "error", "msg": "PDF unlock failed"})
                QMessageBox.warning(self, "Unlock Failed", "\n".join(warnings))

        except json.JSONDecodeError as e:
            self._show_error(f"Failed to parse result: {e}\nRaw: {result_json[:200]}")
        except Exception:
            if self._token is not None:
                try:
                    self.safety.discard(self._token)
                except Exception:
                    pass
            self._show_error(traceback.format_exc())
        finally:
            self._token = None
            self._temp_path = None
            self._final_out = None

    def _do_inspect(self):
        try:
            src = self.ins_src.text().strip()
            if not src:
                QMessageBox.warning(self, "Missing Input", "Select a PDF file.")
                return
            if not os.path.isfile(src):
                QMessageBox.warning(self, "File Not Found", f"Cannot find:\n{src}")
                return

            self.inspect_view.setPlainText("Inspecting…")
            self.ins_worker = InspectWorker(src, self.ins_pw.text())
            self.ins_worker.done.connect(self._show_inspection)
            self.ins_worker.error.connect(self._on_worker_error)
            self.ins_worker.start()
        except Exception:
            self._show_error(traceback.format_exc())

    def _show_inspection(self, report_json: str):
        try:
            report = json.loads(report_json)
            sep = "─" * 52
            lines = [
                sep,
                "  PDF SECURITY REPORT",
                sep,
                f"  Encrypted : {'Yes' if report.get('is_encrypted') else 'No'}",
                f"  Can Open  : {'Yes' if report.get('can_open') else 'No — wrong/missing password'}",
            ]
            enc = report.get("encryption_method")
            if enc:
                lines.append(f"  Encryption: {enc}")
            lines.append("")
            notes = report.get("notes", [])
            if notes:
                lines.append("  Notes:")
                for n in notes:
                    lines.append(f"    • {n}")
            lines.append(sep)
            self.inspect_view.setPlainText("\n".join(lines))
        except Exception:
            self._show_error(traceback.format_exc())

    def _on_worker_error(self, msg: str):
        try:
            self.progress.reset("Failed")
            if self._token is not None:
                try:
                    self.safety.discard(self._token)
                except Exception:
                    pass
                self._token = None
                self._temp_path = None
                self._final_out = None
            self.result_view.setPlainText(f"❌ Error:\n\n{msg}")
            self.event_bus.emit("log", {"level": "error", "msg": msg})
            QMessageBox.critical(self, "Error", msg[:800])
        except Exception:
            pass

    def _show_error(self, msg: str):
        try:
            QMessageBox.critical(self, "Unexpected Error", msg[:1000])
            self.event_bus.emit("log", {"level": "error", "msg": msg})
        except Exception:
            pass