"""
PDF Unlocker using pikepdf — Stable Version.
Avoids crash-prone operations. Matches working singleton script logic.
"""
import os


def unlock_pdf(input_path: str, output_path: str, password: str = "") -> dict:
    """
    Remove all restrictions and encryption from a PDF.
    """
    result = {
        "success": False,
        "was_encrypted": False,
        "had_restrictions": False,
        "restriction_map": {},
        "notes": [],
        "warnings": [],
        "output": output_path,
    }

    if not os.path.exists(input_path):
        result["warnings"].append(f"Input file not found: {input_path}")
        return result

    out_dir = os.path.dirname(os.path.abspath(output_path))
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as e:
        result["warnings"].append(f"Cannot create output directory: {e}")
        return result

    try:
        import pikepdf
        result["notes"].append(f"pikepdf version: {pikepdf.__version__}")
    except ImportError:
        result["warnings"].append("pikepdf is not installed. Run: pip install pikepdf")
        return result

    pdf = None
    try:
        # ── Open ──────────────────────────────────────────────────────────────
        open_kwargs = {}
        if password:
            open_kwargs["password"] = password

        try:
            pdf = pikepdf.open(input_path, **open_kwargs)
        except pikepdf.PasswordError:
            if password:
                try:
                    pdf = pikepdf.open(input_path)
                    result["notes"].append("Opened without password (owner-only lock).")
                except pikepdf.PasswordError:
                    result["warnings"].append("Incorrect password.")
                    return result
            else:
                result["warnings"].append("PDF requires a password to open.")
                return result

        result["was_encrypted"] = pdf.is_encrypted
        result["notes"].append(f"Opened successfully. is_encrypted: {pdf.is_encrypted}")

        # ── Save ───────────────────────────────────────────────────────────────
        # This is the core operation that matches your working script.
        pdf.save(output_path, encryption=False)
        result["notes"].append(f"Saved to: {output_path}")

        # ── Verify ─────────────────────────────────────────────────────────────
        try:
            verify = pikepdf.open(output_path)
            result["notes"].append(f"Verified: pages={len(verify.pages)}, encrypted={verify.is_encrypted}")
            verify.close()

            if os.path.getsize(output_path) < 100:
                result["warnings"].append("Output file is suspiciously small.")
                return result

        except Exception as ve:
            result["notes"].append(f"Verification warning: {ve}")

        result["success"] = True

    except pikepdf.PdfError as e:
        result["warnings"].append(f"PDF error: {e}")
    except Exception as e:
        result["warnings"].append(f"Unexpected error: {type(e).__name__}: {e}")
    finally:
        if pdf is not None:
            try:
                pdf.close()
            except Exception:
                pass

    return result


def inspect_pdf_security(input_path: str, password: str = "") -> dict:
    """
    Inspect PDF security settings.
    """
    report = {
        "is_encrypted": False,
        "can_open": False,
        "encryption_method": None,
        "restrictions": {},
        "notes": [],
    }

    if not os.path.exists(input_path):
        report["notes"].append(f"File not found: {input_path}")
        return report

    try:
        import pikepdf
    except ImportError:
        report["notes"].append("pikepdf not installed.")
        return report

    pdf = None
    try:
        open_kwargs = {}
        if password:
            open_kwargs["password"] = password

        try:
            pdf = pikepdf.open(input_path, **open_kwargs)
        except pikepdf.PasswordError:
            if password:
                try:
                    pdf = pikepdf.open(input_path)
                    report["notes"].append("Opened without password.")
                except pikepdf.PasswordError:
                    report["notes"].append("Cannot open: wrong password.")
                    return report
            else:
                report["notes"].append("Cannot open: requires password.")
                return report

        report["can_open"] = True
        report["is_encrypted"] = pdf.is_encrypted

        if pdf.is_encrypted:
            try:
                report["encryption_method"] = str(pdf.encryption)
            except Exception:
                report["encryption_method"] = "Unknown"

        # Skip pdf.allow to avoid crashes — inspection is secondary
        report["notes"].append("Permissions inspection skipped for stability.")

    except Exception as e:
        report["notes"].append(f"Error: {e}")
    finally:
        if pdf is not None:
            try:
                pdf.close()
            except Exception:
                pass

    return report