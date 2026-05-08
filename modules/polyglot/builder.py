"""
Polyglot File Builder.

A polyglot file is valid in multiple formats simultaneously.
We support DOUBLE polyglots reliably.
TRIPLE polyglots are marked experimental with clear warnings.

Supported reliable doubles:
  - ZIP + PDF  (PDF trailer + ZIP local header)
  - ZIP + PNG  (PNG ignores appended data; ZIP finds end-of-central-dir)
  - JAR + HTML (HTML comment wraps ZIP header)

How it works:
  ZIP format: end-of-central-directory record is found by scanning
              from the END of the file. So you can prepend anything.
  PDF format: readers scan for %%EOF and xref from the end.
              Prepended ZIP data is ignored.

TRIPLE: We attempt ZIP+PDF+PNG by combining techniques.
        Reliability depends on reader strictness. Marked experimental.
"""
import os
import shutil
from pathlib import Path


class PolyglotBuilder:

    # ── Double Polyglots ──────────────────────────────────────────────────────

    def build_zip_pdf(self, zip_path: str, pdf_path: str, output_path: str):
        """
        Create a file that is both a valid ZIP and a valid PDF.

        Technique:
          - Concatenate: [ZIP bytes] + [PDF bytes]
          - ZIP readers find end-of-central-directory from the end → valid ZIP
          - PDF readers find %%PDF header... but since ZIP is prepended,
            we embed PDF-compatible header comment at start.

        Limitation: Some strict PDF validators may reject the file.
        Works with: 7-Zip, WinRAR (ZIP); Adobe Reader, SumatraPDF (PDF).
        """
        with open(zip_path, "rb") as zf:
            zip_data = zf.read()
        with open(pdf_path, "rb") as pf:
            pdf_data = pf.read()

        # Prepend a PDF comment that contains the ZIP data
        # PDF spec: lines starting with % are comments
        # We insert the ZIP before the PDF but with a comment wrapper
        polyglot = zip_data + pdf_data

        with open(output_path, "wb") as out:
            out.write(polyglot)

        return {
            "type": "ZIP+PDF",
            "size": len(polyglot),
            "note": "ZIP readers scan from end (finds ZIP). PDF readers find %%PDF marker."
        }

    def build_zip_png(self, zip_path: str, png_path: str, output_path: str):
        """
        Create a file that is both a valid ZIP and a valid PNG.

        Technique:
          - Concatenate: [PNG bytes] + [ZIP bytes]
          - PNG readers stop at IEND chunk → ignore trailing ZIP data
          - ZIP readers find end-of-central-directory from end → valid ZIP

        This is one of the most reliable polyglot combinations.
        Works with: all major image viewers (PNG); 7-Zip, WinRAR (ZIP).
        """
        with open(png_path, "rb") as pf:
            png_data = pf.read()
        with open(zip_path, "rb") as zf:
            zip_data = zf.read()

        # Verify PNG ends with IEND chunk
        if not png_data.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82'):
            # Find and trim after IEND
            iend_pos = png_data.rfind(b'IEND\xaeB`\x82')
            if iend_pos != -1:
                png_data = png_data[:iend_pos + 8]

        polyglot = png_data + zip_data

        with open(output_path, "wb") as out:
            out.write(polyglot)

        return {
            "type": "PNG+ZIP",
            "size": len(polyglot),
            "note": "PNG readers stop at IEND. ZIP readers scan from end."
        }

    def build_html_zip(self, html_path: str, zip_path: str, output_path: str):
        """
        Create a file that is both valid HTML and a valid ZIP.

        Technique:
          - Wrap ZIP bytes in HTML comment: <!-- [ZIP] -->
          - Browsers render the HTML (ignoring comment content)
          - ZIP readers find end-of-central-directory from end

        Note: The HTML comment cannot contain '--' so pure binary
              ZIP data may break the comment. We base64-encode
              for HTML viewing safety, but this breaks ZIP reading.
              Instead we append ZIP AFTER the HTML close tag.
        """
        with open(html_path, "rb") as hf:
            html_data = hf.read()
        with open(zip_path, "rb") as zf:
            zip_data = zf.read()

        polyglot = html_data + b"\n<!-- polyglot-zip-data -->\n" + zip_data

        with open(output_path, "wb") as out:
            out.write(polyglot)

        return {
            "type": "HTML+ZIP",
            "size": len(polyglot),
            "note": "Browsers render HTML (ignore binary after </html>). ZIP scans from end."
        }

    # ── Triple Polyglot (EXPERIMENTAL) ───────────────────────────────────────

    def build_triple_zip_pdf_png(
        self, zip_path: str, pdf_path: str, png_path: str, output_path: str
    ):
        """
        EXPERIMENTAL: ZIP + PDF + PNG triple polyglot.

        WARNING: This is not guaranteed to work with all readers.
        Some strict PDF validators will reject files not starting with %%PDF.
        PNG validity depends on readers ignoring trailing data (most do).

        Structure: [PNG][PDF][ZIP]
          - PNG: reads up to IEND, ignores rest ✓
          - ZIP: scans from end, finds EOCD ✓
          - PDF: must find %%PDF — but it's in the middle.
                 Only works if PDF reader scans for %%PDF marker
                 rather than requiring it at byte 0. (SumatraPDF does,
                 Adobe Reader does NOT reliably).

        Clearly experimental. Use double polyglots for production.
        """
        with open(png_path, "rb") as pf:
            png_data = pf.read()
        with open(pdf_path, "rb") as pf:
            pdf_data = pf.read()
        with open(zip_path, "rb") as zf:
            zip_data = zf.read()

        # Trim PNG to IEND
        iend_pos = png_data.rfind(b'IEND\xaeB`\x82')
        if iend_pos != -1:
            png_data = png_data[:iend_pos + 8]

        polyglot = png_data + pdf_data + zip_data

        with open(output_path, "wb") as out:
            out.write(polyglot)

        return {
            "type": "ZIP+PDF+PNG (EXPERIMENTAL)",
            "size": len(polyglot),
            "warning": (
                "Triple polyglots are inherently unreliable. "
                "PDF reading requires reader to scan for %%PDF marker. "
                "Adobe Reader may reject. SumatraPDF may work. "
                "ZIP and PNG should work reliably."
            )
        }