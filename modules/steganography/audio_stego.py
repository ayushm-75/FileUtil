"""
Audio Steganography using LSB on WAV samples.

Works on WAV files only (lossless).
MP3 compression destroys LSB data.

Capacity: (num_samples) / 8 bytes approximately.
"""
import wave
import numpy as np


_DELIMITER = b'\x00\xFF\x00\xFF\x00\xFF\x00\xFF'


def _to_bits(data: bytes) -> list:
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    return bits


def _from_bits(bits: list) -> bytes:
    result = bytearray()
    for i in range(0, len(bits) - 7, 8):
        byte = 0
        for j in range(8):
            byte = (byte << 1) | bits[i + j]
        result.append(byte)
    return bytes(result)


def hide_data_wav(input_wav: str, output_wav: str, secret: bytes):
    """Hide bytes inside a WAV file using LSB of audio samples."""
    with wave.open(input_wav, 'rb') as wav:
        params = wav.getparams()
        frames = wav.readframes(wav.getnframes())
        sampwidth = wav.getsampwidth()

    # Work with 16-bit samples
    if sampwidth != 2:
        raise ValueError("Only 16-bit WAV files supported for steganography.")

    samples = np.frombuffer(frames, dtype=np.int16).copy()
    payload = secret + _DELIMITER
    bits = _to_bits(payload)

    if len(bits) > len(samples):
        raise ValueError(
            f"Data too large. Capacity: {len(samples) // 8} bytes. "
            f"Data: {len(payload)} bytes."
        )

    for i, bit in enumerate(bits):
        samples[i] = (samples[i] & ~1) | bit

    with wave.open(output_wav, 'wb') as out:
        out.setparams(params)
        out.writeframes(samples.tobytes())


def extract_data_wav(stego_wav: str) -> bytes:
    """Extract hidden bytes from stego WAV file."""
    with wave.open(stego_wav, 'rb') as wav:
        frames = wav.readframes(wav.getnframes())

    samples = np.frombuffer(frames, dtype=np.int16)
    bits = [int(s) & 1 for s in samples]
    raw = _from_bits(bits)

    delim_pos = raw.find(_DELIMITER)
    if delim_pos == -1:
        raise ValueError("No hidden data found in WAV file.")

    return raw[:delim_pos]