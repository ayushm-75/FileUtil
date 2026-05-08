"""
Main application window.
Hosts sidebar + content area + log panel.
"""
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QStatusBar, QSplitter, QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent

from ui.components.sidebar import Sidebar
from ui.components.log_panel import LogPanel
from core.event_bus import EventBus
from core.safety import SafetyManager


class MainWindow(QMainWindow):
    def __init__(self, pages: dict, event_bus: EventBus):
        super().__init__()
        self.pages = pages
        self.event_bus = event_bus
        self._current_page = None

        self._setup_window()
        self._build_ui()
        self._connect_events()
        self._navigate_to("converter")

    # ── Setup ─────────────────────────────────────────────────────────────────

    def _setup_window(self):
        self.setWindowTitle("Ultimate File Utility  v1.0.0")
        self.resize(1280, 800)
        self.setMinimumSize(900, 600)

    def _build_ui(self):
        # Sidebar
        self.sidebar = Sidebar(
            page_keys=list(self.pages.keys()),
            switch_callback=self._navigate_to
        )

        # Stacked content
        self.stack = QStackedWidget()
        for name, page in self.pages.items():
            self.stack.addWidget(page)

        # Top: sidebar | divider | content
        top = QWidget()
        top_h = QHBoxLayout(top)
        top_h.setContentsMargins(0, 0, 0, 0)
        top_h.setSpacing(0)

        div = QFrame()
        div.setFrameShape(QFrame.VLine)
        div.setStyleSheet("color:#2a2a2a;")
        div.setFixedWidth(1)

        top_h.addWidget(self.sidebar)
        top_h.addWidget(div)
        top_h.addWidget(self.stack, stretch=1)

        # Log panel
        self.log_panel = LogPanel()

        # Splitter: content 88%, log 12%
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(top)
        splitter.addWidget(self.log_panel)
        splitter.setStretchFactor(0, 88)
        splitter.setStretchFactor(1, 12)
        splitter.setHandleWidth(3)
        splitter.setSizes([700, 100])

        self.setCentralWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _connect_events(self):
        self.event_bus.on("log", self._on_log)
        self.event_bus.on("status", self._on_status)

    # ── Navigation ────────────────────────────────────────────────────────────

    def _navigate_to(self, page_key: str):
        page = self.pages.get(page_key)
        if not page:
            return
        self.stack.setCurrentWidget(page)
        self.sidebar.set_active(page_key)
        self._current_page = page_key
        self.status_bar.showMessage(
            page_key.replace("_", " ").title()
        )

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_log(self, data: dict):
        level = data.get("level", "info")
        msg = data.get("msg", "")
        self.log_panel.append_log(level, msg)

    def _on_status(self, data: dict):
        msg = data.get("msg", "")
        self.status_bar.showMessage(msg)

    # ── Cleanup ───────────────────────────────────────────────────────────────

    def closeEvent(self, event: QCloseEvent):
        """Clean up temp files before exit."""
        safety = SafetyManager()
        safety.discard_all()
        event.accept()