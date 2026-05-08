"""Drag-and-drop file zone."""
from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide6.QtCore    import Qt, Signal
from PySide6.QtGui     import QDragEnterEvent, QDropEvent

_BASE = (
    "QFrame{border:2px dashed #404040;border-radius:8px;"
    "background:#1e1e1e;}"
)
_HOVER = (
    "QFrame{border:2px dashed #007acc;border-radius:8px;"
    "background:#192030;}"
)


class DropZone(QFrame):
    files_dropped = Signal(list)

    def __init__(self, label="Drag & Drop Files Here", parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFixedHeight(60)
        self.setStyleSheet(_BASE)

        lbl = QLabel(label)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("color:#555; font-size:12px; border:none;")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(lbl)

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self.setStyleSheet(_HOVER)

    def dragLeaveEvent(self, e):
        self.setStyleSheet(_BASE)

    def dropEvent(self, e: QDropEvent):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths)
        self.setStyleSheet(_BASE)