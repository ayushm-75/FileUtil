"""
Cross-Format Editor Page.
Supports: PDF (page management), DOCX (find/replace, paragraphs), TXT (full edit).
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QTabWidget, QLineEdit,
    QMessageBox, QListWidget, QListWidgetItem, QSpinBox,
    QCheckBox, QPlainTextEdit, QSplitter, QComboBox
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QColor

from core.event_bus import EventBus
from core.safety import SafetyManager
from ui.components.progress_bar import ProgressWidget


class EditorPage(QWidget):
    def __init__(self, event_bus: EventBus, safety: SafetyManager):
        super().__init__()
        self.event_bus = event_bus
        self.safety    = safety
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        title = QLabel("Cross-Format Editor")
        title.setProperty("heading", True)
        layout.addWidget(title)

        layout.addWidget(QLabel(
            "ℹ️  PDF: page management + text overlay. "
            "DOCX: find/replace + paragraph editing. "
            "TXT: full text editor. "
            "All edits go through temp file — preview before saving."
        ))

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_pdf_tab(),  "📄  PDF Editor")
        self.tabs.addTab(self._build_docx_tab(), "📝  DOCX Editor")
        self.tabs.addTab(self._build_txt_tab(),  "📃  TXT Editor")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    # ── PDF Tab ───────────────────────────────────────────────────────────────

    def _build_pdf_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        # File input
        in_box = QGroupBox("PDF File")
        in_layout = QHBoxLayout()
        self.pdf_src = QLineEdit()
        self.pdf_src.setPlaceholderText("Select PDF...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse_pdf)
        load_btn = QPushButton("Load Pages")
        load_btn.setObjectName("primary")
        load_btn.clicked.connect(self._load_pdf_pages)
        in_layout.addWidget(self.pdf_src)
        in_layout.addWidget(browse)
        in_layout.addWidget(load_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        # Page list
        page_box = QGroupBox("Pages  (select to delete, drag to reorder)")
        page_layout = QVBoxLayout()
        self.pdf_page_list = QListWidget()
        self.pdf_page_list.setDragDropMode(QListWidget.InternalMove)
        self.pdf_page_list.setSelectionMode(QListWidget.ExtendedSelection)
        self.pdf_page_list.setAlternatingRowColors(True)
        page_layout.addWidget(self.pdf_page_list)

        page_btns = QHBoxLayout()
        del_pages_btn = QPushButton("Delete Selected Pages")
        del_pages_btn.setObjectName("danger")
        del_pages_btn.clicked.connect(self._delete_pdf_pages)
        reorder_btn = QPushButton("Apply Page Order")
        reorder_btn.clicked.connect(self._reorder_pdf_pages)
        page_btns.addWidget(del_pages_btn)
        page_btns.addWidget(reorder_btn)
        page_btns.addStretch()
        page_layout.addLayout(page_btns)
        page_box.setLayout(page_layout)
        layout.addWidget(page_box)

        # Text overlay
        overlay_box = QGroupBox("Add Text Overlay")
        overlay_layout = QHBoxLayout()
        overlay_layout.addWidget(QLabel("Page:"))
        self.overlay_page = QSpinBox()
        self.overlay_page.setMinimumWidth(70)
        self.overlay_page.setMinimumHeight(32)
        overlay_layout.addWidget(self.overlay_page)
        overlay_layout.addWidget(QLabel("Text:"))
        self.overlay_text = QLineEdit()
        self.overlay_text.setPlaceholderText("Text to add...")
        overlay_layout.addWidget(self.overlay_text)
        add_overlay_btn = QPushButton("Add Text")
        add_overlay_btn.clicked.connect(self._add_overlay)
        overlay_layout.addWidget(add_overlay_btn)
        overlay_box.setLayout(overlay_layout)
        layout.addWidget(overlay_box)

        # Save
        self.pdf_progress = ProgressWidget()
        layout.addWidget(self.pdf_progress)
        save_btn = QPushButton("Save Edited PDF")
        save_btn.setObjectName("primary")
        save_btn.setFixedHeight(38)
        save_btn.clicked.connect(self._save_pdf)
        layout.addWidget(save_btn)

        self.pdf_result = QTextEdit()
        self.pdf_result.setReadOnly(True)
        self.pdf_result.setMaximumHeight(80)
        layout.addWidget(self.pdf_result)

        w.setLayout(layout)
        return w

    def _browse_pdf(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select PDF", "", "PDF (*.pdf)")
        if p:
            self.pdf_src.setText(p)

    def _load_pdf_pages(self):
        path = self.pdf_src.text().strip()
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Error", "Select a PDF."); return
        try:
            from modules.editor.pdf_editor import get_page_info
            pages = get_page_info(path)
            self.pdf_page_list.clear()
            self._pdf_pages = pages
            for p in pages:
                item = QListWidgetItem(
                    f"Page {p['number']}  |  {p['width']:.0f}×{p['height']:.0f}  |  {p['text_preview']}"
                )
                item.setData(Qt.UserRole, p["index"])
                self.pdf_page_list.addItem(item)
            self.overlay_page.setMaximum(max(len(pages)-1, 0))
            self.pdf_result.setPlainText(f"Loaded {len(pages)} pages.")
            self.event_bus.emit("log",{"level":"info","msg":f"PDF loaded: {len(pages)} pages"})
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _delete_pdf_pages(self):
        selected = self.pdf_page_list.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Select pages to delete."); return

        src = self.pdf_src.text().strip()
        indices = [item.data(Qt.UserRole) for item in selected]
        out, _ = QFileDialog.getSaveFileName(self, "Save As", "", "PDF (*.pdf)")
        if not out: return

        try:
            from modules.editor.pdf_editor import delete_pages
            token, temp = self.safety.create_temp_output(".pdf")
            result = delete_pages(src, temp, indices)
            self.safety.approve(token, out)
            self.pdf_result.setPlainText(
                f"✅ Deleted {result['pages_deleted']} page(s). Saved: {out}"
            )
            self._load_pdf_pages()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _reorder_pdf_pages(self):
        if self.pdf_page_list.count() == 0: return
        src = self.pdf_src.text().strip()
        new_order = [
            self.pdf_page_list.item(i).data(Qt.UserRole)
            for i in range(self.pdf_page_list.count())
        ]
        out, _ = QFileDialog.getSaveFileName(self, "Save Reordered PDF", "", "PDF (*.pdf)")
        if not out: return
        try:
            from modules.editor.pdf_editor import reorder_pages
            token, temp = self.safety.create_temp_output(".pdf")
            result = reorder_pages(src, temp, new_order)
            self.safety.approve(token, out)
            self.pdf_result.setPlainText(f"✅ Pages reordered. Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _add_overlay(self):
        src  = self.pdf_src.text().strip()
        text = self.overlay_text.text().strip()
        if not src or not text: return
        page_idx = self.overlay_page.value()
        out, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF (*.pdf)")
        if not out: return
        try:
            from modules.editor.pdf_editor import add_text_overlay
            token, temp = self.safety.create_temp_output(".pdf")
            add_text_overlay(src, temp, page_idx, text)
            self.safety.approve(token, out)
            self.pdf_result.setPlainText(f"✅ Text overlay added. Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _save_pdf(self):
        self.pdf_result.setPlainText(
            "Use the individual action buttons above (Delete, Reorder, Add Text) "
            "to make changes — each saves to a new file."
        )

    # ── DOCX Tab ──────────────────────────────────────────────────────────────

    def _build_docx_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        in_box = QGroupBox("DOCX File")
        in_layout = QHBoxLayout()
        self.docx_src = QLineEdit()
        self.docx_src.setPlaceholderText("Select DOCX file...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse_docx)
        load_btn = QPushButton("Load")
        load_btn.setObjectName("primary")
        load_btn.clicked.connect(self._load_docx)
        in_layout.addWidget(self.docx_src)
        in_layout.addWidget(browse)
        in_layout.addWidget(load_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        # Find/Replace
        fr_box = QGroupBox("Find & Replace")
        fr_layout = QHBoxLayout()
        fr_layout.addWidget(QLabel("Find:"))
        self.docx_find = QLineEdit()
        fr_layout.addWidget(self.docx_find)
        fr_layout.addWidget(QLabel("Replace:"))
        self.docx_replace = QLineEdit()
        fr_layout.addWidget(self.docx_replace)
        self.docx_case = QCheckBox("Case sensitive")
        fr_layout.addWidget(self.docx_case)
        fr_btn = QPushButton("Replace All")
        fr_btn.clicked.connect(self._docx_find_replace)
        fr_layout.addWidget(fr_btn)
        fr_box.setLayout(fr_layout)
        layout.addWidget(fr_box)

        # Paragraph list
        para_box = QGroupBox("Paragraphs")
        para_layout = QVBoxLayout()
        self.docx_para_list = QListWidget()
        self.docx_para_list.setAlternatingRowColors(True)
        self.docx_para_list.setMaximumHeight(200)
        para_layout.addWidget(self.docx_para_list)

        para_btns = QHBoxLayout()
        del_para = QPushButton("Delete Selected Paragraph")
        del_para.setObjectName("danger")
        del_para.clicked.connect(self._delete_para)
        para_btns.addWidget(del_para)
        para_btns.addStretch()
        para_layout.addLayout(para_btns)

        # Add paragraph
        add_row = QHBoxLayout()
        self.new_para_text = QLineEdit()
        self.new_para_text.setPlaceholderText("New paragraph text...")
        add_para_btn = QPushButton("Add Paragraph")
        add_para_btn.clicked.connect(self._add_para)
        add_row.addWidget(self.new_para_text)
        add_row.addWidget(add_para_btn)
        para_layout.addLayout(add_row)

        para_box.setLayout(para_layout)
        layout.addWidget(para_box)

        self.docx_result = QTextEdit()
        self.docx_result.setReadOnly(True)
        self.docx_result.setMaximumHeight(80)
        layout.addWidget(self.docx_result)

        w.setLayout(layout)
        return w

    def _browse_docx(self):
        p, _ = QFileDialog.getOpenFileName(self, "Select DOCX", "", "DOCX (*.docx)")
        if p:
            self.docx_src.setText(p)

    def _load_docx(self):
        path = self.docx_src.text().strip()
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Error", "Select a DOCX file."); return
        try:
            from modules.editor.docx_editor import get_document_structure
            struct = get_document_structure(path)
            self.docx_para_list.clear()
            for p in struct["paragraphs"]:
                if p["text"].strip():
                    item = QListWidgetItem(
                        f"[{p['index']}] [{p['style']}] {p['text'][:80]}"
                    )
                    item.setData(Qt.UserRole, p["index"])
                    self.docx_para_list.addItem(item)
            self.docx_result.setPlainText(
                f"Paragraphs: {len(struct['paragraphs'])}  "
                f"Tables: {len(struct['tables'])}  "
                f"Sections: {struct['section_count']}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _docx_find_replace(self):
        src  = self.docx_src.text().strip()
        find = self.docx_find.text()
        repl = self.docx_replace.text()
        if not src or not find:
            QMessageBox.warning(self, "Error", "Load a DOCX and enter find text."); return
        out, _ = QFileDialog.getSaveFileName(self, "Save As", "", "DOCX (*.docx)")
        if not out: return
        try:
            from modules.editor.docx_editor import find_replace
            token, temp = self.safety.create_temp_output(".docx")
            result = find_replace(src, temp, find, repl, self.docx_case.isChecked())
            self.safety.approve(token, out)
            self.docx_result.setPlainText(
                f"✅ {result['replacements']} replacement(s) made. Saved: {out}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _delete_para(self):
        items = self.docx_para_list.selectedItems()
        if not items: return
        src = self.docx_src.text().strip()
        idx = items[0].data(Qt.UserRole)
        out, _ = QFileDialog.getSaveFileName(self, "Save As", "", "DOCX (*.docx)")
        if not out: return
        try:
            from modules.editor.docx_editor import delete_paragraph
            token, temp = self.safety.create_temp_output(".docx")
            result = delete_paragraph(src, temp, idx)
            self.safety.approve(token, out)
            self.docx_result.setPlainText(f"✅ Paragraph deleted. Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _add_para(self):
        src  = self.docx_src.text().strip()
        text = self.new_para_text.text().strip()
        if not src or not text: return
        out, _ = QFileDialog.getSaveFileName(self, "Save As", "", "DOCX (*.docx)")
        if not out: return
        try:
            from modules.editor.docx_editor import add_paragraph
            token, temp = self.safety.create_temp_output(".docx")
            add_paragraph(src, temp, text)
            self.safety.approve(token, out)
            self.docx_result.setPlainText(f"✅ Paragraph added. Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    # ── TXT Tab ───────────────────────────────────────────────────────────────

    def _build_txt_tab(self):
        w = QWidget()
        layout = QVBoxLayout()

        in_box = QGroupBox("Text File")
        in_layout = QHBoxLayout()
        self.txt_src = QLineEdit()
        self.txt_src.setPlaceholderText("Select text file...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse_txt)
        load_btn = QPushButton("Load")
        load_btn.setObjectName("primary")
        load_btn.clicked.connect(self._load_txt)
        in_layout.addWidget(self.txt_src)
        in_layout.addWidget(browse)
        in_layout.addWidget(load_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        self.txt_editor = QPlainTextEdit()
        self.txt_editor.setFont(QFont("Consolas", 11))
        self.txt_editor.setPlaceholderText("File content will appear here for editing...")
        layout.addWidget(self.txt_editor)

        # Status
        self.txt_status = QLabel("Lines: 0  |  Characters: 0")
        self.txt_status.setStyleSheet("color:#888; font-size:11px;")
        self.txt_editor.textChanged.connect(self._update_txt_status)
        layout.addWidget(self.txt_status)

        btn_row = QHBoxLayout()
        save_orig = QPushButton("Save to Original")
        save_orig.setObjectName("danger")
        save_orig.clicked.connect(self._save_txt_original)
        save_as = QPushButton("Save As...")
        save_as.setObjectName("primary")
        save_as.clicked.connect(self._save_txt_as)
        btn_row.addWidget(save_as)
        btn_row.addWidget(save_orig)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        w.setLayout(layout)
        return w

    def _browse_txt(self):
        p, _ = QFileDialog.getOpenFileName(
            self, "Select Text File", "",
            "Text Files (*.txt *.py *.js *.html *.css *.json *.xml *.md *.csv *.log);;All Files (*)"
        )
        if p:
            self.txt_src.setText(p)

    def _load_txt(self):
        path = self.txt_src.text().strip()
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Error", "Select a text file."); return
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            self.txt_editor.setPlainText(content)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _update_txt_status(self):
        text  = self.txt_editor.toPlainText()
        lines = text.count("\n") + 1
        chars = len(text)
        self.txt_status.setText(f"Lines: {lines:,}  |  Characters: {chars:,}")

    def _save_txt_as(self):
        out, _ = QFileDialog.getSaveFileName(self, "Save As", "", "Text Files (*.txt);;All Files (*)")
        if not out: return
        try:
            token, temp = self.safety.create_temp_output(".txt")
            with open(temp, "w", encoding="utf-8") as f:
                f.write(self.txt_editor.toPlainText())
            self.safety.approve(token, out)
            self.event_bus.emit("log",{"level":"success","msg":f"Saved: {out}"})
            QMessageBox.information(self, "Done", f"Saved: {out}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _save_txt_original(self):
        src = self.txt_src.text().strip()
        if not src:
            QMessageBox.warning(self, "Error", "No original file loaded."); return
        reply = QMessageBox.warning(
            self, "Overwrite Original?",
            f"This will overwrite:\n{src}\n\nAre you sure?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes: return
        try:
            token, temp = self.safety.create_temp_output(".txt")
            with open(temp, "w", encoding="utf-8") as f:
                f.write(self.txt_editor.toPlainText())
            self.safety.approve(token, src)
            self.event_bus.emit("log",{"level":"success","msg":f"Original updated: {src}"})
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))