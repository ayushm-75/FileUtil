"""
Audio conversion using pydub (ffmpeg backend).
Supports: MP3, WAV.
"""
import os
from pydub import AudioSegment
from config import FFMPEG_PATH


def convert_audio(input_path: str, output_path: str, target_format: str):
    """
    Convert audio file to target format.
    target_format: 'mp3' | 'wav'
    """
    # Point pydub at our bundled ffmpeg
    AudioSegment.converter = FFMPEG_PATH

    fmt = target_format.lower()
    audio = AudioSegment.from_file(input_path)

    export_kwargs = {}
    if fmt == "mp3":
        export_kwargs["bitrate"] = "192k"
        export_kwargs["parameters"] = ["-q:a", "0"]

    audio.export(output_path, format=fmt, **export_kwargs)