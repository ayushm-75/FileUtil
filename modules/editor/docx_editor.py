"""
DOCX Editor using python-docx.

Capabilities:
  - View document structure (paragraphs, tables)
  - Find and replace text
  - Add/remove paragraphs
  - Basic formatting (bold, italic, font size)

LIMITATION:
  Complex layouts, tracked changes, macros, embedded objects
  may not be preserved perfectly.
  DOC (legacy binary) files must be converted to DOCX first.
"""
from docx import Document
from docx.shared import Pt, RGBColor
import re


def get_document_structure(docx_path: str) -> dict:
    """Return document structure for display."""
    doc = Document(docx_path)
    return {
        "paragraphs": [
            {
                "index": i,
                "text":  p.text,
                "style": p.style.name,
            }
            for i, p in enumerate(doc.paragraphs)
        ],
        "tables": [
            {
                "index": i,
                "rows":  len(t.rows),
                "cols":  len(t.columns),
                "preview": t.rows[0].cells[0].text[:50] if t.rows else "",
            }
            for i, t in enumerate(doc.tables)
        ],
        "section_count": len(doc.sections),
    }


def find_replace(
    input_path: str, output_path: str,
    find_text: str, replace_text: str,
    case_sensitive: bool = False,
) -> dict:
    """Find and replace text throughout document."""
    doc     = Document(input_path)
    count   = 0
    flags   = 0 if case_sensitive else re.IGNORECASE

    for para in doc.paragraphs:
        for run in para.runs:
            if re.search(find_text, run.text, flags):
                new_text  = re.sub(find_text, replace_text, run.text, flags=flags)
                count    += len(re.findall(find_text, run.text, flags))
                run.text  = new_text

    # Also search in table cells
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        if re.search(find_text, run.text, flags):
                            new_text  = re.sub(find_text, replace_text, run.text, flags=flags)
                            count    += len(re.findall(find_text, run.text, flags))
                            run.text  = new_text

    doc.save(output_path)
    return {"success": True, "replacements": count}


def add_paragraph(
    input_path: str, output_path: str,
    text: str, position: int = -1,
    style: str = "Normal",
) -> dict:
    """Add a paragraph at given position (-1 = end)."""
    doc = Document(input_path)
    if position == -1 or position >= len(doc.paragraphs):
        doc.add_paragraph(text, style=style)
    else:
        # Insert before existing paragraph
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        para = doc.paragraphs[position]._element
        new_para = doc.add_paragraph(text, style=style)._element
        para.addprevious(new_para)
    doc.save(output_path)
    return {"success": True}


def delete_paragraph(input_path: str, output_path: str, index: int) -> dict:
    """Delete paragraph at given 0-based index."""
    doc = Document(input_path)
    if 0 <= index < len(doc.paragraphs):
        p = doc.paragraphs[index]._element
        p.getparent().remove(p)
        doc.save(output_path)
        return {"success": True}
    return {"success": False, "error": f"Invalid paragraph index: {index}"}