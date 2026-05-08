"""
File hashing: MD5, SHA1, SHA256, SHA512.
Perceptual hashing for images (pHash, dHash, aHash).
"""
import hashlib
import imagehash
from PIL import Image


def hash_file(filepath: str) -> dict:
    """Compute all cryptographic hashes for a file."""
    md5    = hashlib.md5()
    sha1   = hashlib.sha1()
    sha256 = hashlib.sha256()
    sha512 = hashlib.sha512()

    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
            sha512.update(chunk)

    return {
        "md5":    md5.hexdigest(),
        "sha1":   sha1.hexdigest(),
        "sha256": sha256.hexdigest(),
        "sha512": sha512.hexdigest(),
    }


def perceptual_hash(image_path: str) -> dict:
    """
    Compute perceptual hashes for an image.
    These detect near-duplicate images even with minor edits.
    """
    img = Image.open(image_path).convert("RGB")
    return {
        "phash": str(imagehash.phash(img)),
        "dhash": str(imagehash.dhash(img)),
        "ahash": str(imagehash.average_hash(img)),
        "whash": str(imagehash.whash(img)),
    }


def phash_distance(hash1: str, hash2: str) -> int:
    """
    Hamming distance between two pHash strings.
    0 = identical, <10 = near-duplicate, >10 = different.
    """
    h1 = imagehash.hex_to_hash(hash1)
    h2 = imagehash.hex_to_hash(hash2)
    return h1 - h2