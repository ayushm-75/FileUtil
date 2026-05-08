"""
Global configuration and constants.
Single source of truth for paths and settings.
"""
import os
import sys

# ── Path resolution ───────────────────────────────────────────────────────────
# Works both in dev (plain Python) and frozen (PyInstaller exe)
if getattr(sys, 'frozen', False):
    ROOT_DIR = sys._MEIPASS
else:
    ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Directories ───────────────────────────────────────────────────────────────
TEMP_DIR   = os.path.join(ROOT_DIR, "temp")
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")

# ── ffmpeg binaries ───────────────────────────────────────────────────────────
FFMPEG_PATH  = os.path.join(ASSETS_DIR, "ffmpeg", "ffmpeg.exe")
FFPROBE_PATH = os.path.join(ASSETS_DIR, "ffmpeg", "ffprobe.exe")

# ── Supported formats ─────────────────────────────────────────────────────────
SUPPORTED_FORMATS = {
    "image":    ["png", "jpg", "jpeg", "webp", "bmp", "tiff"],
    "document": ["pdf", "txt"],
    "audio":    ["mp3", "wav"],
    "video":    ["mp4", "avi"],
}

# ── App metadata ──────────────────────────────────────────────────────────────
APP_NAME    = "Ultimate File Utility"
APP_VERSION = "1.0.0"

# ── Ensure required dirs exist ────────────────────────────────────────────────
os.makedirs(TEMP_DIR, exist_ok=True)