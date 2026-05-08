"""
Sidebar navigation — scrollable, properly spaced.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel,
    QScrollArea, QSizePolicy, QFrame
)
from PySide6.QtCore import Qt
from typing import Callable, Dict


PAGE_LABELS: Dict[str, str] = {
    "converter":     "🔄  Converter",
    "polyglot":      "🔀  Polyglot",
    "steganography": "🕵  Steganography",
    "background":    "🖼  Background",
    "analyzer":      "🔍  Analyzer",
    "previewer":     "👁  Previewer",
    "batch":         "⚡  Batch",
    "fingerprint":   "🔑  Fingerprint",
    "encryption":    "🔒  Encryption",
    "repair":        "🔧  File Repair",
    "extractor":     "📦  Extractor++",
    "compressor":    "🗜  Compressor",
    "editor":        "✏  Editor",
    "pdf_unlocker":  "🔓  PDF Unlocker",
}


class Sidebar(QWidget):
    def __init__(self, page_keys, switch_callback: Callable):
        super().__init__()
        self.switch_callback = switch_callback
        self.buttons: Dict[str, QPushButton] = {}

        self.setFixedWidth(200)
        self.setObjectName("sidebar")
        self.setStyleSheet("QWidget#sidebar { background-color: #141414; }")

        # ── Outer layout: title + scroll area + version ────────────────────
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Title
        title = QLabel("FileUtil")
        title.setAlignment(Qt.AlignCenter)
        title.setFixedHeight(48)
        title.setStyleSheet(
            "font-size:15px; font-weight:bold; color:#007acc;"
            "background:#101010; border-bottom:1px solid #2a2a2a;"
        )
        outer.addWidget(title)

        # Divider
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:#2a2a2a;")
        outer.addWidget(line)

        # Scroll area for buttons
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background:#141414; border:none;")

        # Inner widget inside scroll
        inner = QWidget()
        inner.setStyleSheet("background:#141414;")
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(0, 4, 0, 4)
        inner_layout.setSpacing(2)

        for key in page_keys:
            label = PAGE_LABELS.get(key, key.replace("_", " ").title())
            btn   = QPushButton(label)
            btn.setObjectName("sidebar_btn")
            btn.setFixedHeight(40)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, k=key: self.switch_callback(k))
            inner_layout.addWidget(btn)
            self.buttons[key] = btn

        inner_layout.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, stretch=1)

        # Version footer
        ver = QLabel("v1.0.0")
        ver.setAlignment(Qt.AlignCenter)
        ver.setFixedHeight(28)
        ver.setStyleSheet(
            "color:#444; font-size:11px;"
            "background:#101010; border-top:1px solid #2a2a2a;"
        )
        outer.addWidget(ver)

    def set_active(self, page_key: str):
        for key, btn in self.buttons.items():
            active = (key == page_key)
            btn.setProperty("active", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)