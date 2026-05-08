"""
PDF Editor using PyMuPDF.

Capabilities:
  - Reorder pages
  - Delete pages
  - Replace page content with new text (basic)
  - Replace images on a page

LIMITATION:
  Editing existing PDF text in-place (like a word processor) is NOT
  reliably possible without ML-based layout analysis.
  PyMuPDF can INSERT text as an overlay but cannot modify
  the original text flow of a PDF.
  For true PDF text editing: use a dedicated PDF editor or
  convert to DOCX first.
"""


def get_page_info(pdf_path: str) -> list:
    """Return list of page info dicts."""
    import fitz
    doc   = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        pages.append({
            "index":  i,
            "number": i + 1,
            "width":  page.rect.width,
            "height": page.rect.height,
            "text_preview": page.get_text()[:100].replace("\n"," "),
        })
    doc.close()
    return pages


def delete_pages(input_path: str, output_path: str, page_indices: list) -> dict:
    """Delete pages by 0-based index list."""
    import fitz
    doc = fitz.open(input_path)
    doc.delete_pages(page_indices)
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    return {"success": True, "pages_deleted": len(page_indices)}


def reorder_pages(input_path: str, output_path: str, new_order: list) -> dict:
    """
    Reorder pages.
    new_order: list of 0-based page indices in desired order.
    e.g. [2,0,1] puts page 3 first, then page 1, then page 2.
    """
    import fitz
    doc = fitz.open(input_path)
    doc.select(new_order)
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    return {"success": True, "new_order": new_order}


def add_text_overlay(
    input_path: str, output_path: str,
    page_index: int, text: str,
    x: float = 50, y: float = 50,
    font_size: float = 12,
    color: tuple = (0, 0, 0),
) -> dict:
    """
    Add text overlay to a specific page.
    This does NOT edit existing text — it adds new text on top.
    """
    import fitz
    doc  = fitz.open(input_path)
    page = doc[page_index]
    page.insert_text(
        (x, y), text,
        fontsize=font_size,
        color=color,
    )
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    return {"success": True}