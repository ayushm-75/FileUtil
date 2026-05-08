"""
Invisible watermarking using LSB steganography.
Embeds a short text watermark into an image.
Watermark is retrievable but invisible to the eye.
"""
from modules.steganography.image_stego import hide_data, extract_data


_WM_PREFIX = b"WM:"


def embed_watermark(input_image: str, output_image: str, watermark_text: str) -> str:
    """Embed watermark text into an image invisibly."""
    payload = _WM_PREFIX + watermark_text.encode("utf-8")
    return hide_data(input_image, output_image, payload)


def extract_watermark(image_path: str) -> str | None:
    """Extract watermark text from an image. Returns None if not found."""
    try:
        data = extract_data(image_path)
        if data.startswith(_WM_PREFIX):
            return data[len(_WM_PREFIX):].decode("utf-8", errors="replace")
        return None
    except Exception:
        return None