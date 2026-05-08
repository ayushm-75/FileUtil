"""
Batch processing engine.
Applies rules to file lists.
"""
import os
import hashlib
from pathlib import Path
from typing import List, Callable
from .rules import BatchRule
from core.safety import SafetyManager
from utils.path_utils import unique_output_path


class BatchEngine:
    def __init__(self, safety: SafetyManager, progress_callback: Callable = None):
        self.safety = safety
        self.progress_cb = progress_callback or (lambda pct, msg: None)

    def run(self, files: List[str], rule: BatchRule, output_dir: str) -> dict:
        """Apply a rule to all files. Returns result summary."""
        filtered = self._filter_files(files, rule.filter_ext)
        results = {"success": [], "failed": [], "skipped": []}
        total = len(filtered)

        for i, filepath in enumerate(filtered):
            pct = int((i / total) * 100) if total > 0 else 100
            self.progress_cb(pct, f"Processing: {os.path.basename(filepath)}")
            try:
                self._apply_rule(filepath, rule, output_dir)
                results["success"].append(filepath)
            except Exception as e:
                results["failed"].append((filepath, str(e)))

        self.progress_cb(100, "Batch complete")
        return results

    def _filter_files(self, files: List[str], ext_filter: List[str]) -> List[str]:
        if ext_filter == ["*"]:
            return files
        return [
            f for f in files
            if Path(f).suffix.lstrip(".").lower() in ext_filter
        ]

    def _apply_rule(self, filepath: str, rule: BatchRule, out_dir: str):
        action = rule.action
        params = rule.action_params
        stem = Path(filepath).stem
        ext = Path(filepath).suffix.lstrip(".")

        if action == "convert":
            target = params.get("target_format", ext)
            out_path = unique_output_path(out_dir, stem, target)
            token, temp = self.safety.create_temp_output(target)
            self._convert(filepath, temp, ext, target)
            self.safety.approve(token, out_path)

        elif action == "rename":
            prefix = params.get("prefix", "")
            suffix = params.get("suffix", "")
            new_name = f"{prefix}{stem}{suffix}.{ext}"
            out_path = os.path.join(out_dir, new_name)
            import shutil
            shutil.copy2(filepath, out_path)

        elif action == "hash":
            sha = hashlib.sha256()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha.update(chunk)
            hash_file = os.path.join(out_dir, f"{stem}.sha256.txt")
            with open(hash_file, "w") as f:
                f.write(f"{sha.hexdigest()}  {os.path.basename(filepath)}\n")

    def _convert(self, inp: str, out: str, src_ext: str, tgt: str):
        if src_ext in ["png","jpg","jpeg","webp","bmp"] and tgt in ["png","jpg","jpeg","webp","bmp"]:
            from modules.converter.image_converter import convert_image
            convert_image(inp, out, tgt)
        elif src_ext in ["mp3","wav"] and tgt in ["mp3","wav"]:
            from modules.converter.audio_converter import convert_audio
            convert_audio(inp, out, tgt)
        elif src_ext == "pdf" and tgt == "txt":
            from modules.converter.document_converter import pdf_to_text
            pdf_to_text(inp, out)
        elif src_ext == "txt" and tgt == "pdf":
            from modules.converter.document_converter import text_to_pdf
            text_to_pdf(inp, out)
        else:
            raise ValueError(f"No converter: {src_ext} → {tgt}")