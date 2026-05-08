"""
Centralized logging.
Emits to console AND to the UI log panel via EventBus.
"""
import logging


class AppLogger:
    _instance = None

    def __init__(self, event_bus=None):
        self.event_bus = event_bus
        self.logger = logging.getLogger("FileUtil")
        self.logger.setLevel(logging.DEBUG)

        if not self.logger.handlers:
            handler = logging.StreamHandler()
            fmt = logging.Formatter(
                "[%(asctime)s] %(levelname)s: %(message)s",
                datefmt="%H:%M:%S"
            )
            handler.setFormatter(fmt)
            self.logger.addHandler(handler)

    def _emit(self, level: str, msg: str):
        if self.event_bus:
            self.event_bus.emit("log", {"level": level, "msg": msg})

    def info(self, msg: str):
        self.logger.info(msg)
        self._emit("info", msg)

    def warning(self, msg: str):
        self.logger.warning(msg)
        self._emit("warning", msg)

    def error(self, msg: str):
        self.logger.error(msg)
        self._emit("error", msg)

    def debug(self, msg: str):
        self.logger.debug(msg)
        self._emit("debug", msg)

    def success(self, msg: str):
        self.logger.info(f"SUCCESS: {msg}")
        self._emit("success", msg)