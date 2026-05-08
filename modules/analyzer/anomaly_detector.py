"""
Anomaly detection in files.
Checks for suspicious patterns.
"""
import zipfile
import os


def detect_anomalies(filepath: str, analysis: dict) -> list:
    """
    Return list of anomaly strings found in file.
    """
    anomalies = []

    # Extension mismatch
    if analysis.get("extension_mismatch"):
        anomalies.append(
            f"⚠️  Extension .{analysis['extension']} does not match "
            f"real type: {analysis['real_mime']}"
        )

    # High entropy (possible encryption)
    if analysis.get("high_entropy"):
        anomalies.append(
            f"⚠️  High entropy ({analysis['entropy']:.2f}/8.0) — "
            "file may be encrypted or compressed"
        )

    # Multiple format signatures (polyglot)
    header_hex = analysis.get("header_hex", "")
    sigs_found = []
    if header_hex[:8] == "89504e47":
        sigs_found.append("PNG")
    if header_hex[:8] == "ffd8ffe0" or header_hex[:6] == "ffd8ff":
        sigs_found.append("JPEG")
    if header_hex[:8] == "25504446":
        sigs_found.append("PDF")
    if header_hex[:8] == "504b0304":
        sigs_found.append("ZIP")
    if len(sigs_found) > 1:
        anomalies.append(f"🔴 Multiple format signatures detected: {sigs_found} — possible polyglot")

    # ZIP from end-of-central-directory (appended ZIP)
    try:
        with zipfile.ZipFile(filepath, "r") as z:
            names = z.namelist()
        if analysis.get("extension") not in ["zip", "jar", "docx", "xlsx", "pptx", "apk"]:
            anomalies.append(
                f"⚠️  File is a valid ZIP archive despite .{analysis['extension']} extension. "
                f"Contains: {names[:5]}"
            )
    except Exception:
        pass

    # Null bytes in unexpected places
    with open(filepath, "rb") as f:
        sample = f.read(1024)
    if b"\x00" * 8 in sample and analysis.get("extension") in ["txt", "html", "py", "js"]:
        anomalies.append("⚠️  Unusual null byte sequences found in text file")

    # Zero-size file
    if analysis.get("size_bytes", 1) == 0:
        anomalies.append("⚠️  File is empty (0 bytes)")

    return anomalies