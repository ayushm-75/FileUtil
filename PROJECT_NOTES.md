# Ultimate File Utility — Complete Project Documentation

Version: 1.0.0  
Architecture: Python 3.10 + PySide6 + Plugin Modules  
Build: PyInstaller single .exe  
Target: Windows 10/11 (64-bit)

---

## Project Structure

fileutil/
├── main.py Entry point
├── app.py App bootstrap / dependency wiring
├── config.py Global constants and paths
├── requirements.txt Python dependencies
├── build.spec PyInstaller build configuration
├── .env API keys (not committed to git)
│
├── core/
│ ├── event_bus.py Pub/sub system (UI ↔ backend decoupling)
│ ├── logger.py Centralized logging → console + UI panel
│ ├── safety.py Temp-file safety system (all destructive ops)
│ └── plugin_manager.py Module discovery and loading
│
├── modules/
│ ├── converter/ File format conversion
│ ├── polyglot/ Polyglot file building and analysis
│ ├── steganography/ Hide/extract data in images and audio
│ ├── background/ Background removal (algorithmic + AI)
│ ├── analyzer/ File type detection and metadata
│ ├── previewer/ File content preview utilities
│ ├── batch/ Batch processing rules and engine
│ ├── fingerprint/ File hashing and duplicate detection
│ ├── encryption/ AES-256-GCM encryption
│ ├── repair/ File corruption repair
│ ├── extractor/ Archive extraction
│ ├── compressor/ File/folder compression
│ ├── editor/ PDF/DOCX/TXT editing
│ └── pdf_unlocker/ PDF restriction removal
│
├── ui/
│ ├── main_window.py Main window (sidebar + content + log)
│ ├── theme.py Dark mode Qt stylesheet
│ ├── components/ Reusable widgets
│ └── pages/ One page per feature
│
├── utils/
│ ├── file_utils.py File info, MIME, size helpers
│ ├── format_utils.py Format/extension helpers
│ └── path_utils.py Path manipulation
│
├── assets/
│ ├── ffmpeg/ Bundled ffmpeg.exe + ffprobe.exe
│ └── icons/ Application icon
│
└── temp/ Runtime temporary files (auto-cleaned)

---

## Core System

### `main.py`

| Function         | Purpose                                       |
|------------------|-----------------------------------------------|
| `_get_icon()`    | Resolves icon path for dev and frozen exe     |
| `main()`         | Creates QApplication, sets icon, launches app |

### `app.py`

| Function         | Purpose                                                      |
|------------------|--------------------------------------------------------------|
| `create_app()`   | Instantiates core systems, wires dependencies, returns UI    |

### `config.py`

Constants: `ROOT_DIR`, `TEMP_DIR`, `ASSETS_DIR`, `FFMPEG_PATH`, `FFPROBE_PATH`, `SUPPORTED_FORMATS`, `APP_NAME`, `APP_VERSION`

### `core/event_bus.py` — `EventBus`

| Method                   | Purpose                                    |
|--------------------------|--------------------------------------------|
| `on(event, callback)`    | Register listener                          |
| `off(event, callback)`   | Remove listener                            |
| `emit(event, data)`      | Fire event to all listeners                |
| `once(event, callback)`  | One-time listener                          |

### `core/logger.py` — `AppLogger`

| Method                   | Purpose                                    |
|--------------------------|--------------------------------------------|
| `info(msg)`              | Log info level                             |
| `warning(msg)`           | Log warning level                          |
| `error(msg)`             | Log error level                            |
| `debug(msg)`             | Log debug level                            |
| `success(msg)`           | Log success level                          |

### `core/safety.py` — `SafetyManager`

| Method                               | Purpose                                                                |
|--------------------------------------|------------------------------------------------------------------------|
| `create_temp_copy(source)`           | Copy source file to temp dir, returns (token, path)                    |
| `create_temp_output(suffix)`         | Create blank temp output path, returns (token, path)                   |
| `approve(token, destination)`        | Move temp to final destination (user approved)                         |
| `discard(token)`                     | Delete temp file (user rejected)                                       |
| `discard_all()`                      | Clean up all active temp files                                         |
| `get_temp_path(token)`               | Get temp path by token                                                 |

### `core/plugin_manager.py` — `PluginManager`

| Method                   | Purpose                                                                |
|--------------------------|------------------------------------------------------------------------|
| `load_all(package)`      | Scan modules/ directory, load any with get_plugin()                    |

---

## Modules

### `modules/converter/`

#### `image_converter.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `convert_image(input, output, format)`   | Convert image using Pillow. Handles RGBA→RGB for JPEG.                 |

