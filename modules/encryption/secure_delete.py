"""
Secure file deletion.

True cryptographic erasure on SSDs/NVMe is not reliably
achievable in userspace on Windows — the OS and drive firmware
control physical writes and wear leveling.

What we DO:
  1. Overwrite with random bytes (3 passes)
  2. Overwrite with zeros
  3. Delete the file

This is effective against casual recovery on HDDs.
On SSDs/NVMe: overwriting helps but is not guaranteed due
to wear leveling. We clearly communicate this limitation.

For guaranteed erasure on SSD: use BitLocker + delete.
"""
import os


def secure_delete(filepath: str, passes: int = 3) -> dict:
    """
    Overwrite file contents then delete.
    Returns result dict with notes on limitations.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    size = os.path.getsize(filepath)
    if size == 0:
        os.remove(filepath)
        return {"deleted": True, "passes": 0, "size": 0, "note": "Empty file deleted."}

    try:
        with open(filepath, "r+b") as f:
            for _ in range(passes):
                f.seek(0)
                f.write(os.urandom(size))
                f.flush()
                os.fsync(f.fileno())

            # Final zeros pass
            f.seek(0)
            f.write(b'\x00' * size)
            f.flush()
            os.fsync(f.fileno())

        os.remove(filepath)

        return {
            "deleted": True,
            "passes": passes + 1,
            "size": size,
            "note": (
                "Overwritten and deleted. "
                "⚠️  On SSDs/NVMe: physical erasure is NOT guaranteed "
                "due to wear leveling. Use full-disk encryption for "
                "guaranteed protection."
            )
        }
    except Exception as e:
        raise RuntimeError(f"Secure delete failed: {e}")