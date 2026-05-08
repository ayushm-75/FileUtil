"""
Path manipulation utilities.
"""
import os
import re
from pathlib import Path
from config import TEMP_DIR


def sanitize_filename(name: str) -> str:
    """Remove characters illegal in Windows filenames."""
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)


def ensure_dir(path: str):
    """Create directory tree for a file path."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def swap_extension(filepath: str, new_ext: str) -> str:
    """Return filepath with a different extension."""
    if not new_ext.startswith("."):
        new_ext = f".{new_ext}"
    return str(Path(filepath).with_suffix(new_ext))


def in_temp(filename: str) -> str:
    """Return full path inside TEMP_DIR."""
    return os.path.join(TEMP_DIR, filename)


def unique_output_path(directory: str, stem: str, ext: str) -> str:
    """
    Return a unique output path.
    If stem.ext exists, returns stem_1.ext, stem_2.ext, etc.
    """
    if not ext.startswith("."):
        ext = f".{ext}"
    candidate = os.path.join(directory, f"{stem}{ext}")
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{stem}_{counter}{ext}")
        counter += 1
    return candidate