"""
Universal File Previewer Page.
- Renders text even if extension is wrong (e.g. .jpg that is actually text)
- Media metadata fully formatted from ffprobe JSON
- Hex always available
"""
import os
import json
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QTabWidget, QGroupBox, QLineEdit,
    QScrollArea, QTreeWidget, QTreeWidgetItem
)
from PySide6.QtGui import QPixmap, QFont, QColor
from PySide6.QtCore import Qt, QThread, Signal

from core.event_bus import EventBus
from modules.previewer.hex_viewer import generate_hex_dump
from utils.file_utils import get_extension, human_size


class MediaWorker(QThread):
    done  = Signal(dict)
    error = Signal(str)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def _find_ffprobe(self) -> str:
        """
        Find ffprobe in multiple locations.
        Works in both dev and frozen (PyInstaller) modes.
        """
        import sys
        import shutil

        # 1. Config path (dev mode)
        try:
            from config import FFPROBE_PATH
            if os.path.exists(FFPROBE_PATH):
                return FFPROBE_PATH
        except Exception:
            pass

        # 2. Frozen exe: look next to executable
        if getattr(sys, 'frozen', False):
            base = sys._MEIPASS
            candidate = os.path.join(base, "assets", "ffmpeg", "ffprobe.exe")
            if os.path.exists(candidate):
                return candidate

        # 3. System PATH
        found = shutil.which("ffprobe")
        if found:
            return found

        # 4. Common Windows locations
        for p in [
            r"C:\ffmpeg\bin\ffprobe.exe",
            r"C:\Program Files\ffmpeg\bin\ffprobe.exe",
        ]:
            if os.path.exists(p):
                return p

        return ""

    def run(self):
        ffprobe = self._find_ffprobe()
        if not ffprobe:
            self.error.emit(
                "ffprobe not found.\n"
                "Expected at: assets/ffmpeg/ffprobe.exe"
            )
            return

        try:
            import subprocess
            cmd = [
                ffprobe,
                "-v", "quiet",
                "-print_format", "json",
                "-show_streams",
                "-show_format",
                "-show_chapters",
                self.path
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=0x08000000  # CREATE_NO_WINDOW on Windows
            )
            stdout = result.stdout.strip()
            if result.returncode == 0 and stdout:
                import json
                data = json.loads(stdout)
                if not data.get("streams") and not data.get("format"):
                    self.error.emit(
                        f"ffprobe returned empty data for this file.\n"
                        f"stderr: {result.stderr[:300]}"
                    )
                else:
                    self.done.emit(data)
            else:
                stderr = result.stderr.strip()
                self.error.emit(
                    f"ffprobe failed (code {result.returncode}).\n"
                    f"{stderr[:500] if stderr else 'No error details.'}"
                )
        except subprocess.TimeoutExpired:
            self.error.emit("ffprobe timed out after 30 seconds.")
        except json.JSONDecodeError as e:
            self.error.emit(f"ffprobe output parse error: {e}")
        except Exception as e:
            self.error.emit(f"ffprobe error: {type(e).__name__}: {e}")


