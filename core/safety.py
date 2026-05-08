"""
MANDATORY SAFETY SYSTEM

Protocol for every destructive file operation:
  1. Create temp copy of original
  2. Run operation on temp copy
  3. Preview result to user
  4. Approved  → move temp over original (or save to new path)
  5. Rejected  → securely discard temp

This prevents data loss on any failure.
"""
import os
import shutil
import uuid
from pathlib import Path
from config import TEMP_DIR


class SafetyManager:
    def __init__(self):
        self._active_temps: dict[str, str] = {}  # token → temp_path
        os.makedirs(TEMP_DIR, exist_ok=True)

    # ── Public API ────────────────────────────────────────────────────────────

    def create_temp_copy(self, source_path: str) -> tuple[str, str]:
        """
        Copy source to temp dir.
        Returns (token, temp_path).
        token is used to approve or discard later.
        """
        suffix = Path(source_path).suffix
        token = str(uuid.uuid4())
        temp_path = os.path.join(TEMP_DIR, f"{token}{suffix}")
        shutil.copy2(source_path, temp_path)
        self._active_temps[token] = temp_path
        return token, temp_path

    def create_temp_output(self, suffix: str) -> tuple[str, str]:
        """
        Create a blank temp file path for output (no source copy).
        Returns (token, temp_path).
        """
        token = str(uuid.uuid4())
        if not suffix.startswith("."):
            suffix = f".{suffix}"
        temp_path = os.path.join(TEMP_DIR, f"{token}{suffix}")
        self._active_temps[token] = temp_path
        return token, temp_path

    def approve(self, token: str, destination: str) -> bool:
        """
        User approved result.
        Move temp file to destination.
        """
        temp_path = self._active_temps.get(token)
        if not temp_path or not os.path.exists(temp_path):
            return False
        os.makedirs(os.path.dirname(destination) or ".", exist_ok=True)
        shutil.move(temp_path, destination)
        del self._active_temps[token]
        return True

    def discard(self, token: str) -> bool:
        """
        User rejected. Delete temp safely.
        """
        temp_path = self._active_temps.get(token)
        if not temp_path:
            return False
        self._safe_delete(temp_path)
        del self._active_temps[token]
        return True

    def discard_all(self):
        """Discard all active temp files (call on app close)."""
        for token in list(self._active_temps.keys()):
            self.discard(token)

    def get_temp_path(self, token: str) -> str | None:
        return self._active_temps.get(token)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _safe_delete(self, path: str):
        """Delete a file without recycling (temp files only)."""
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception as e:
            print(f"[Safety] Could not delete temp file {path}: {e}")