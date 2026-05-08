"""
Preview panel.
Displays text, hex data, or image thumbnails.
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTextEdit, QLabel, QTabWidget, QScrollArea
)
from PySide6.QtGui import QPixmap, QFont
from PySide6.QtCore import Qt


class PreviewPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()

        # Text preview
        self.text_view = QTextEdit()
        self.text_view.setReadOnly(True)
        self.text_view.setFont(QFont("Consolas", 11))
        self.text_view.setStyleSheet("background:#1e1e1e; color:#dcdcdc;")

        # Hex preview
        self.hex_view = QTextEdit()
        self.hex_view.setReadOnly(True)
        self.hex_view.setFont(QFont("Consolas", 10))
        self.hex_view.setStyleSheet("background:#111; color:#00ff88;")

        # Image preview
        self.image_label = QLabel("No image loaded")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background:#1e1e1e;")

        self.tabs.addTab(self.text_view, "Text")
        self.tabs.addTab(self.hex_view, "Hex")
        self.tabs.addTab(self.image_label, "Image")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def show_text(self, text: str):
        self.text_view.setPlainText(text)
        self.tabs.setCurrentIndex(0)

    def show_hex(self, data: bytes):
        lines = []
        for i in range(0, len(data), 16):
            chunk = data[i:i+16]
            hex_part = " ".join(f"{b:02x}" for b in chunk)
            asc_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
            lines.append(f"{i:08x}  {hex_part:<48}  |{asc_part}|")
        self.hex_view.setPlainText("\n".join(lines))
        self.tabs.setCurrentIndex(1)

    def show_image(self, path: str):
        px = QPixmap(path)
        if px.isNull():
            self.image_label.setText("Cannot load image")
        else:
            scaled = px.scaled(
                500, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.image_label.setPixmap(scaled)
        self.tabs.setCurrentIndex(2)

    def clear(self):
        self.text_view.clear()
        self.hex_view.clear()
        self.image_label.clear()
        self.image_label.setText("No preview")