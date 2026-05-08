"""
Application bootstrap.
Wires together core systems and all UI pages.
"""
import os
import sys

if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)

from core.event_bus import EventBus
from core.logger import AppLogger
from core.safety import SafetyManager
from ui.main_window import MainWindow
from ui.theme import DARK_THEME
from PySide6.QtWidgets import QApplication


def create_app():
    event_bus = EventBus()
    logger    = AppLogger(event_bus=event_bus)
    safety    = SafetyManager()

    logger.info("Starting Ultimate File Utility...")

    from ui.pages.converter_page     import ConverterPage
    from ui.pages.polyglot_page      import PolyglotPage
    from ui.pages.steganography_page import SteganographyPage
    from ui.pages.background_page    import BackgroundPage
    from ui.pages.analyzer_page      import AnalyzerPage
    from ui.pages.previewer_page     import PreviewerPage
    from ui.pages.batch_page         import BatchPage
    from ui.pages.fingerprint_page   import FingerprintPage
    from ui.pages.encryption_page    import EncryptionPage
    from ui.pages.repair_page        import RepairPage
    from ui.pages.extractor_page     import ExtractorPage
    from ui.pages.compressor_page    import CompressorPage
    from ui.pages.editor_page        import EditorPage
    from ui.pages.pdf_unlocker_page import PdfUnlockerPage


    pages = {
        "converter":     ConverterPage(event_bus=event_bus, safety=safety),
        "polyglot":      PolyglotPage(event_bus=event_bus, safety=safety),
        "steganography": SteganographyPage(event_bus=event_bus, safety=safety),
        "background":    BackgroundPage(event_bus=event_bus, safety=safety),
        "analyzer":      AnalyzerPage(event_bus=event_bus),
        "previewer":     PreviewerPage(event_bus=event_bus),
        "batch":         BatchPage(event_bus=event_bus, safety=safety),
        "fingerprint":   FingerprintPage(event_bus=event_bus),
        "encryption":    EncryptionPage(event_bus=event_bus, safety=safety),
        "repair":        RepairPage(event_bus=event_bus, safety=safety),
        "extractor":     ExtractorPage(event_bus=event_bus, safety=safety),
        "compressor":    CompressorPage(event_bus=event_bus, safety=safety),
        "editor":        EditorPage(event_bus=event_bus, safety=safety),
        "pdf_unlocker":  PdfUnlockerPage(event_bus=event_bus, safety=safety),
    }

    QApplication.instance().setStyleSheet(DARK_THEME)
    window = MainWindow(pages=pages, event_bus=event_bus)
    logger.info("UI initialized.")
    return window