#### `audio_converter.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `convert_audio(input, output, format)`   | Convert audio using pydub + bundled ffmpeg. Supports MP3/WAV.          |

#### `video_converter.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `convert_video(input, output, format)`   | Convert video using ffmpeg subprocess. MP4 or AVI.                     |

#### `document_converter.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `pdf_to_text(input, output)`             | Extract text from PDF via pypdf                                        |
| `text_to_pdf(input, output)`             | Convert TXT to PDF via reportlab                                       |
| `docx_to_pdf(input, output)`             | Convert DOCX to PDF. Uses LibreOffice if available.                    |
| `pdf_to_docx(input, output)`             | Convert PDF to DOCX (text only, layout not preserved)                  |
| `docx_to_text(input, output)`            | Extract text from DOCX via python-docx                                 |
| `text_to_docx(input, output)`            | Convert TXT to DOCX                                                    |
| `doc_to_pdf(input, output)`              | Legacy DOC to PDF (requires LibreOffice)                               |
| `doc_to_docx(input, output)`             | Legacy DOC to DOCX (requires LibreOffice)                              |
| `_try_libreoffice(input, output, fmt)`   | Attempt conversion via LibreOffice headless. Returns bool.             |

---

### `modules/polyglot/`

#### `builder.py` — `PolyglotBuilder`

| Method                                   | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `build_zip_png(zip, png, out)`           | PNG+ZIP: PNG readers stop at IEND, ZIP scans from end                  |
| `build_zip_pdf(zip, pdf, out)`           | ZIP+PDF: concatenation exploit                                         |
| `build_html_zip(html, zip, out)`         | HTML+ZIP: binary after </html> ignored by browsers                     |
| `build_triple(zip, pdf, png, out)`       | EXPERIMENTAL triple polyglot                                           |

#### `validator.py` — `PolyglotValidator`

| Method                                   | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `validate_format(filepath, fmt)`         | Check if file satisfies one format's magic bytes                       |
| `validate_polyglot(filepath, formats)`   | Check against multiple formats                                         |
| `detect_polyglot(filepath)`              | Auto-detect all matching formats                                       |

#### `structure_viewer.py` — `PolyglotStructureViewer`

| Method                                   | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `analyze(filepath)`                      | Detect format segments and byte ranges                                 |
| `format_report(analysis)`                | Convert analysis to human-readable string with explanations            |

---

### `modules/steganography/`

#### `image_stego.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `hide_data(input, output, secret)`       | LSB steganography — embed bytes into PNG pixel data                    |
| `extract_data(stego_image)`              | Extract hidden bytes from stego PNG                                    |
| `get_capacity(image)`                    | Calculate max bytes that can be hidden                                 |
| `_to_bits(data)`                         | Convert bytes to bit list                                              |
| `_from_bits(bits)`                       | Convert bit list back to bytes                                         |

#### `audio_stego.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `hide_data_wav(input, output, secret)`   | LSB steganography on WAV 16-bit samples                                |
| `extract_data_wav(stego_wav)`            | Extract hidden bytes from stego WAV                                    |

#### `watermark.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `embed_watermark(input, output, text)`   | Embed invisible text watermark via LSB                                 |
| `extract_watermark(image)`               | Extract watermark text. Returns None if not found.                     |

#### `detector.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `detect_lsb_image(image)`                | Statistical LSB analysis on PNG. Returns verdict + score.              |
| `detect_lsb_wav(wav)`                    | Statistical LSB analysis on WAV. Returns verdict.                      |

---

### `modules/background/`

#### `remover.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `remove_grabcut(input, output, rect)`    | Multi-pass GrabCut with edge refinement and cleanup                    |
| `remove_grabcut_hints(...)`              | GrabCut with user-provided foreground hint rectangle                   |
| `remove_threshold(input, output, bg)`    | Color-distance thresholding for solid backgrounds                      |
| `remove_edge(input, output)`             | Edge-detection + flood fill from corners                               |
| `_refine_edges(img, mask)`               | Promote edge pixels from background to probable foreground             |
| `_center_rect(h, w)`                     | Generate subject-centered seed rectangle                               |
| `_smooth_alpha(alpha)`                   | Gaussian-blur alpha edges for softer result                            |
| `_morphological(mask)`                   | Fill holes and remove noise blobs                                      |

#### `ai_remover.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `remove_ai_local(input, output, model)`  | rembg U2Net local AI. Offline.                                         |
| `remove_ai_api(input, output)`           | Remove.bg API. Needs REMOVEBG_API_KEY in .env.                         |
| `get_available_models()`                 | Return list of available rembg model keys                              |
| `_load_env()`                            | Load .env file for API keys                                            |

