"""
Smart File Analyzer Page.
Full EXIF, GPS, camera data, motion photo, media streams.
"""
import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QTextEdit, QGroupBox, QTabWidget, QLineEdit,
    QTreeWidget, QTreeWidgetItem, QMessageBox, QSplitter,
    QScrollArea
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor, QFont

from core.event_bus import EventBus
from modules.analyzer.file_analyzer import analyze_file, extract_motion_video
from modules.analyzer.anomaly_detector import detect_anomalies
from ui.components.progress_bar import ProgressWidget


class AnalyzeWorker(QThread):
    done  = Signal(dict, list)
    error = Signal(str)

    def __init__(self, path):
        super().__init__()
        self.path = path

    def run(self):
        try:
            analysis  = analyze_file(self.path)
            anomalies = detect_anomalies(self.path, analysis)
            self.done.emit(analysis, anomalies)
        except Exception as e:
            self.error.emit(str(e))


class AnalyzerPage(QWidget):
    def __init__(self, event_bus: EventBus):
        super().__init__()
        self.event_bus  = event_bus
        self._analysis  = {}
        self._filepath  = ""
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(8)

        title = QLabel("Smart File Analyzer")
        title.setProperty("heading", True)
        layout.addWidget(title)

        # ── File input row ────────────────────────────────────────────────────
        in_box = QGroupBox("File to Analyze")
        in_layout = QHBoxLayout()
        self.src = QLineEdit()
        self.src.setPlaceholderText("Select any file...")
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse)
        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.setObjectName("primary")
        self.analyze_btn.clicked.connect(self._do_analyze)
        in_layout.addWidget(self.src)
        in_layout.addWidget(browse)
        in_layout.addWidget(self.analyze_btn)
        in_box.setLayout(in_layout)
        layout.addWidget(in_box)

        self.progress = ProgressWidget()
        layout.addWidget(self.progress)

        # ── Results tabs ──────────────────────────────────────────────────────
        self.tabs = QTabWidget()

        # Tab 0: General
        self.tree_general = self._make_tree()
        self.tabs.addTab(self._wrap(self.tree_general), "General")

        # Tab 1: EXIF / Camera
        self.tree_exif = self._make_tree()
        self.tabs.addTab(self._wrap(self.tree_exif), "EXIF / Camera")

        # Tab 2: GPS / Location
        self.tree_gps = self._make_tree()
        self.tabs.addTab(self._wrap(self.tree_gps), "GPS / Location")

        # Tab 3: Media Streams
        self.tree_media = self._make_tree()
        self.tabs.addTab(self._wrap(self.tree_media), "Media Streams")

        # Tab 4: Motion Photo
        self.motion_view = QWidget()
        self.tabs.addTab(self.motion_view, "Motion Photo")
        self._build_motion_tab()

        # Tab 5: PDF
        self.tree_pdf = self._make_tree()
        self.tabs.addTab(self._wrap(self.tree_pdf), "PDF Meta")

        # Tab 6: Anomalies
        self.anomaly_view = QTextEdit()
        self.anomaly_view.setReadOnly(True)
        self.anomaly_view.setFont(QFont("Consolas", 10))
        self.tabs.addTab(self.anomaly_view, "Anomalies")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def _make_tree(self) -> QTreeWidget:
        t = QTreeWidget()
        t.setHeaderLabels(["Property", "Value"])
        t.setColumnWidth(0, 280)
        t.setAlternatingRowColors(True)
        t.setWordWrap(True)
        return t

    def _wrap(self, widget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidget(widget)
        sc.setWidgetResizable(True)
        return sc

    def _build_motion_tab(self):
        layout = QVBoxLayout()
        self.motion_status = QLabel("No motion photo data yet.")
        self.motion_status.setWordWrap(True)
        self.motion_status.setStyleSheet("color:#ffcc00; font-size:13px; padding:8px;")

        self.extract_motion_btn = QPushButton("Extract Embedded Video")
        self.extract_motion_btn.setObjectName("primary")
        self.extract_motion_btn.setEnabled(False)
        self.extract_motion_btn.clicked.connect(self._extract_motion)

        self.motion_info = QTextEdit()
        self.motion_info.setReadOnly(True)

        layout.addWidget(self.motion_status)
        layout.addWidget(self.extract_motion_btn)
        layout.addWidget(self.motion_info)
        self.motion_view.setLayout(layout)

    # ── Browse / Analyze ──────────────────────────────────────────────────────

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File", "", "All Files (*)")
        if path:
            self.src.setText(path)

    def _do_analyze(self):
        path = self.src.text().strip()
        if not path or not os.path.exists(path):
            QMessageBox.warning(self, "Error", "Select a valid file.")
            return

        self._filepath = path
        self.progress.set_indeterminate("Analyzing...")
        self.analyze_btn.setEnabled(False)
        self._clear_all()

        self.worker = AnalyzeWorker(path)
        self.worker.done.connect(self._show_results)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _clear_all(self):
        for tree in [self.tree_general, self.tree_exif, self.tree_gps,
                     self.tree_media, self.tree_pdf]:
            tree.clear()
        self.anomaly_view.clear()
        self.motion_info.clear()
        self.motion_status.setText("Analyzing...")
        self.extract_motion_btn.setEnabled(False)

    # ── Display results ───────────────────────────────────────────────────────

    def _show_results(self, analysis: dict, anomalies: list):
        self.progress.set_progress(100, "Done")
        self.analyze_btn.setEnabled(True)
        self._analysis = analysis

        # ── Tab 0: General ────────────────────────────────────────────────────
        general_keys = [
            ("File", [
                ("Filename",    "filename"),
                ("Full Path",   "path"),
                ("Size",        "size_human"),
                ("Size (bytes)","size_bytes"),
                ("Modified",    "modified"),
                ("Created",     "created"),
            ]),
            ("Type Detection", [
                ("Extension",       "extension"),
                ("Real MIME",       "real_mime"),
                ("Magic Desc",      "magic_desc"),
                ("Magic Name",      "magic_name"),
                ("Ext Mismatch",    "extension_mismatch"),
            ]),
            ("Integrity", [
                ("MD5",    "md5"),
                ("SHA256", "sha256"),
                ("Entropy","entropy"),
                ("High Entropy (encrypted?)", "high_entropy"),
            ]),
            ("Raw Header", [
                ("First 32 bytes (hex)", "header_hex"),
            ]),
        ]
        for section, pairs in general_keys:
            parent = QTreeWidgetItem(self.tree_general, [section, ""])
            parent.setExpanded(True)
            for label, key in pairs:
                val = analysis.get(key, "N/A")
                child = QTreeWidgetItem(parent, [label, str(val)])
                if key == "extension_mismatch" and val:
                    child.setForeground(1, QColor("#ff4444"))
                if key == "high_entropy" and val:
                    child.setForeground(1, QColor("#ffcc00"))

        # ── Tab 1: EXIF ───────────────────────────────────────────────────────
        exif = analysis.get("__exif__", {})
        if exif:
            # Group into meaningful categories
            cam_keys   = ["Make","Model","LensModel","LensMake","Software","image_format",
                          "image_width","image_height","image_mode"]
            shoot_keys = ["aperture","shutter_speed","iso","focal_length_mm",
                          "focal_length_35mm_equiv","flash","white_balance","metering_mode",
                          "exposure_mode","exposure_program","exposure_bias_ev",
                          "brightness_ev","digital_zoom","scene_type","orientation",
                          "color_space","light_source","contrast","saturation",
                          "sharpness","subject_distance"]
            time_keys  = ["DateTime","DateTimeOriginal","DateTimeDigitized",
                          "OffsetTime","OffsetTimeOriginal"]

            self._populate_exif_section("Camera / Device", cam_keys,   exif)
            self._populate_exif_section("Shooting Settings", shoot_keys, exif)
            self._populate_exif_section("Date & Time",      time_keys,  exif)

            # Everything else
            shown = set(cam_keys + shoot_keys + time_keys + ["__gps__"])
            other_parent = QTreeWidgetItem(self.tree_exif, ["Other EXIF Tags", ""])
            other_parent.setExpanded(False)
            for k, v in exif.items():
                if k not in shown and not k.startswith("png_") and not k.startswith("meta_") and k != "__gps__":
                    QTreeWidgetItem(other_parent, [k, str(v)])

            # PNG / other meta
            png_parent = QTreeWidgetItem(self.tree_exif, ["Embedded Metadata", ""])
            for k, v in exif.items():
                if k.startswith("png_") or k.startswith("meta_"):
                    QTreeWidgetItem(png_parent, [k.replace("png_","").replace("meta_",""), str(v)])

        else:
            QTreeWidgetItem(self.tree_exif, ["No EXIF data found", ""])

        # ── Tab 2: GPS ────────────────────────────────────────────────────────
        gps = exif.get("__gps__", {}) if exif else {}
        if gps:
            for k, v in gps.items():
                item = QTreeWidgetItem(self.tree_gps, [k, str(v)])
                if k == "google_maps_link":
                    item.setForeground(1, QColor("#007acc"))
                    item.setToolTip(1, "Copy this URL into your browser")
        else:
            QTreeWidgetItem(self.tree_gps, ["No GPS data found", ""])

        # ── Tab 3: Media Streams ──────────────────────────────────────────────
        media = analysis.get("__media__", {})
        if media:
            self._populate_media_tree(media)
        else:
            QTreeWidgetItem(self.tree_media, ["No media stream data", ""])

        # ── Tab 4: Motion Photo ───────────────────────────────────────────────
        motion = analysis.get("__motion__", {})
        if motion and motion.get("is_motion_photo"):
            self.motion_status.setText(f"✅ {motion.get('type','Motion Photo Detected')}")
            self.motion_status.setStyleSheet("color:#4ec94e; font-size:13px; padding:8px;")
            self.extract_motion_btn.setEnabled(motion.get("frames_extractable", False))
            info_lines = [f"{k}: {v}" for k, v in motion.items() if k not in ["is_motion_photo","type"]]
            self.motion_info.setPlainText("\n".join(info_lines))
        else:
            self.motion_status.setText("❌ Not a motion/live photo")
            self.motion_status.setStyleSheet("color:#888; font-size:13px; padding:8px;")
            if motion.get("note"):
                self.motion_info.setPlainText(motion["note"])

        # ── Tab 5: PDF ────────────────────────────────────────────────────────
        pdf_meta = analysis.get("__pdf__", {})
        if pdf_meta:
            for k, v in pdf_meta.items():
                QTreeWidgetItem(self.tree_pdf, [k, str(v)])
        else:
            QTreeWidgetItem(self.tree_pdf, ["No PDF metadata", ""])

        # ── Tab 6: Anomalies ──────────────────────────────────────────────────
        if anomalies:
            self.anomaly_view.setStyleSheet("background:#2a0000; color:#ff4444;")
            self.anomaly_view.setText("\n\n".join(anomalies))
        else:
            self.anomaly_view.setStyleSheet("background:#002a00; color:#4ec94e;")
            self.anomaly_view.setText("✅ No anomalies detected.")

        self.event_bus.emit("log", {
            "level": "success",
            "msg": f"Analysis complete: {analysis.get('filename','')}"
        })

        # Switch to EXIF tab if image
        if analysis.get("__exif__"):
            self.tabs.setCurrentIndex(1)

    def _populate_exif_section(self, name: str, keys: list, exif: dict):
        parent = QTreeWidgetItem(self.tree_exif, [name, ""])
        parent.setExpanded(True)
        found_any = False
        for key in keys:
            val = exif.get(key)
            if val is not None:
                QTreeWidgetItem(parent, [key, str(val)])
                found_any = True
        if not found_any:
            QTreeWidgetItem(parent, ["(no data)", ""])

    def _populate_media_tree(self, media: dict):
        """Populate media tree from ffprobe JSON output."""
        fmt = media.get("format", {})
        if fmt:
            parent = QTreeWidgetItem(self.tree_media, ["Format / Container", ""])
            parent.setExpanded(True)
            important = ["filename","format_name","format_long_name","duration",
                         "size","bit_rate","nb_streams","nb_programs"]
            for k in important:
                v = fmt.get(k)
                if v:
                    label = k.replace("_"," ").title()
                    display = v
                    if k == "duration":
                        try:
                            secs = float(v)
                            display = f"{int(secs//3600):02d}:{int((secs%3600)//60):02d}:{secs%60:.2f}"
                        except Exception:
                            pass
                    elif k == "bit_rate":
                        try:
                            display = f"{int(v)//1000} kbps"
                        except Exception:
                            pass
                    elif k == "size":
                        try:
                            sz = int(v)
                            display = f"{sz:,} bytes ({sz/1024/1024:.1f} MB)"
                        except Exception:
                            pass
                    QTreeWidgetItem(parent, [label, str(display)])

            # Format tags
            tags = fmt.get("tags", {})
            if tags:
                tag_parent = QTreeWidgetItem(self.tree_media, ["Embedded Tags", ""])
                tag_parent.setExpanded(True)
                for k, v in tags.items():
                    QTreeWidgetItem(tag_parent, [k, str(v)])

        # Streams
        for i, stream in enumerate(media.get("streams", [])):
            codec_type = stream.get("codec_type", "unknown").upper()
            codec_name = stream.get("codec_name", "")
            label = f"Stream #{i}: {codec_type} ({codec_name})"
            parent = QTreeWidgetItem(self.tree_media, [label, ""])
            parent.setExpanded(True)

            fields = [
                ("codec_name","Codec"), ("codec_long_name","Codec Full Name"),
                ("profile","Profile"), ("level","Level"),
                ("width","Width"), ("height","Height"),
                ("r_frame_rate","Frame Rate"), ("avg_frame_rate","Avg Frame Rate"),
                ("sample_rate","Sample Rate"), ("channels","Channels"),
                ("channel_layout","Channel Layout"),
                ("bits_per_sample","Bit Depth"),
                ("bit_rate","Bit Rate"), ("duration","Duration"),
                ("nb_frames","Frame Count"), ("pix_fmt","Pixel Format"),
                ("color_space","Color Space"), ("color_range","Color Range"),
            ]
            for key, disp in fields:
                val = stream.get(key)
                if val:
                    display = val
                    if key == "bit_rate":
                        try: display = f"{int(val)//1000} kbps"
                        except: pass
                    elif key == "duration":
                        try:
                            s = float(val)
                            display = f"{int(s//60)}:{s%60:.2f}"
                        except: pass
                    elif key == "r_frame_rate" and "/" in str(val):
                        try:
                            n, d = val.split("/")
                            display = f"{float(n)/float(d):.2f} fps"
                        except: pass
                    QTreeWidgetItem(parent, [disp, str(display)])

            # Stream tags
            stags = stream.get("tags", {})
            if stags:
                t_parent = QTreeWidgetItem(parent, ["Tags", ""])
                for k, v in stags.items():
                    QTreeWidgetItem(t_parent, [k, str(v)])

    # ── Motion video extraction ───────────────────────────────────────────────

    def _extract_motion(self):
        if not self._filepath:
            return
        out, _ = QFileDialog.getSaveFileName(
            self, "Save Embedded Video", "", "MP4 Video (*.mp4)"
        )
        if not out:
            return
        try:
            result = extract_motion_video(self._filepath, out)
            QMessageBox.information(self, "Done", f"Video extracted to:\n{result}")
            self.event_bus.emit("log", {"level":"success","msg":f"Motion video extracted: {result}"})
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _on_error(self, msg):
        self.progress.reset("Failed")
        self.analyze_btn.setEnabled(True)
        self.event_bus.emit("log", {"level":"error","msg":msg})
        QMessageBox.critical(self, "Error", msg)