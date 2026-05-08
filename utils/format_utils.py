"""
Format-related helpers.
"""
from config import SUPPORTED_FORMATS


def get_all_extensions() -> list:
    result = []
    for exts in SUPPORTED_FORMATS.values():
        result.extend(exts)
    return result


def get_category(ext: str) -> str | None:
    ext = ext.lstrip(".").lower()
    for category, exts in SUPPORTED_FORMATS.items():
        if ext in exts:
            return category
    return None


def build_filter_string(category: str = None) -> str:
    if category:
        exts = SUPPORTED_FORMATS.get(category, [])
        pattern = " ".join(f"*.{e}" for e in exts)
        return f"{category.title()} ({pattern})"
    parts = []
    for cat, exts in SUPPORTED_FORMATS.items():
        pattern = " ".join(f"*.{e}" for e in exts)
        parts.append(f"{cat.title()} ({pattern})")
    parts.append("All Files (*)")
    return ";;".join(parts)