class PreviewerPage(QWidget):
    def __init__(self, event_bus: EventBus):
        super().__init__()
        self.event_bus = event_bus
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(8)

        title = QLabel("Universal File Previewer")
        title.setProperty("heading", True)
        layout.addWidget(title)

        # File input
        in_box = QGroupBox("File")
        in_layout = QHBoxLayout()
        self.src = QLineEdit()
        self.src.setPlaceholderText("Select any file to preview...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        preview_btn = QPushButton("Preview")
        preview_btn.setObjectName("primary")
        preview_btn.clicked.connect(self._do_preview)
        in_layout.addWidget(self.src)
        in_layout.addWidget(browse)
        in_layout.addWidget(preview_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        # Info bar
        self.info_label = QLabel("No file selected.")
        self.info_label.setStyleSheet("color:#888; font-size:11px; padding:2px;")
        layout.addWidget(self.info_label)

        # Tabs
        self.tabs = QTabWidget()

        # Tab 0: Text
        self.text_view = QTextEdit()
        self.text_view.setReadOnly(True)
        self.text_view.setFont(QFont("Consolas", 10))
        self.tabs.addTab(self.text_view, "Text / Content")

        # Tab 1: Image
        self.image_scroll = QScrollArea()
        self.image_label  = QLabel("No image loaded.")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(200, 200)
        self.image_scroll.setWidget(self.image_label)
        self.image_scroll.setWidgetResizable(True)
        self.tabs.addTab(self.image_scroll, "Image")

        # Tab 2: Hex
        self.hex_view = QTextEdit()
        self.hex_view.setReadOnly(True)
        self.hex_view.setFont(QFont("Consolas", 10))
        self.hex_view.setStyleSheet("background:#111; color:#00ff88;")
        self.tabs.addTab(self.hex_view, "Hex (first 4 KB)")

        # Tab 3: PDF
        self.pdf_view = QTextEdit()
        self.pdf_view.setReadOnly(True)
        self.tabs.addTab(self.pdf_view, "PDF Text")

        # Tab 4: Media Info (fully formatted tree)
        self.media_tree = QTreeWidget()
        self.media_tree.setHeaderLabels(["Property", "Value"])
        self.media_tree.setColumnWidth(0, 260)
        self.media_tree.setAlternatingRowColors(True)
        self.tabs.addTab(self.media_tree, "Media Info")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    # ── Browse / Preview ──────────────────────────────────────────────────────

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open File", "", "All Files (*)")
        if path:
            self.src.setText(path)
            self._do_preview()

    def _do_preview(self):
        path = self.src.text().strip()
        if not path or not os.path.exists(path):
            return

        ext  = get_extension(path)
        size = os.path.getsize(path)
        self.info_label.setText(
            f"  {os.path.basename(path)}    |    {human_size(size)}    |    .{ext}    |    {path}"
        )

        # Always load hex
        with open(path, "rb") as f:
            raw = f.read(4096)
        self.hex_view.setPlainText(generate_hex_dump(raw))

        # ── Smart routing ─────────────────────────────────────────────────────
        image_exts = {"png","jpg","jpeg","webp","bmp","gif","tiff","ico","heic"}
        text_exts  = {"txt","py","js","ts","html","css","json","xml","md","csv",
                      "log","ini","cfg","yaml","yml","toml","sh","bat","c","cpp",
                      "h","java","rb","go","rs","php","sql","r","m","swift"}
        audio_exts = {"mp3","wav","flac","ogg","aac","m4a","wma","opus","aiff"}
        video_exts = {"mp4","avi","mkv","mov","wmv","flv","webm","m4v","3gp","ts"}

        if ext in image_exts:
            # Try to load as image first
            loaded = self._preview_image(path)
            # ALSO try text (for misidentified files)
            self._try_text_fallback(path, raw, switch_tab=not loaded)

        elif ext in text_exts:
            self._preview_text(path)

        elif ext == "pdf":
            self._preview_pdf(path)
            self._preview_text(path, switch_tab=False)

        elif ext in audio_exts or ext in video_exts:
            # Show hex + media info
            self._load_media_info(path)

        else:
            # Unknown — try text, then hex
            self._try_text_fallback(path, raw, switch_tab=True)

        # Always try media info for audio/video
        if ext in audio_exts | video_exts:
            self._load_media_info(path)
        # Always attempt media info — ffprobe handles images/docs too
        # It gracefully returns empty for non-media files
        self._load_media_info(path)

    def _preview_image(self, path: str) -> bool:
        """Returns True if image loaded successfully."""
        px = QPixmap(path)
        if px.isNull():
            self.image_label.setText("Cannot render as image.")
            return False
        scaled = px.scaled(900, 700, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)
        self.image_label.adjustSize()
        self.tabs.setCurrentIndex(1)
        return True

    def _preview_text(self, path: str, switch_tab: bool = True):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(2_000_000)  # 2 MB limit
            self.text_view.setPlainText(content)
            if switch_tab:
                self.tabs.setCurrentIndex(0)
        except Exception as e:
            self.text_view.setPlainText(f"Cannot read as text: {e}")

    def _try_text_fallback(self, path: str, raw: bytes, switch_tab: bool = True):
        """
        Even if extension says image/binary, try to read as text.
        Useful for .jpg files that actually contain text data.
        """
        # Check if content looks like text (low non-printable byte ratio)
        non_printable = sum(1 for b in raw if b < 9 or (13 < b < 32))
        ratio = non_printable / max(len(raw), 1)

        if ratio < 0.15:
            # Mostly printable — render as text
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read(2_000_000)
                self.text_view.setPlainText(content)
                if switch_tab:
                    self.tabs.setCurrentIndex(0)
                self.event_bus.emit("log", {
                    "level": "info",
                    "msg": "File content appears to be text — shown in Text tab."
                })
            except Exception:
                pass
        else:
            self.text_view.setPlainText(
                "[Binary content detected]\n"
                "This file does not appear to contain readable text.\n"
                "See Hex tab for raw bytes."
            )
            if switch_tab:
                self.tabs.setCurrentIndex(2)

    def _preview_pdf(self, path: str):
        try:
            import fitz
            doc   = fitz.open(path)
            pages = []
            for i, page in enumerate(doc):
                text = page.get_text()
                pages.append(f"{'─'*60}\nPage {i+1}\n{'─'*60}\n{text}")
                if i >= 19:
                    pages.append("... (showing first 20 pages)")
                    break
            self.pdf_view.setPlainText("\n\n".join(pages))
            self.tabs.setCurrentIndex(3)
            doc.close()
        except Exception as e:
            self.pdf_view.setPlainText(f"Cannot render PDF: {e}")

    def _load_media_info(self, path: str):
        """Load media info via ffprobe in background thread."""
        self.media_tree.clear()
        loading_item = QTreeWidgetItem(self.media_tree, ["⏳ Loading...", "Running ffprobe"])
        self.tabs.setCurrentIndex(4)

        self.media_worker = MediaWorker(path)
        self.media_worker.done.connect(self._show_media_info)
        self.media_worker.error.connect(self._media_error)
        self.media_worker.start()

    def _show_media_info(self, data: dict):
        self.media_tree.clear()

        # ── Format section ────────────────────────────────────────────────────
        fmt = data.get("format", {})
        if fmt:
            fmt_parent = QTreeWidgetItem(self.media_tree, ["📦  Container / Format", ""])
            fmt_parent.setExpanded(True)

            field_map = {
                "filename":        "File Name",
                "format_name":     "Format",
                "format_long_name":"Format (Full)",
                "duration":        "Duration",
                "size":            "File Size",
                "bit_rate":        "Overall Bit Rate",
                "nb_streams":      "Stream Count",
                "nb_programs":     "Programs",
                "probe_score":     "Detection Score",
            }
            for key, label in field_map.items():
                val = fmt.get(key)
                if val is None:
                    continue
                display = str(val)
                if key == "duration":
                    try:
                        secs    = float(val)
                        h       = int(secs // 3600)
                        m       = int((secs % 3600) // 60)
                        s       = secs % 60
                        display = f"{h:02d}:{m:02d}:{s:06.3f}  ({secs:.3f} seconds)"
                    except Exception:
                        pass
                elif key == "bit_rate":
                    try:
                        bps     = int(val)
                        display = f"{bps:,} bps  ({bps//1000} kbps)"
                    except Exception:
                        pass
                elif key == "size":
                    try:
                        sz      = int(val)
                        display = f"{sz:,} bytes  ({sz/1024/1024:.2f} MB)"
                    except Exception:
                        pass
                QTreeWidgetItem(fmt_parent, [label, display])

            # Format tags
            tags = fmt.get("tags", {})
            if tags:
                tag_parent = QTreeWidgetItem(fmt_parent, ["🏷️  Embedded Tags", ""])
                tag_parent.setExpanded(True)
                for k, v in sorted(tags.items()):
                    item = QTreeWidgetItem(tag_parent, [k, str(v)])
                    if k.lower() in ["title","artist","album","genre","date","comment",
                                     "encoder","copyright","description"]:
                        item.setForeground(0, QColor("#007acc"))

        # ── Streams ───────────────────────────────────────────────────────────
        type_icons = {"video": "🎬", "audio": "🔊", "subtitle": "💬", "data": "📊"}

        for i, stream in enumerate(data.get("streams", [])):
            codec_type = stream.get("codec_type", "unknown")
            codec_name = stream.get("codec_name", "?")
            icon       = type_icons.get(codec_type, "📌")
            label      = f"{icon}  Stream #{i}: {codec_type.upper()} — {codec_name}"

            s_parent = QTreeWidgetItem(self.media_tree, [label, ""])
            s_parent.setExpanded(True)

            # Common fields
            common = [
                ("codec_name",       "Codec"),
                ("codec_long_name",  "Codec (Full Name)"),
                ("profile",          "Profile"),
                ("level",            "Level"),
                ("codec_tag_string", "Codec Tag"),
            ]
            # Video-specific
            video_fields = [
                ("width",            "Width (px)"),
                ("height",           "Height (px)"),
                ("coded_width",      "Coded Width"),
                ("coded_height",     "Coded Height"),
                ("r_frame_rate",     "Frame Rate"),
                ("avg_frame_rate",   "Avg Frame Rate"),
                ("pix_fmt",          "Pixel Format"),
                ("color_space",      "Color Space"),
                ("color_range",      "Color Range"),
                ("color_primaries",  "Color Primaries"),
                ("color_transfer",   "Color Transfer"),
                ("field_order",      "Field Order"),
                ("is_avc",           "Is AVC"),
                ("bits_per_raw_sample", "Bit Depth"),
                ("nb_frames",        "Frame Count"),
                ("display_aspect_ratio", "Aspect Ratio"),
                ("sample_aspect_ratio",  "Sample Aspect Ratio"),
            ]
            # Audio-specific
            audio_fields = [
                ("sample_rate",      "Sample Rate (Hz)"),
                ("channels",         "Channels"),
                ("channel_layout",   "Channel Layout"),
                ("bits_per_sample",  "Bits Per Sample"),
                ("sample_fmt",       "Sample Format"),
            ]
            # Both
            both = [
                ("bit_rate",         "Bit Rate"),
                ("duration",         "Duration"),
                ("duration_ts",      "Duration (ts)"),
                ("time_base",        "Time Base"),
                ("start_time",       "Start Time"),
                ("index",            "Stream Index"),
                ("disposition",      "Disposition"),
            ]

            all_fields = common
            if codec_type == "video":
                all_fields = common + video_fields + both
            elif codec_type == "audio":
                all_fields = common + audio_fields + both
            else:
                all_fields = common + both

            for key, disp in all_fields:
                val = stream.get(key)
                if val is None:
                    continue
                display = str(val)
                if key in ("r_frame_rate", "avg_frame_rate") and "/" in display:
                    try:
                        n, d   = display.split("/")
                        fps    = float(n) / float(d)
                        display = f"{fps:.3f} fps  ({display})"
                    except Exception:
                        pass
                elif key == "bit_rate":
                    try:
                        bps     = int(val)
                        display = f"{bps:,} bps  ({bps//1000} kbps)"
                    except Exception:
                        pass
                elif key == "duration":
                    try:
                        secs    = float(val)
                        display = f"{int(secs//60)}:{secs%60:06.3f}  ({secs:.3f}s)"
                    except Exception:
                        pass
                elif key == "sample_rate":
                    try:
                        hz      = int(val)
                        display = f"{hz:,} Hz  ({hz/1000:.1f} kHz)"
                    except Exception:
                        pass
                QTreeWidgetItem(s_parent, [disp, display])

            # Stream tags
            stags = stream.get("tags", {})
            if stags:
                t = QTreeWidgetItem(s_parent, ["🏷️  Stream Tags", ""])
                for k, v in stags.items():
                    QTreeWidgetItem(t, [k, str(v)])

        # ── Chapters ──────────────────────────────────────────────────────────
        chapters = data.get("chapters", [])
        if chapters:
            ch_parent = QTreeWidgetItem(self.media_tree, [f"📋  Chapters ({len(chapters)})", ""])
            ch_parent.setExpanded(True)
            for ch in chapters:
                title = ch.get("tags", {}).get("title", f"Chapter {ch.get('id','?')}")
                start = ch.get("start_time", "?")
                end   = ch.get("end_time", "?")
                try:
                    s = float(start)
                    e = float(end)
                    time_str = f"{int(s//60)}:{s%60:05.2f}  →  {int(e//60)}:{e%60:05.2f}"
                except Exception:
                    time_str = f"{start} → {end}"
                QTreeWidgetItem(ch_parent, [title, time_str])

        self.tabs.setCurrentIndex(4)
        self.event_bus.emit("log", {"level":"info","msg":"Media info loaded."})

    def _media_error(self, msg: str):
        self.media_tree.clear()
        err_item = QTreeWidgetItem(self.media_tree, ["❌ Error", ""])
        err_item.setForeground(0, QColor("#ff4444"))
        for line in msg.split("\n"):
            if line.strip():
                QTreeWidgetItem(err_item, ["", line])
        err_item.setExpanded(True)
        self.event_bus.emit("log", {"level": "error", "msg": f"Media info: {msg[:100]}"})