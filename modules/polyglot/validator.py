"""
Polyglot file validator.
Checks that a file satisfies multiple format signatures.
"""
import os
import zipfile
import struct
from pathlib import Path


# Magic byte signatures
SIGNATURES = {
    "zip":  [(0, b'PK\x03\x04')],
    "pdf":  [(0, b'%PDF')],
    "png":  [(0, b'\x89PNG\r\n\x1a\n')],
    "jpg":  [(0, b'\xff\xd8\xff')],
    "html": [(0, b'<!DOCTYPE'), (0, b'<html'), (0, b'<!--')],
    "gif":  [(0, b'GIF87a'), (0, b'GIF89a')],
}


class PolyglotValidator:

    def validate_format(self, filepath: str, fmt: str) -> dict:
        """Check if file satisfies a single format."""
        with open(filepath, "rb") as f:
            header = f.read(32)

        result = {"format": fmt, "valid": False, "reason": ""}

        sigs = SIGNATURES.get(fmt.lower(), [])
        if not sigs:
            result["reason"] = f"No signature known for '{fmt}'"
            return result

        for offset, sig in sigs:
            if header[offset:offset+len(sig)] == sig:
                result["valid"] = True
                result["reason"] = f"Magic bytes match at offset {offset}"
                return result

        # Special: ZIP can be appended (check from end)
        if fmt.lower() == "zip":
            try:
                with zipfile.ZipFile(filepath, "r") as z:
                    names = z.namelist()
                    result["valid"] = True
                    result["reason"] = f"Valid ZIP (append mode). Contains: {names[:3]}"
                    return result
            except Exception:
                pass

        result["reason"] = "Magic bytes not found"
        return result

    def validate_polyglot(self, filepath: str, formats: list) -> dict:
        """Check file against multiple formats."""
        results = {}
        all_valid = True
        for fmt in formats:
            r = self.validate_format(filepath, fmt)
            results[fmt] = r
            if not r["valid"]:
                all_valid = False

        return {
            "filepath": filepath,
            "formats_checked": formats,
            "all_valid": all_valid,
            "details": results
        }

    def detect_polyglot(self, filepath: str) -> dict:
        """Auto-detect which formats a file satisfies."""
        matched = []
        with open(filepath, "rb") as f:
            header = f.read(32)

        for fmt, sigs in SIGNATURES.items():
            for offset, sig in sigs:
                if header[offset:offset+len(sig)] == sig:
                    matched.append(fmt)
                    break

        # Always check ZIP from end
        if "zip" not in matched:
            try:
                with zipfile.ZipFile(filepath, "r"):
                    matched.append("zip (appended)")
            except Exception:
                pass

        return {
            "filepath": filepath,
            "detected_formats": matched,
            "is_polyglot": len(matched) > 1
        }