"""Log output panel — compact, fixed height."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton, QLabel
)
from PySide6.QtGui import QFont


LEVEL_COLORS = {
    "info":    "#cccccc",
    "success": "#4ec94e",
    "warning": "#ffcc00",
    "error":   "#ff4444",
    "debug":   "#777777",
}


class LogPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 4)
        layout.setSpacing(2)

        hdr = QHBoxLayout()
        lbl = QLabel("Log")
        lbl.setStyleSheet("color:#555; font-size:11px; font-weight:bold;")
        clr = QPushButton("Clear")
        clr.setFixedSize(46, 20)
        clr.setStyleSheet("font-size:10px; padding:1px 4px;")
        clr.clicked.connect(self.clear)
        hdr.addWidget(lbl)
        hdr.addStretch()
        hdr.addWidget(clr)
        layout.addLayout(hdr)

        self.view = QTextEdit()
        self.view.setReadOnly(True)
        self.view.setFixedHeight(80)
        self.view.setFont(QFont("Consolas", 10))
        self.view.setStyleSheet(
            "background:#111; color:#aaa;"
            "border:1px solid #2a2a2a; border-radius:3px;"
        )
        layout.addWidget(self.view)

    def append_log(self, level: str, msg: str):
        color = LEVEL_COLORS.get(level, "#ccc")
        self.view.append(
            f'<span style="color:{color};">[{level.upper():<7}] {msg}</span>'
        )
        sb = self.view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear(self):
        self.view.clear()