#### `replacer.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `replace_color(input, output, color)`    | Fill transparent areas with solid color                                |
| `replace_image(input, bg, output)`       | Composite foreground onto background image                             |

---

### `modules/analyzer/`

#### `file_analyzer.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `analyze_file(filepath)`                 | Master analysis: calls all sub-analyzers, returns dict                 |
| `_extract_exif(filepath)`                | Full EXIF extraction with human-readable field names                   |
| `_parse_gps(gps_info)`                   | Convert GPS IFD to decimal degrees + Google Maps link                  |
| `_to_decimal(value)`                     | GPS rational (deg,min,sec) → decimal                                   |
| `_rational_to_float(val)`                | Safe IFDRational → float conversion                                    |
| `_detect_motion(filepath)`               | Detect Google/Samsung Motion Photo embedded MP4                        |
| `extract_motion(filepath, output)`       | Extract embedded MP4 from Motion Photo JPEG                            |
| `_extract_pdf_meta(filepath)`            | PDF metadata via PyMuPDF                                               |
| `_extract_media(filepath)`               | Audio/video metadata via ffprobe JSON                                  |
| `_calculate_entropy(data)`               | Shannon entropy of bytes (detects encryption)                          |
| `_human_size(size)`                      | Bytes → human readable string                                          |

#### `magic_bytes.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `identify_by_magic(data)`                | Match raw bytes against MAGIC_DB signatures                            |

#### `anomaly_detector.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `detect_anomalies(filepath, analysis)`   | Check extension mismatch, entropy, polyglot signatures                 |

---

### `modules/previewer/`

#### `hex_viewer.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `generate_hex(data, bytes_per_row)`      | Format bytes as classic hex dump (offset + hex + ASCII)                |

---

### `modules/batch/`

#### `rules.py`

| Class / Data                             | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `BatchRule`                              | Dataclass: name, description, filter_ext, action, params               |
| `BUILTIN_RULES`                          | List of 5 preset rules (WebP conversion, MP3, prefix, etc.)            |

#### `batch_engine.py` — `BatchEngine`

| Method                                   | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `run(files, rule, output_dir)`           | Apply rule to filtered file list. Returns result dict.                 |
| `_filter_files(files, ext_filter)`       | Filter files by extension list                                         |
| `_apply_rule(filepath, rule, out_dir)`   | Execute a single rule action (convert/rename/hash)                     |
| `_convert(inp, out, src_ext, tgt)`       | Route to appropriate converter                                         |

---

### `modules/fingerprint/`

#### `hasher.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `hash_file(filepath)`                    | Compute MD5, SHA1, SHA256, SHA512                                      |
| `perceptual_hash(image)`                 | Compute pHash, dHash, aHash, wHash via imagehash                       |
| `phash_distance(hash1, hash2)`           | Hamming distance between two pHash strings                             |

#### `duplicate_finder.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `find_exact(files)`                      | Group files by SHA256. Returns {hash: [file,...]}                      |
| `find_near_duplicate(files, threshold)`  | Find visually similar images via pHash distance                        |

---

### `modules/encryption/`

#### `aes_tool.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `encrypt_file(input, output, password)`  | AES-256-GCM encryption. PBKDF2-SHA256 key derivation.                  |
| `decrypt_file(input, output, password)`  | AES-256-GCM decryption. Validates magic bytes and GCM tag.             |
| `is_encrypted(filepath)`                 | Check if file was encrypted by this tool                               |
| `_derive_key(password, salt)`            | PBKDF2-HMAC-SHA256 → 32-byte key                                       |

#### `secure_delete.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `secure_delete(filepath, passes)`        | Overwrite with random bytes (N passes) + zeros, then delete            |

---

### `modules/repair/`

#### `image_repair.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `repair_image(input, output)`            | Attempt JPEG/PNG repair: fix headers, append EOI                       |
| `_detect_format(data)`                   | Identify JPEG or PNG from raw bytes                                    |
| `_repair_jpeg(data, result)`             | Fix JPEG SOI/EOI markers                                               |
| `_repair_png(data, result)`              | Fix PNG magic bytes                                                    |

#### `zip_repair.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `repair_zip(input, output_dir)`          | Extraction pass + manual local-file-header scanning                    |

#### `pdf_repair.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `repair_pdf(input, output)`              | Re-save PDF via PyMuPDF with garbage collection                        |

---

### `modules/extractor/`

