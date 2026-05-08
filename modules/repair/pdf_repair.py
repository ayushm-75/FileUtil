"""
PDF repair using PyMuPDF (fitz).

What we can fix:
  - Corrupted cross-reference tables (fitz handles automatically)
  - Damaged page trees
  - Some encoding issues

What we CANNOT fix:
  - Physically damaged/truncated PDFs missing core data
  - Encrypted PDFs without password
  - PDFs where content streams are corrupted
"""
import os


def repair_pdf(input_path: str, output_path: str) -> dict:
    """Attempt PDF repair by re-saving through PyMuPDF."""
    import fitz

    result = {
        "success":    False,
        "pages":      0,
        "notes":      [],
        "warnings":   [],
    }

    try:
        # fitz can open many "broken" PDFs that other tools reject
        doc = fitz.open(input_path)

        if doc.is_encrypted:
            result["warnings"].append(
                "PDF is encrypted. Cannot repair without password."
            )
            doc.close()
            return result

        page_count = doc.page_count
        result["pages"] = page_count
        result["notes"].append(f"Opened PDF: {page_count} page(s).")

        # Check for pages we can render
        readable = 0
        for i in range(min(page_count, 5)):
            try:
                page = doc[i]
                page.get_text()
                readable += 1
            except Exception as e:
                result["warnings"].append(f"Page {i+1} may be corrupted: {e}")

        # Save as cleaned PDF
        doc.save(
            output_path,
            garbage=4,          # Garbage collect unreferenced objects
            deflate=True,       # Recompress streams
            clean=True,         # Clean and sanitize
            linear=False,
        )
        doc.close()

        result["success"] = True
        result["notes"].append(
            f"PDF re-saved with garbage collection and stream recompression. "
            f"{readable}/{min(page_count,5)} sample pages readable."
        )

    except Exception as e:
        result["warnings"].append(f"PDF repair failed: {e}")
        result["notes"].append(
            "Could not open PDF even with fitz. "
            "File may be too corrupted or is not a valid PDF."
        )

    return result