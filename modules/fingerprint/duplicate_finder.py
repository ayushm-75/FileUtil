"""
Duplicate and near-duplicate file finder.
Exact duplicates: SHA256 match.
Near-duplicates (images): perceptual hash distance < threshold.
"""
import os
from pathlib import Path
from collections import defaultdict
from .hasher import hash_file, perceptual_hash, phash_distance


def find_exact_duplicates(file_list: list) -> dict:
    """
    Group files by SHA256.
    Returns dict: {hash: [file1, file2, ...]} for duplicates.
    """
    hash_groups = defaultdict(list)
    for filepath in file_list:
        try:
            h = hash_file(filepath)["sha256"]
            hash_groups[h].append(filepath)
        except Exception:
            pass
    return {h: files for h, files in hash_groups.items() if len(files) > 1}


def find_near_duplicate_images(file_list: list, threshold: int = 10) -> list:
    """
    Find visually similar images using pHash distance.
    threshold: 0=identical, <10=near-duplicate, >10=different.
    Returns list of (file_a, file_b, distance) tuples.
    """
    image_exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff"}
    images = [f for f in file_list if Path(f).suffix.lower() in image_exts]

    hashes = {}
    for img_path in images:
        try:
            h = perceptual_hash(img_path)
            hashes[img_path] = h["phash"]
        except Exception:
            pass

    near_dups = []
    paths = list(hashes.keys())
    for i in range(len(paths)):
        for j in range(i + 1, len(paths)):
            try:
                dist = phash_distance(hashes[paths[i]], hashes[paths[j]])
                if dist <= threshold:
                    near_dups.append((paths[i], paths[j], dist))
            except Exception:
                pass

    return sorted(near_dups, key=lambda x: x[2])