#### `extractor_engine.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `detect_format(filepath)`                | Identify archive type from magic bytes + extension                     |
| `is_archive(filepath)`                   | Boolean: is this file a supported archive?                             |
| `extract_zip(filepath, out, cb)`         | Extract ZIP using zipfile                                              |
| `extract_7z(filepath, out, cb)`          | Extract 7z using py7zr                                                 |
| `extract_rar(filepath, out, cb)`         | Extract RAR using rarfile                                              |
| `extract_tar(filepath, out, cb)`         | Extract TAR/GZ/BZ2/XZ using tarfile                                    |
| `extract_exe(filepath, out, cb)`         | Extract SFX/ISO using 7z command line                                  |
| `extract(filepath, out, recurse, ...)`   | Master extractor: routes to appropriate handler                        |

---

### `modules/compressor/`

#### `compressor_engine.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `collect_files(sources)`                 | Expand file/folder list to flat file list                              |
| `compress_zip(sources, out, level, cb)`  | Create ZIP archive with configurable compression level                 |
| `compress_7z(sources, out, skip, cb)`    | Create 7z archive using py7zr                                          |
| `_should_compress(filepath, skip)`       | Check if file should be compressed or stored                           |

---

### `modules/editor/`

#### `pdf_editor.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `get_page_info(pdf)`                     | Return list of page dicts (index, size, text preview)                  |
| `delete_pages(input, output, indices)`   | Delete pages by 0-based index list                                     |
| `reorder_pages(input, output, order)`    | Reorder pages by index list                                            |
| `add_text(in, out, page, txt, x, y)`     | Add text overlay to a page                                             |

#### `docx_editor.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `get_structure(docx)`                    | Return paragraphs, tables, section count                               |
| `find_replace(in, out, find, repl)`      | Regex find/replace across all paragraphs and tables                    |
| `add_paragraph(in, out, txt, pos)`       | Insert paragraph at position (-1 = end)                                |
| `delete_paragraph(in, out, index)`       | Remove paragraph by 0-based index                                      |

---

### `modules/pdf_unlocker/`

#### `unlocker.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `unlock_pdf(input, output, password)`    | Remove all restrictions/encryption via pikepdf                         |
| `inspect_security(input, password)`      | Report encryption status and per-permission flags                      |

---

## UI Pages

| Page                     | Module         | Key Features                                                           |
|--------------------------|----------------|------------------------------------------------------------------------|
| `converter_page.py`      | Converter      | Format selector, batch queue, threaded conversion, drag+drop           |
| `polyglot_page.py`       | Polyglot       | Builder (4 modes), Viewer (analyze any file, open as image/hex)        |
| `steganography_page.py`  | Steganography  | Hide text/files, extract (auto text vs binary), watermark, detection   |
| `background_page.py`     | Background     | AI tab (rembg), GrabCut, threshold, edge detection, replace            |
| `analyzer_page.py`       | Analyzer       | 7 tabs: General, EXIF, GPS, Media, Motion Photo, PDF, Anomalies        |
| `previewer_page.py`      | Previewer      | Text (smart encoding), Image, Hex, PDF, Media Info (ffprobe tree)      |
| `batch_page.py`          | Batch          | Rule selector, folder walk, threaded execution                         |
| `fingerprint_page.py`    | Fingerprint    | Single hash, duplicate scanner (exact + near), folder walk             |
| `encryption_page.py`     | Encryption     | Encrypt, Decrypt, Secure Delete                                        |
| `repair_page.py`         | Repair         | Auto-mode detect, preview before apply, image/ZIP/PDF                  |
| `extractor_page.py`      | Extractor      | Format detection, recursive extraction, depth control                  |
| `compressor_page.py`     | Compressor     | Fast/Balanced/Maximum modes, skip-compressed logic                     |
| `editor_page.py`         | Editor         | PDF page management, DOCX find/replace, TXT full editor                |
| `pdf_unlocker_page.py`   | PDF Unlocker   | Unlock + Inspect tabs, password support, verification                  |

---

## UI Components

| Component                | Purpose                                                                |
|--------------------------|------------------------------------------------------------------------|
| `sidebar.py`             | Vertical navigation with active-state highlighting                     |
| `drop_zone.py`           | Drag-and-drop file zone, emits `files_dropped` signal                  |
| `progress_bar.py`        | Progress bar + label, supports determinate/indeterminate modes         |
| `preview_panel.py`       | Tabbed preview: Text, Hex, Image                                       |
| `log_panel.py`           | Color-coded system log, auto-scroll, clear button                      |

---

## Utils

