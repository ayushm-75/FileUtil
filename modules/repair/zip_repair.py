"""
ZIP file repair.

What we can do:
  - Extract valid files from partially corrupted ZIPs
  - Handle ZIPs with damaged end-of-central-directory
  - Use zipfile's built-in recovery

What we CANNOT do:
  - Recover files whose compressed data itself is corrupted
  - Handle encrypted ZIPs without the password
  - Repair ZIP64 with damaged local file headers
"""
import os
import zipfile
import shutil
from pathlib import Path


def repair_zip(input_path: str, output_dir: str) -> dict:
    """
    Attempt ZIP recovery.
    Extracts whatever is recoverable into output_dir.
    Returns result dict.
    """
    result = {
        "success":         False,
        "recovered_files": [],
        "failed_files":    [],
        "notes":           [],
        "warnings":        [],
    }

    os.makedirs(output_dir, exist_ok=True)

    # ── Pass 1: standard extraction ───────────────────────────────────────────
    try:
        with zipfile.ZipFile(input_path, "r") as z:
            names = z.namelist()
            result["notes"].append(f"ZIP opened normally. Contains {len(names)} entries.")
            for name in names:
                try:
                    z.extract(name, output_dir)
                    result["recovered_files"].append(name)
                except Exception as e:
                    result["failed_files"].append((name, str(e)))
                    result["warnings"].append(f"Could not extract '{name}': {e}")
        result["success"] = len(result["recovered_files"]) > 0
        return result
    except zipfile.BadZipFile:
        result["notes"].append("Standard ZIP open failed. Attempting manual recovery...")

    # ── Pass 2: scan for local file headers manually ───────────────────────────
    try:
        with open(input_path, "rb") as f:
            data = f.read()

        recovered = 0
        pos = 0
        while True:
            sig_pos = data.find(b'PK\x03\x04', pos)
            if sig_pos == -1:
                break

            try:
                # Parse local file header
                # Offset 26: filename length, 28: extra length
                fname_len = int.from_bytes(data[sig_pos+26:sig_pos+28], "little")
                extra_len = int.from_bytes(data[sig_pos+28:sig_pos+30], "little")
                fname_raw = data[sig_pos+30:sig_pos+30+fname_len]
                fname     = fname_raw.decode("utf-8", errors="replace")

                compress  = int.from_bytes(data[sig_pos+8:sig_pos+10], "little")
                comp_size = int.from_bytes(data[sig_pos+18:sig_pos+22], "little")
                data_start= sig_pos + 30 + fname_len + extra_len
                comp_data = data[data_start:data_start+comp_size]

                # Decompress
                if compress == 0:   # Stored
                    raw = comp_data
                elif compress == 8: # Deflated
                    import zlib
                    raw = zlib.decompress(comp_data, -15)
                else:
                    pos = sig_pos + 4
                    continue

                # Save recovered file
                safe_name = fname.replace("/", os.sep).replace("..", "_")
                out_path  = os.path.join(output_dir, safe_name)
                os.makedirs(os.path.dirname(out_path) or output_dir, exist_ok=True)
                with open(out_path, "wb") as f:
                    f.write(raw)
                result["recovered_files"].append(fname)
                recovered += 1

            except Exception as e:
                result["warnings"].append(f"Could not parse entry at offset {sig_pos}: {e}")

            pos = sig_pos + 4

        result["success"] = recovered > 0
        if recovered > 0:
            result["notes"].append(
                f"Manual recovery: extracted {recovered} file(s) by scanning local headers."
            )
        else:
            result["notes"].append(
                "No recoverable files found. ZIP data may be too corrupted."
            )

    except Exception as e:
        result["warnings"].append(f"Manual recovery failed: {e}")

    return result