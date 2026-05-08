"""Compact progress bar with label."""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QProgressBar, QLabel
from PySide6.QtCore import Qt


class ProgressWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)

        self.label = QLabel("Ready")
        self.label.setFixedWidth(180)
        self.label.setStyleSheet("color:#888; font-size:12px;")

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setFixedHeight(14)
        self.bar.setTextVisible(False)

        layout.addWidget(self.label)
        layout.addWidget(self.bar, stretch=1)

    def set_progress(self, value: int, label: str = ""):
        self.bar.setRange(0, 100)
        self.bar.setValue(max(0, min(100, value)))
        if label:
            self.label.setText(label)

    def reset(self, label: str = "Ready"):
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.label.setText(label)

    def set_indeterminate(self, label: str = "Working..."):
        self.bar.setRange(0, 0)
        self.label.setText(label)

    def set_determinate(self):
        self.bar.setRange(0, 100)