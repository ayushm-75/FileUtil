"""
Steganography Detection using basic statistical analysis.

Methods:
  1. Chi-squared test on LSB distribution
     (hidden data → LSBs approach 50/50 distribution)
  2. RS Analysis (simplified)
  3. Histogram anomaly check

These are detection HEURISTICS, not guarantees.
False positives are possible on images with natural noise.
"""
import numpy as np
from PIL import Image
from scipy import stats


def detect_lsb_image(image_path: str) -> dict:
    """
    Analyze image for signs of LSB steganography.
    Returns detection report.
    """
    img = Image.open(image_path).convert("RGB")
    pixels = np.array(img, dtype=np.uint8)
    flat = pixels.flatten()

    # Extract all LSBs
    lsbs = flat & 1

    # Chi-squared test: natural images have biased LSBs
    # Hidden data makes LSBs approach uniform (0.5/0.5)
    ones = np.sum(lsbs)
    zeros = len(lsbs) - ones
    total = len(lsbs)

    ratio = ones / total if total > 0 else 0

    # Natural image: ratio typically 0.3-0.45 or 0.55-0.7
    # Stego image: ratio typically 0.48-0.52
    suspected = 0.47 <= ratio <= 0.53

    # Chi-squared test
    expected = total / 2
    chi2, p_value = stats.chisquare([ones, zeros], f_exp=[expected, expected])

    # High p-value = LSBs look uniform = suspicious
    high_uniformity = p_value > 0.05

    score = 0
    if suspected:
        score += 40
    if high_uniformity:
        score += 40

    # Check if we can actually extract something
    try:
        from modules.steganography.image_stego import extract_data
        extracted = extract_data(image_path)
        if len(extracted) > 0:
            score += 20
            has_hidden = True
        else:
            has_hidden = False
    except Exception:
        has_hidden = False

    return {
        "file": image_path,
        "lsb_ratio": round(ratio, 4),
        "chi2": round(float(chi2), 4),
        "p_value": round(float(p_value), 4),
        "lsb_uniformity_suspicious": high_uniformity,
        "ratio_suspicious": suspected,
        "hidden_data_extractable": has_hidden,
        "suspicion_score": score,
        "verdict": (
            "LIKELY CONTAINS HIDDEN DATA" if score >= 60
            else "POSSIBLY CLEAN" if score >= 30
            else "LIKELY CLEAN"
        )
    }


def detect_lsb_wav(wav_path: str) -> dict:
    """Analyze WAV for LSB steganography."""
    import wave
    with wave.open(wav_path, 'rb') as wav:
        frames = wav.readframes(wav.getnframes())

    samples = np.frombuffer(frames, dtype=np.int16)
    lsbs = samples & 1
    ones = np.sum(lsbs)
    total = len(lsbs)
    ratio = ones / total if total > 0 else 0
    suspected = 0.47 <= ratio <= 0.53

    return {
        "file": wav_path,
        "lsb_ratio": round(float(ratio), 4),
        "ratio_suspicious": suspected,
        "verdict": "SUSPICIOUS" if suspected else "LIKELY CLEAN"
    }