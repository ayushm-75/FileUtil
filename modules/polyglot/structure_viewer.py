"""
Polyglot structure viewer — enhanced with format explanations.
"""
import os
import zipfile


FORMAT_EXPLANATIONS = {
    "PNG": (
        "PNG uses a chunk-based structure. Readers stop at the IEND chunk. "
        "Any data appended after IEND is ignored by image viewers, "
        "making PNG ideal as the first component of a polyglot."
    ),
    "ZIP": (
        "ZIP readers locate the End-of-Central-Directory (EOCD) record by "
        "scanning backwards from the END of the file. This means a ZIP archive "
        "can have arbitrary data prepended and still be valid — "
        "the ZIP reader simply scans past it."
    ),
    "PDF": (
        "PDF readers search for the %%PDF magic marker and the %%EOF marker. "
        "Some readers (SumatraPDF) tolerate leading data; strict readers "
        "(Adobe Reader) require %%PDF at byte 0."
    ),
    "HTML": (
        "Browsers render HTML and ignore non-HTML content after the closing tag. "
        "Binary data appended after </html> is not displayed."
    ),
}


class PolyglotStructureViewer:

    def analyze(self, filepath: str) -> dict:
        size = os.path.getsize(filepath)
        with open(filepath, "rb") as f:
            data = f.read()

        segments   = []
        detections = []

        # PNG
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            iend = data.rfind(b'IEND\xaeB`\x82')
            png_end = (iend + 8) if iend != -1 else 8
            segments.append({
                "format":      "PNG",
                "start":       0,
                "end":         png_end,
                "size":        png_end,
                "explanation": FORMAT_EXPLANATIONS["PNG"],
            })
            detections.append("PNG")

        # PDF
        pdf_start = data.find(b'%PDF')
        if pdf_start != -1:
            pdf_eof = data.rfind(b'%%EOF')
            pdf_end = (pdf_eof + 5) if pdf_eof != -1 else len(data)
            segments.append({
                "format":      "PDF",
                "start":       pdf_start,
                "end":         pdf_end,
                "size":        pdf_end - pdf_start,
                "explanation": FORMAT_EXPLANATIONS["PDF"],
            })
            detections.append("PDF")

        # ZIP (from EOCD at end)
        eocd = data.rfind(b'PK\x05\x06')
        if eocd != -1:
            zip_lf = data.find(b'PK\x03\x04')
            if zip_lf != -1:
                contents = []
                try:
                    with zipfile.ZipFile(filepath) as z:
                        contents = z.namelist()
                except Exception:
                    pass
                segments.append({
                    "format":      "ZIP",
                    "start":       zip_lf,
                    "end":         size,
                    "size":        size - zip_lf,
                    "contents":    contents,
                    "explanation": FORMAT_EXPLANATIONS["ZIP"],
                })
                detections.append("ZIP")

        # HTML
        if b'<!DOCTYPE' in data[:512] or b'<html' in data[:512]:
            segments.append({
                "format":      "HTML",
                "start":       0,
                "end":         len(data),
                "size":        len(data),
                "explanation": FORMAT_EXPLANATIONS["HTML"],
            })
            detections.append("HTML")

        return {
            "total_size":  size,
            "segments":    segments,
            "detections":  detections,
            "is_polyglot": len(detections) > 1,
        }

    def format_report(self, analysis: dict) -> str:
        lines = [
            f"File Size:   {analysis['total_size']:,} bytes",
            f"Formats:     {', '.join(analysis['detections']) or 'None detected'}",
            f"Is Polyglot: {'YES ✅' if analysis['is_polyglot'] else 'NO'}",
            "",
        ]
        for seg in analysis["segments"]:
            lines += [
                f"[{seg['format']}]",
                f"  Byte range: {seg['start']:,} → {seg['end']:,}",
                f"  Size:       {seg['size']:,} bytes",
            ]
            if seg.get("contents"):
                lines.append(f"  ZIP contents: {seg['contents'][:5]}")
            if seg.get("explanation"):
                lines.append(f"  How it works: {seg['explanation']}")
            lines.append("")
        return "\n".join(lines)