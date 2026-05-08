"""
File utility functions.
Format detection, size, validation, metadata.
"""
import os
import magic
from pathlib import Path
from config import SUPPORTED_FORMATS


def get_mime_type(filepath: str) -> str:
    """Get MIME type via magic bytes (not extension)."""
    try:
        m = magic.Magic(mime=True)
        return m.from_file(filepath)
    except Exception:
        return "application/octet-stream"


def get_extension(filepath: str) -> str:
    """Get lowercase extension without dot."""
    return Path(filepath).suffix.lstrip(".").lower()


def get_filename_stem(filepath: str) -> str:
    """Get filename without extension."""
    return Path(filepath).stem


def get_filename(filepath: str) -> str:
    """Get full filename."""
    return Path(filepath).name


def human_size(size_bytes: int) -> str:
    """Convert bytes to human readable string."""
    if size_bytes == 0:
        return "0 B"
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def is_supported(filepath: str, category: str) -> bool:
    """Check if file extension is in supported list."""
    ext = get_extension(filepath)
    return ext in SUPPORTED_FORMATS.get(category, [])


def get_file_info(filepath: str) -> dict:
    """Collect basic file metadata."""
    stat = os.stat(filepath)
    return {
        "path":      filepath,
        "name":      get_filename(filepath),
        "stem":      get_filename_stem(filepath),
        "ext":       get_extension(filepath),
        "size":      stat.st_size,
        "size_hr":   human_size(stat.st_size),
        "mime":      get_mime_type(filepath),
        "modified":  stat.st_mtime,
    }


def read_bytes(filepath: str, count: int = 512) -> bytes:
    """Read first N bytes of a file."""
    with open(filepath, "rb") as f:
        return f.read(count)


def write_bytes(filepath: str, data: bytes):
    """Write raw bytes to a file."""
    with open(filepath, "wb") as f:
        f.write(data)