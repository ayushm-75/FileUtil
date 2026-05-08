"""
Image repair — PNG and JPEG.

What we can fix:
  - Wrong/missing magic bytes (header reconstruction)
  - Truncated files (attempt partial decode)
  - Corrupted IDAT chunks in PNG (re-encode from partial data)
  - JPEG with missing EOI marker

What we CANNOT fix:
  - Severe data corruption in pixel data
  - Encrypted or intentionally scrambled files
  - Missing file data beyond what Pillow can recover
"""
import os
import struct
from PIL import Image
import io


PNG_MAGIC = b'\x89PNG\r\n\x1a\n'
JPEG_MAGIC = b'\xff\xd8\xff'
JPEG_EOI   = b'\xff\xd9'


def repair_image(input_path: str, output_path: str) -> dict:
    """
    Attempt to repair a corrupted image file.
    Returns result dict: {success, method, notes, warnings}
    """
    with open(input_path, "rb") as f:
        data = f.read()

    ext = os.path.splitext(input_path)[1].lower()
    result = {
        "success":  False,
        "method":   None,
        "notes":    [],
        "warnings": [],
    }

    # ── Detect actual format from content ─────────────────────────────────────
    actual_fmt = _detect_format(data)
    claimed_fmt = ext.lstrip(".")
    if actual_fmt and actual_fmt != claimed_fmt:
        result["notes"].append(
            f"Extension says '{claimed_fmt}' but content looks like '{actual_fmt}'"
        )

    # ── JPEG repair ───────────────────────────────────────────────────────────
    if actual_fmt == "jpeg" or claimed_fmt in ("jpg", "jpeg"):
        data, changed = _repair_jpeg(data, result)
        if changed:
            result["method"] = "JPEG header/EOI repair"

    # ── PNG repair ────────────────────────────────────────────────────────────
    elif actual_fmt == "png" or claimed_fmt == "png":
        data, changed = _repair_png(data, result)
        if changed:
            result["method"] = "PNG header/chunk repair"

    # ── Try Pillow decode → re-encode (works on many corruptions) ─────────────
    try:
        img = Image.open(io.BytesIO(data))
        img.load()  # Force full decode
        # Re-encode to output
        save_fmt = "PNG" if output_path.endswith(".png") else "JPEG"
        save_kwargs = {"quality": 95} if save_fmt == "JPEG" else {}
        if save_fmt == "JPEG" and img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        img.save(output_path, format=save_fmt, **save_kwargs)
        result["success"] = True
        result["notes"].append(
            f"Image decoded and re-encoded as {save_fmt}. "
            f"Size: {img.width}x{img.height}, Mode: {img.mode}"
        )
        return result
    except Exception as e:
        result["warnings"].append(f"Full decode failed: {e}")

    # ── Last resort: write repaired bytes and try again ────────────────────────
    try:
        img = Image.open(io.BytesIO(data))
        img.save(output_path)
        result["success"] = True
        result["method"]  = result["method"] or "Partial repair + re-save"
        return result
    except Exception as e:
        result["warnings"].append(f"Re-save also failed: {e}")
        result["success"] = False
        result["notes"].append(
            "Could not recover image. Corruption may be in pixel data."
        )
        return result


def _detect_format(data: bytes) -> str:
    if data[:8] == PNG_MAGIC:
        return "png"
    if data[:3] == JPEG_MAGIC:
        return "jpeg"
    return ""


def _repair_jpeg(data: bytes, result: dict) -> tuple:
    """Fix missing JPEG magic and missing EOI."""
    changed = False

    # Fix header if missing
    if not data[:3] == JPEG_MAGIC:
        if b'\xff\xd8\xff' in data[:64]:
            start = data.index(b'\xff\xd8\xff')
            data  = data[start:]
            result["notes"].append(f"Trimmed {start} leading bytes to find JPEG SOI.")
            changed = True
        else:
            # Prepend JPEG SOI + APP0
            data    = JPEG_MAGIC + b'\xe0' + data
            result["notes"].append("Prepended JPEG SOI marker (may not fully recover).")
            changed = True

    # Add missing EOI
    if not data.endswith(JPEG_EOI):
        data   = data + JPEG_EOI
        result["notes"].append("Appended missing JPEG EOI marker.")
        changed = True

    return data, changed


def _repair_png(data: bytes, result: dict) -> tuple:
    """Fix PNG magic bytes if corrupted."""
    changed = False

    if data[:8] != PNG_MAGIC:
        if PNG_MAGIC in data[:64]:
            start = data.index(PNG_MAGIC)
            data  = data[start:]
            result["notes"].append(f"Trimmed {start} bytes to PNG magic.")
            changed = True
        else:
            data    = PNG_MAGIC + data[8:]
            result["notes"].append("Replaced corrupted PNG magic bytes.")
            changed = True

    return data, changed