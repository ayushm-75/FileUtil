"""
Document conversion.

Supported:
  PDF  → TXT   (pypdf text extraction)
  TXT  → PDF   (reportlab)
  DOCX → PDF   (python-docx + reportlab)
  PDF  → DOCX  (pypdf text → docx — text only, layout not preserved)
  DOC  → DOCX  (requires LibreOffice — clearly stated)
  DOC  → PDF   (requires LibreOffice — clearly stated)

HONEST LIMITATIONS:
  - PDF→DOCX loses all formatting, images, tables
  - DOC conversion requires LibreOffice installed locally
  - DOCX→PDF via reportlab loses advanced formatting
    (headers, footers, complex tables, styles)
    For production-quality DOCX→PDF: LibreOffice gives better results
"""
import os
from pathlib import Path


# ── PDF → TXT ─────────────────────────────────────────────────────────────────

def pdf_to_text(input_path: str, output_path: str):
    """Extract all text from PDF. Layout not preserved."""
    from pypdf import PdfReader
    reader = PdfReader(input_path)
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages_text.append(f"--- Page {i+1} ---\n{text}")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(pages_text))


# ── TXT → PDF ─────────────────────────────────────────────────────────────────

def text_to_pdf(input_path: str, output_path: str):
    """Convert plain text to PDF using reportlab."""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4

    with open(input_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    page_w, page_h = A4
    margin      = 50
    line_height = 13
    max_lines   = int((page_h - 2 * margin) / line_height)

    c = canvas.Canvas(output_path, pagesize=A4)
    c.setFont("Helvetica", 9)

    y = page_h - margin
    for i, line in enumerate(lines):
        if i > 0 and i % max_lines == 0:
            c.showPage()
            c.setFont("Helvetica", 9)
            y = page_h - margin
        # Truncate very long lines
        text = line.rstrip()
        if len(text) > 120:
            text = text[:120] + "…"
        c.drawString(margin, y, text)
        y -= line_height
    c.save()


# ── DOCX → PDF ────────────────────────────────────────────────────────────────

def docx_to_pdf(input_path: str, output_path: str):
    """
    Convert DOCX to PDF.

    Strategy:
      1. Try LibreOffice headless (best quality, preserves layout)
      2. Fall back to reportlab (text only, no layout preservation)
    """
    if _try_libreoffice_convert(input_path, output_path, "pdf"):
        return

    # Fallback: extract text via python-docx → reportlab PDF
    from docx import Document
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4

    doc = Document(input_path)
    lines = []
    for para in doc.paragraphs:
        lines.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells)
            lines.append(row_text)

    page_w, page_h = A4
    margin      = 50
    line_height = 14
    max_lines   = int((page_h - 2 * margin) / line_height)

    c = canvas.Canvas(output_path, pagesize=A4)
    c.setFont("Helvetica", 10)
    y = page_h - margin

    for i, line in enumerate(lines):
        if i > 0 and i % max_lines == 0:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = page_h - margin
        text = line[:110] + ("…" if len(line) > 110 else "")
        c.drawString(margin, y, text)
        y -= line_height

    c.save()


# ── PDF → DOCX ────────────────────────────────────────────────────────────────

def pdf_to_docx(input_path: str, output_path: str):
    """
    Convert PDF to DOCX.
    Text only — layout, images, tables are NOT preserved.
    This is a fundamental PDF limitation without ML tools.
    """
    from pypdf import PdfReader
    from docx import Document
    from docx.shared import Pt

    reader = PdfReader(input_path)
    doc    = Document()

    doc.add_heading("Converted from PDF", level=1)
    doc.add_paragraph(
        "⚠ Layout, images, and tables are not preserved in PDF→DOCX conversion."
    )

    for i, page in enumerate(reader.pages):
        doc.add_heading(f"Page {i+1}", level=2)
        text = page.extract_text() or "(no text on this page)"
        para = doc.add_paragraph(text)
        para.style.font.size = Pt(10)

    doc.save(output_path)


# ── DOCX → TXT ───────────────────────────────────────────────────────────────

def docx_to_text(input_path: str, output_path: str):
    """Extract plain text from DOCX."""
    from docx import Document
    doc   = Document(input_path)
    lines = [para.text for para in doc.paragraphs]
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ── TXT → DOCX ───────────────────────────────────────────────────────────────

def text_to_docx(input_path: str, output_path: str):
    """Convert plain text file to DOCX."""
    from docx import Document
    doc = Document()
    with open(input_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            doc.add_paragraph(line.rstrip())
    doc.save(output_path)


# ── DOC → * (LibreOffice required) ───────────────────────────────────────────

def doc_to_pdf(input_path: str, output_path: str):
    """
    Convert legacy DOC to PDF.
    Requires LibreOffice installed.
    Falls back to: doc→docx (python-docx cannot read .doc) → error.
    """
    if not _try_libreoffice_convert(input_path, output_path, "pdf"):
        raise RuntimeError(
            "DOC→PDF requires LibreOffice installed.\n"
            "Download: https://www.libreoffice.org/download/\n"
            "Alternative: open in Word → Save As PDF, or convert to DOCX first."
        )


def doc_to_docx(input_path: str, output_path: str):
    """
    Convert legacy DOC to DOCX.
    Requires LibreOffice.
    """
    if not _try_libreoffice_convert(input_path, output_path, "docx"):
        raise RuntimeError(
            "DOC→DOCX requires LibreOffice installed.\n"
            "python-docx cannot read legacy .doc binary format."
        )


# ── LibreOffice headless helper ───────────────────────────────────────────────

def _try_libreoffice_convert(input_path: str, output_path: str, target_fmt: str) -> bool:
    """
    Try to convert using LibreOffice headless mode.
    Returns True if successful, False if LibreOffice not found.
    """
    import subprocess
    import shutil
    import tempfile

    lo_paths = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "soffice",
        "libreoffice",
    ]

    soffice = None
    for path in lo_paths:
        if shutil.which(path) or os.path.exists(path):
            soffice = path
            break

    if not soffice:
        return False

    out_dir = os.path.dirname(output_path) or "."
    cmd = [
        soffice,
        "--headless",
        "--convert-to", target_fmt,
        "--outdir", out_dir,
        input_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            # LibreOffice outputs with original stem
            stem     = Path(input_path).stem
            lo_out   = os.path.join(out_dir, f"{stem}.{target_fmt}")
            if os.path.exists(lo_out) and lo_out != output_path:
                import shutil as sh
                sh.move(lo_out, output_path)
            return True
    except Exception:
        pass
    return False