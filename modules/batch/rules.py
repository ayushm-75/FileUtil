"""
Batch rule definitions.
Rules describe what to do and on which files.
"""
from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass
class BatchRule:
    name: str
    description: str
    filter_ext: List[str]          # e.g. ['jpg','png']
    action: str                    # 'convert', 'rename', 'hash'
    action_params: dict = field(default_factory=dict)
    enabled: bool = True


# Built-in rule presets
BUILTIN_RULES = [
    BatchRule(
        name="Images to WebP",
        description="Convert all JPG/PNG to WebP format",
        filter_ext=["jpg","jpeg","png","bmp"],
        action="convert",
        action_params={"target_format": "webp"}
    ),
    BatchRule(
        name="WAV to MP3",
        description="Convert all WAV files to MP3",
        filter_ext=["wav"],
        action="convert",
        action_params={"target_format": "mp3"}
    ),
    BatchRule(
        name="Add Prefix",
        description="Rename files with a prefix",
        filter_ext=["*"],
        action="rename",
        action_params={"prefix": "NEW_", "suffix": ""}
    ),
    BatchRule(
        name="Hash All",
        description="Generate SHA256 hashes for all files",
        filter_ext=["*"],
        action="hash",
        action_params={}
    ),
    BatchRule(
        name="PDF to TXT",
        description="Extract text from all PDFs",
        filter_ext=["pdf"],
        action="convert",
        action_params={"target_format": "txt"}
    ),
]