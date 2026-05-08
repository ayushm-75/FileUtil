"""
Universal Extractor Engine.

Supported formats:
  ZIP  — built-in zipfile
  7z   — py7zr
  RAR  — rarfile (requires unrar.exe on Windows for extraction)
  TAR/GZ/BZ2/XZ — built-in tarfile
  APK  — ZIP-based, handled by zipfile
  EXE  — SFX detection + 7z fallback
  ISO  — basic ISO9660 listing (extraction requires 7z)

Recursive extraction:
  After extracting, scan output for more archives and extract those.
  Depth-limited to prevent infinite recursion.

HONEST LIMITATIONS:
  RAR: requires unrar.exe or WinRAR on PATH for extraction.
       We detect the format but cannot extract without it.
  ISO: full extraction requires 7z on PATH or py7zr (no ISO support).
  EXE SFX: 7z can handle many SFX formats but not all.
  Password-protected archives: not supported.
"""
import os
import zipfile
import tarfile
import shutil
from pathlib import Path
from typing import Callable


# ── Format detection ──────────────────────────────────────────────────────────

def detect_archive_format(filepath: str) -> str:
    """Return archive type string or 'unknown'."""
    with open(filepath, "rb") as f:
        header = f.read(16)

    if header[:4] == b'PK\x03\x04' or header[:4] == b'PK\x05\x06':
        return "zip"
    if header[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    if header[:7] == b"Rar!\x1a\x07\x00" or header[:8] == b"Rar!\x1a\x07\x01\x00":
        return "rar"
    if header[:5] == b"\x1f\x8b\x08" or filepath.endswith(".tar.gz"):
        return "tar.gz"
    if header[:3] == b"BZh":
        return "tar.bz2"
    if header[:6] == b"\xfd7zXZ\x00":
        return "tar.xz"
    if header[:5] == b"ustar" or filepath.endswith(".tar"):
        return "tar"
    if header[:2] == b"MZ":
        return "exe"  # Might be SFX
    if header[:8] == b"\x43\x44\x30\x30\x31":
        return "iso"
    # Check extension fallbacks
    ext = Path(filepath).suffix.lower()
    ext_map = {
        ".zip":"zip", ".apk":"zip", ".jar":"zip", ".docx":"zip",
        ".xlsx":"zip", ".pptx":"zip",
        ".7z":"7z", ".rar":"rar",
        ".tar":"tar", ".gz":"tar.gz", ".bz2":"tar.bz2", ".xz":"tar.xz",
        ".tgz":"tar.gz", ".tbz2":"tar.bz2",
        ".iso":"iso", ".exe":"exe",
    }
    return ext_map.get(ext, "unknown")


def is_archive(filepath: str) -> bool:
    return detect_archive_format(filepath) != "unknown"


# ── Extractors ────────────────────────────────────────────────────────────────

def extract_zip(filepath: str, output_dir: str, progress_cb: Callable = None) -> dict:
    result = {"success": False, "files": [], "errors": [], "format": "ZIP"}
    os.makedirs(output_dir, exist_ok=True)
    try:
        with zipfile.ZipFile(filepath, "r") as z:
            names = z.namelist()
            total = len(names)
            for i, name in enumerate(names):
                if progress_cb:
                    progress_cb(int(i / total * 100), f"Extracting: {name}")
                try:
                    z.extract(name, output_dir)
                    result["files"].append(name)
                except Exception as e:
                    result["errors"].append(f"{name}: {e}")
        result["success"] = True
    except Exception as e:
        result["errors"].append(str(e))
    return result


def extract_7z(filepath: str, output_dir: str, progress_cb: Callable = None) -> dict:
    result = {"success": False, "files": [], "errors": [], "format": "7-Zip"}
    os.makedirs(output_dir, exist_ok=True)
    try:
        import py7zr
        with py7zr.SevenZipFile(filepath, mode="r") as z:
            names = z.getnames()
            if progress_cb:
                progress_cb(10, f"Extracting {len(names)} files...")
            z.extractall(path=output_dir)
            result["files"] = names
        result["success"] = True
    except ImportError:
        result["errors"].append("py7zr not installed. Run: pip install py7zr")
    except Exception as e:
        result["errors"].append(str(e))
    return result


def extract_rar(filepath: str, output_dir: str, progress_cb: Callable = None) -> dict:
    result = {"success": False, "files": [], "errors": [], "format": "RAR"}
    os.makedirs(output_dir, exist_ok=True)
    try:
        import rarfile
        if not rarfile.UNRAR_TOOL and not shutil.which("unrar"):
            result["errors"].append(
                "RAR extraction requires UnRAR tool.\n"
                "Download: https://www.rarlab.com/rar_add.htm\n"
                "Or install WinRAR and ensure unrar.exe is on PATH."
            )
            return result
        with rarfile.RarFile(filepath, "r") as r:
            names = r.namelist()
            for i, name in enumerate(names):
                if progress_cb:
                    progress_cb(int(i / len(names) * 100), f"Extracting: {name}")
                try:
                    r.extract(name, output_dir)
                    result["files"].append(name)
                except Exception as e:
                    result["errors"].append(f"{name}: {e}")
        result["success"] = True
    except Exception as e:
        result["errors"].append(str(e))
    return result


def extract_tar(filepath: str, output_dir: str, progress_cb: Callable = None) -> dict:
    result = {"success": False, "files": [], "errors": [], "format": "TAR"}
    os.makedirs(output_dir, exist_ok=True)
    try:
        mode = "r:*"  # Auto-detect compression
        with tarfile.open(filepath, mode) as t:
            members = t.getmembers()
            for i, member in enumerate(members):
                if progress_cb:
                    progress_cb(int(i / len(members) * 100), f"Extracting: {member.name}")
                # Security: prevent path traversal
                safe_path = os.path.join(output_dir, member.name)
                if not os.path.abspath(safe_path).startswith(os.path.abspath(output_dir)):
                    result["errors"].append(f"Skipped (path traversal): {member.name}")
                    continue
                try:
                    t.extract(member, output_dir)
                    result["files"].append(member.name)
                except Exception as e:
                    result["errors"].append(f"{member.name}: {e}")
        result["success"] = True
    except Exception as e:
        result["errors"].append(str(e))
    return result


def extract_exe_sfx(filepath: str, output_dir: str, progress_cb: Callable = None) -> dict:
    """Try to extract SFX EXE using 7z."""
    result = {"success": False, "files": [], "errors": [], "format": "EXE/SFX"}
    os.makedirs(output_dir, exist_ok=True)

    seven_zip = shutil.which("7z") or shutil.which("7za")
    if not seven_zip:
        # Try common install paths
        for p in [
            r"C:\Program Files\7-Zip\7z.exe",
            r"C:\Program Files (x86)\7-Zip\7z.exe",
        ]:
            if os.path.exists(p):
                seven_zip = p
                break

    if not seven_zip:
        result["errors"].append(
            "7-Zip not found. Install from https://7-zip.org to extract EXE/SFX files."
        )
        return result

    import subprocess
    cmd = [seven_zip, "x", filepath, f"-o{output_dir}", "-y"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            result["success"] = True
            result["files"]   = [
                str(p) for p in Path(output_dir).rglob("*") if p.is_file()
            ]
        else:
            result["errors"].append(r.stderr or "7z returned non-zero exit code")
    except Exception as e:
        result["errors"].append(str(e))
    return result


# ── Master extractor ──────────────────────────────────────────────────────────

def extract(
    filepath: str,
    output_dir: str,
    recursive: bool = True,
    max_depth: int = 3,
    current_depth: int = 0,
    progress_cb: Callable = None,
) -> dict:
    """
    Extract any supported archive.
    Optionally recurse into extracted archives.
    """
    fmt = detect_archive_format(filepath)

    dispatch = {
        "zip":     extract_zip,
        "7z":      extract_7z,
        "rar":     extract_rar,
        "tar":     extract_tar,
        "tar.gz":  extract_tar,
        "tar.bz2": extract_tar,
        "tar.xz":  extract_tar,
        "exe":     extract_exe_sfx,
        "iso":     extract_exe_sfx,  # 7z can handle ISO
    }

    fn = dispatch.get(fmt)
    if not fn:
        return {
            "success": False,
            "files":   [],
            "errors":  [f"Unsupported format: '{fmt}' — {os.path.basename(filepath)}"],
            "format":  fmt,
        }

    result = fn(filepath, output_dir, progress_cb)

    # Recursive extraction
    if recursive and current_depth < max_depth and result.get("success"):
        for root, _, files in os.walk(output_dir):
            for fname in files:
                nested = os.path.join(root, fname)
                if nested == filepath:
                    continue
                nested_fmt = detect_archive_format(nested)
                if nested_fmt != "unknown":
                    nested_out = nested + "_extracted"
                    sub = extract(
                        nested, nested_out,
                        recursive=True,
                        max_depth=max_depth,
                        current_depth=current_depth + 1,
                        progress_cb=progress_cb,
                    )
                    if sub.get("success"):
                        result["files"].append(
                            f"[RECURSIVE depth {current_depth+1}] {fname}: "
                            f"{len(sub['files'])} files"
                        )

    return result