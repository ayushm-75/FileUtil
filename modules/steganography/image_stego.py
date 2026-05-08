"""
Image Steganography using LSB (Least Significant Bit).

How it works:
  Each pixel's color channels have their LSB replaced with
  1 bit of the secret message. This causes imperceptible
  color change (1/256 per channel).

Capacity: (width * height * 3) / 8 bytes max.
          A 1000x1000 PNG can hide ~375 KB.

Supports:
  - Hide text
  - Hide any file (binary)
  - Multi-layer: embed inside already-stego image (reduces capacity)
"""
import numpy as np
from PIL import Image


# Delimiter to mark end of hidden data
_DELIMITER = b'\x00\xFF\x00\xFF\x00\xFF\x00\xFF'


def _to_bits(data: bytes) -> list:
    """Convert bytes to list of bits."""
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def _from_bits(bits: list) -> bytes:
    """Convert list of bits back to bytes."""
    result = bytearray()
    for i in range(0, len(bits) - 7, 8):
        byte = 0
        for j in range(8):
            byte = (byte << 1) | bits[i + j]
        result.append(byte)
    return bytes(result)


def hide_data(input_image: str, output_image: str, secret: bytes):
    """
    Hide bytes inside an image using LSB steganography.
    Output must be PNG (lossless). JPEG would destroy LSB data.
    """
    img = Image.open(input_image).convert("RGB")
    pixels = np.array(img, dtype=np.uint8)

    payload = secret + _DELIMITER
    bits = _to_bits(payload)

    capacity = pixels.size  # total channel values
    if len(bits) > capacity:
        raise ValueError(
            f"Data too large. Max capacity: {capacity // 8} bytes. "
            f"Data size: {len(payload)} bytes."
        )

    flat = pixels.flatten()
    for i, bit in enumerate(bits):
        flat[i] = (flat[i] & 0xFE) | bit

    result = flat.reshape(pixels.shape)
    out_img = Image.fromarray(result.astype(np.uint8))
    # Force PNG output (JPEG destroys LSB)
    if not output_image.lower().endswith(".png"):
        output_image = output_image.rsplit(".", 1)[0] + ".png"
    out_img.save(output_image, "PNG")
    return output_image


def extract_data(stego_image: str) -> bytes:
    """Extract hidden bytes from stego image."""
    img = Image.open(stego_image).convert("RGB")
    pixels = np.array(img, dtype=np.uint8)
    flat = pixels.flatten()

    bits = [int(flat[i]) & 1 for i in range(len(flat))]
    raw = _from_bits(bits)

    delim_pos = raw.find(_DELIMITER)
    if delim_pos == -1:
        raise ValueError("No hidden data found or data is corrupted.")

    return raw[:delim_pos]


def get_capacity(image_path: str) -> int:
    """Return max bytes that can be hidden in this image."""
    img = Image.open(image_path).convert("RGB")
    w, h = img.size
    return (w * h * 3) // 8 - len(_DELIMITER)