### `utils/file_utils.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `get_mime_type(filepath)`                | Real MIME via python-magic (reads actual bytes)                        |
| `get_extension(filepath)`                | Lowercase extension without dot                                        |
| `get_filename_stem(filepath)`            | Filename without extension                                             |
| `get_filename(filepath)`                 | Full filename                                                          |
| `human_size(bytes)`                      | 1234567 → "1.2 MB"                                                     |
| `is_supported(filepath, category)`       | Check if extension is in SUPPORTED_FORMATS                             |
| `get_file_info(filepath)`                | Complete file metadata dict                                            |
| `read_bytes(filepath, count)`            | Read first N bytes                                                     |
| `write_bytes(filepath, data)`            | Write raw bytes                                                        |

### `utils/format_utils.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `get_all_extensions()`                   | Flat list of all supported extensions                                  |
| `get_category(ext)`                      | "png" → "image"                                                        |
| `build_filter_string(category)`          | Build Qt file dialog filter string                                     |

### `utils/path_utils.py`

| Function                                 | Purpose                                                                |
|------------------------------------------|------------------------------------------------------------------------|
| `sanitize_filename(name)`                | Remove Windows-illegal characters                                      |
| `ensure_dir(path)`                       | Create parent directories                                              |
| `swap_extension(filepath, new_ext)`      | Change file extension                                                  |
| `in_temp(filename)`                      | Return path inside TEMP_DIR                                            |
| `unique_output_path(dir, stem, ext)`     | Non-colliding output path (adds _1,_2, etc.)                           |

---

## Safety Protocol

Every destructive file operation follows this flow:

1. `safety.create_temp_output(ext)` → `(token, temp_path)`
2. Run operation on `temp_path`
3. Show result / preview to user
4. User approves → `safety.approve(token, final_path)`
5. User rejects → `safety.discard(token)`
6. On app close → `safety.discard_all()`

Tokens are UUID4 strings. Temp files live in `temp/` directory.

---

## Dependencies

| Package              | Version     | Purpose                                                                |
|----------------------|-------------|------------------------------------------------------------------------|
| PySide6              | 6.7.2       | GUI framework                                                          |
| Pillow               | 10.4.0      | Image processing + EXIF                                                |
| opencv-python        | 4.10.0.84   | GrabCut + edge detection                                               |
| imagehash            | 4.3.1       | Perceptual hashing                                                     |
| pypdf                | 4.3.1       | PDF text extraction                                                    |
| reportlab            | 4.2.2       | PDF generation                                                         |
| pymupdf              | 1.24.9      | PDF rendering + repair                                                 |
| pydub                | 0.25.1      | Audio conversion                                                       |
| cryptography         | 43.0.0      | AES-256-GCM                                                            |
| python-magic-bin     | 0.4.14      | MIME detection                                                         |
| send2trash           | 1.8.3       | Safe file deletion                                                     |
| scipy                | latest      | Statistical analysis (stego detection)                                 |
| python-docx          | 1.1.2       | DOCX read/write/edit                                                   |
| py7zr                | 0.21.0      | 7z compression/extraction                                              |
| rarfile              | 4.2         | RAR extraction                                                         |
| pikepdf              | 9.3.2       | PDF unlock/repair                                                      |
| rembg                | 2.0.57      | AI background removal (U2Net)                                          |
| python-dotenv        | 1.0.1       | .env file loading                                                      |
| pyinstaller          | 6.10.0      | Single exe build                                                       |

---

## Known Limitations

| Feature                  | Limitation                                                                     |
|--------------------------|--------------------------------------------------------------------------------|
| Background (GrabCut)     | Inferior to AI on complex scenes, hair, transparent objects                    |
| Background (AI/rembg)    | First run requires internet to download model (~170MB). Slow on large images.  |
| Remove.bg API            | 50 free images/month. Requires internet.                                       |
| PDF→DOCX                 | Text only. No layout, images, or table structure preserved.                    |
| DOC conversion           | Requires LibreOffice installed. python-docx cannot read binary .doc            |
| Video conversion         | CPU-only transcode. Slow for large files. No GPU acceleration.                 |
| Triple polyglot          | Experimental. Adobe Reader may reject files not starting with %%PDF.           |
| Secure delete (SSD)      | Overwriting not guaranteed due to wear leveling. Effective on HDD only.        |
| PDF unlock               | Cannot bypass user passwords without the correct password.                     |
| RAR extraction           | Requires unrar.exe or WinRAR on system PATH.                                   |
| EXE/ISO extraction       | Requires 7-Zip installed on system.                                            |
| Stego detection          | Statistical heuristic only. False positives possible on noisy images.          |
| Motion photo             | Google/Samsung detected. Apple Live Photo (.MOV pair) not detectable.          |
