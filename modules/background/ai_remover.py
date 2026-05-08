"""
AI Background Remover — improved error reporting.
"""
import os
import sys
from pathlib import Path


def _load_env():
    """Load .env file."""
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).parent.parent.parent / ".env"
        load_dotenv(env_path)
    except Exception:
        pass


def remove_background_ai_local(
    input_path: str,
    output_path: str,
    model: str = "u2net",
) -> dict:
    """
    Remove background using rembg (U2Net AI model).
    """
    result = {
        "success": False,
        "method":  "rembg (local AI — U2Net)",
        "model":   model,
        "notes":   [],
        "warnings": [],
    }

    # ── Validate input ────────────────────────────────────────────────────────
    if not os.path.exists(input_path):
        result["warnings"].append(f"Input file not found: {input_path}")
        return result

    # ── Ensure output directory exists ────────────────────────────────────────
    out_dir = os.path.dirname(output_path)
    if out_dir:
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as e:
            result["warnings"].append(f"Cannot create output directory: {e}")
            return result

    # ── Coerce output to .png ─────────────────────────────────────────────────
    if not output_path.lower().endswith(".png"):
        output_path = os.path.splitext(output_path)[0] + ".png"
    result["output"] = output_path

    # ── Import rembg with detailed error reporting ─────────────────────────────
    try:
        # Log Python environment for debugging
        result["notes"].append(f"Python: {sys.executable}")
        result["notes"].append(f"Venv: {os.environ.get('VIRTUAL_ENV', 'Not set')}")
        
        from rembg import remove, new_session
        from PIL import Image
        
        # Try to get version to confirm import worked
        try:
            import rembg
            result["notes"].append(f"rembg version: {rembg.__version__}")
        except Exception:
            pass

    except ImportError as e:
        # This catches missing rembg OR broken dependencies
        result["warnings"].append(
            f"❌ Failed to import rembg: {type(e).__name__}: {e}\n\n"
            f"🔍 Debug Info:\n"
            f"  Python: {sys.executable}\n"
            f"  Venv: {os.environ.get('VIRTUAL_ENV', 'Not set')}\n\n"
            f"💡 Solutions:\n"
            f"  1. Ensure the app is running in your venv.\n"
            f"  2. Run: pip install --upgrade rembg onnxruntime\n"
            f"  3. If using PyInstaller, ensure rembg is included."
        )
        return result

    except Exception as e:
        # Catch other import-time failures (e.g., DLL errors)
        result["warnings"].append(
            f"❌ rembg import failed: {type(e).__name__}: {e}\n\n"
            f"🔍 This may be a dependency issue (onnxruntime, numpy, etc.)\n"
            f"💡 Try: pip install --force-reinstall rembg onnxruntime"
        )
        return result

    # ── Run rembg ──────────────────────────────────────────────────────────────
    try:
        result["notes"].append(f"Loading model '{model}'…")
        session = new_session(model)

        result["notes"].append(f"Reading input: {input_path}")
        with open(input_path, "rb") as f:
            input_data = f.read()

        result["notes"].append("Running inference…")
        output_data = remove(input_data, session=session)

        if not output_data:
            result["warnings"].append("rembg returned empty output.")
            return result

        result["notes"].append(f"Writing output: {output_path}")
        with open(output_path, "wb") as f:
            f.write(output_data)
            f.flush()
            os.fsync(f.fileno())

        # ── Verify output ──────────────────────────────────────────────────────
        if not os.path.exists(output_path):
            result["warnings"].append(f"Output file not found after write: {output_path}")
            return result

        file_size = os.path.getsize(output_path)
        if file_size == 0:
            result["warnings"].append("Output file is 0 bytes.")
            return result

        result["success"] = True
        result["notes"].append(f"✅ Saved {file_size:,} bytes → {output_path}")

    except Exception as e:
        result["warnings"].append(f"❌ rembg error: {type(e).__name__}: {e}")

    return result


def remove_background_ai_api(
    input_path: str,
    output_path: str,
) -> dict:
    """
    Remove background using Remove.bg API.
    """
    _load_env()
    result = {
        "success":  False,
        "method":   "Remove.bg API",
        "output":   None,
        "notes":    [],
        "warnings": [],
    }

    if not output_path.lower().endswith(".png"):
        output_path = os.path.splitext(output_path)[0] + ".png"
    result["output"] = output_path

    api_key = os.environ.get("REMOVEBG_API_KEY", "").strip()
    if not api_key:
        result["warnings"].append(
            "No REMOVEBG_API_KEY found in .env file.\n"
            "Get a free key at https://www.remove.bg/api\n"
            "Add to .env: REMOVEBG_API_KEY=your_key"
        )
        return result

    if not os.path.exists(input_path):
        result["warnings"].append(f"Input file not found: {input_path}")
        return result

    out_dir = os.path.dirname(output_path)
    if out_dir:
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as e:
            result["warnings"].append(f"Cannot create output directory: {e}")
            return result

    try:
        import urllib.request

        with open(input_path, "rb") as f:
            image_data = f.read()

        boundary = "----FormBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="size"\r\n\r\nauto\r\n'
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image_file"; filename="image.png"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode() + image_data + f"\r\n--{boundary}--\r\n".encode()

        req = urllib.request.Request(
            "https://api.remove.bg/v1.0/removebg",
            data=body,
            headers={
                "X-Api-Key": api_key,
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            }
        )

        with urllib.request.urlopen(req, timeout=60) as resp:
            if resp.status == 200:
                png_data = resp.read()
                with open(output_path, "wb") as f:
                    f.write(png_data)
                    f.flush()
                    os.fsync(f.fileno())

                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    result["success"] = True
                    result["notes"].append(f"✅ Saved {os.path.getsize(output_path):,} bytes → {output_path}")
                else:
                    result["warnings"].append("API write failed — file missing or empty.")
            else:
                body_text = resp.read().decode(errors="replace")
                result["warnings"].append(f"API returned HTTP {resp.status}:\n{body_text[:400]}")

    except Exception as e:
        result["warnings"].append(f"API request failed: {type(e).__name__}: {e}")

    return result


def get_available_models() -> list:
    return [
        ("u2net",             "U2Net — General purpose (recommended)"),
        ("u2netp",            "U2Net-P — Faster, smaller, less accurate"),
        ("u2net_human_seg",   "U2Net Human — Optimised for portraits"),
        ("isnet-general-use", "ISNet — Newer, often most accurate"),
    ]