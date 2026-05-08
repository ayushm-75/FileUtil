"""
Entry point for Ultimate File Utility.
"""
import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from app import create_app


def _get_icon_path() -> str:
    """Resolve icon path for both dev and frozen (PyInstaller) exe."""
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", "icons", "icon.ico")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Ultimate File Utility")
    app.setOrganizationName("FileUtil")

    # Set icon at APPLICATION level (covers taskbar + all windows)
    icon_path = _get_icon_path()
    if os.path.exists(icon_path):
        icon = QIcon(icon_path)
        app.setWindowIcon(icon)

    window = create_app()

    # Also set on window directly (belt and suspenders)
    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()