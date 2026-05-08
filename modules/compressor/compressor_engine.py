"""
Universal File/Folder Compressor.

Modes:
  fast     — ZIP, compression level 1
  balanced — ZIP, compression level 6 (default)
  maximum  — 7z, LZMA2 ultra (requires py7zr)

Already-compressed formats skipped by default:
  jpg, jpeg, png, gif, webp, mp3, mp4, avi, mkv,
  zip, 7z, rar, gz, bz2, xz
"""
import os
import zipfile
from pathlib import Path
from typing import List, Callable

ALREADY_COMPRESSED = {
    "jpg","jpeg","png","gif","webp","heic",
    "mp3","mp4","avi","mkv","mov","flac","ogg","aac",
    "zip","7z","rar","gz","bz2","xz","tgz","br","zst",
}


def _should_compress(filepath: str, skip_compressed: bool) -> bool:
    if not skip_compressed:
        return True
    ext = Path(filepath).suffix.lstrip(".").lower()
    return ext not in ALREADY_COMPRESSED


def collect_files(sources: List[str]) -> List[str]:
    """Expand files and folders into a flat file list."""
    all_files = []
    for src in sources:
        if os.path.isfile(src):
            all_files.append(src)
        elif os.path.isdir(src):
            for root, _, files in os.walk(src):
                for f in files:
                    all_files.append(os.path.join(root, f))
    return all_files


def compress_zip(
    sources: List[str],
    output_path: str,
    level: int = 6,
    skip_compressed: bool = True,
    progress_cb: Callable = None,
) -> dict:
    """Compress to ZIP."""
    result = {"success": False, "files_added": 0, "files_skipped": 0,
              "output": output_path, "errors": []}

    files = collect_files(sources)
    total = len(files)
    if total == 0:
        result["errors"].append("No files to compress.")
        return result

    # Find common base for relative paths
    if len(sources) == 1 and os.path.isdir(sources[0]):
        base = os.path.dirname(sources[0])
    else:
        base = os.path.commonpath([os.path.dirname(f) if os.path.isfile(f) else f
                                   for f in sources]) if sources else ""

    compress_type = zipfile.ZIP_DEFLATED
    try:
        with zipfile.ZipFile(output_path, "w", compression=compress_type,
                             compresslevel=level) as z:
            for i, filepath in enumerate(files):
                if progress_cb:
                    progress_cb(int(i/total*100), f"Adding: {os.path.basename(filepath)}")
                if not _should_compress(filepath, skip_compressed):
                    # Store without compression
                    arcname = os.path.relpath(filepath, base)
                    z.write(filepath, arcname, compress_type=zipfile.ZIP_STORED)
                    result["files_skipped"] += 1
                else:
                    arcname = os.path.relpath(filepath, base)
                    z.write(filepath, arcname)
                    result["files_added"] += 1

        result["success"] = True
    except Exception as e:
        result["errors"].append(str(e))
    return result


def compress_7z(
    sources: List[str],
    output_path: str,
    skip_compressed: bool = True,
    progress_cb: Callable = None,
) -> dict:
    """Compress to 7z using py7zr."""
    result = {"success": False, "files_added": 0, "files_skipped": 0,
              "output": output_path, "errors": []}
    try:
        import py7zr
    except ImportError:
        result["errors"].append("py7zr not installed. Run: pip install py7zr")
        return result

    files = collect_files(sources)
    total = len(files)
    if total == 0:
        result["errors"].append("No files to compress.")
        return result

    base = os.path.commonpath([os.path.dirname(f) if os.path.isfile(f) else f
                               for f in sources]) if sources else ""

    try:
        with py7zr.SevenZipFile(output_path, "w") as z:
            for i, filepath in enumerate(files):
                if progress_cb:
                    progress_cb(int(i/total*100), f"Adding: {os.path.basename(filepath)}")
                arcname = os.path.relpath(filepath, base)
                z.write(filepath, arcname)
                result["files_added"] += 1
        result["success"] = True
    except Exception as e:
        result["errors"].append(str(e))
    return result