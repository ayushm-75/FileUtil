"""
Video conversion using bundled ffmpeg subprocess.
Supports: MP4, AVI.

NOTE: No GPU acceleration in bundled build.
      Large files will take significant time.
      This is a CPU-based transcode.
"""
import subprocess
from config import FFMPEG_PATH


def convert_video(input_path: str, output_path: str, target_format: str):
    """
    Convert video to target format.
    target_format: 'mp4' | 'avi'
    """
    fmt = target_format.lower()

    if fmt == "mp4":
        vcodec = "libx264"
        acodec = "aac"
    elif fmt == "avi":
        vcodec = "libxvid"
        acodec = "libmp3lame"
    else:
        raise ValueError(f"Unsupported video format: {fmt}")

    cmd = [
        FFMPEG_PATH,
        "-i", input_path,
        "-c:v", vcodec,
        "-c:a", acodec,
        "-y",          # overwrite output
        "-loglevel", "error",
        output_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg error:\n{result.stderr}"
        )