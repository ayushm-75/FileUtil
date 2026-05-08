# build.spec
import os
import sys
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT

block_cipher = None

venv_sp = os.path.join(sys.prefix, "Lib", "site-packages")

# ── Collect onnxruntime DLLs ─────────────────────────────────────────────────
ort_capi = os.path.join(venv_sp, "onnxruntime", "capi")
ort_binaries = []
if os.path.isdir(ort_capi):
    for f in os.listdir(ort_capi):
        if f.endswith(".dll"):
            ort_binaries.append(
                (os.path.join(ort_capi, f), "onnxruntime/capi")
            )

# ── Collect rembg model cache ─────────────────────────────────────────────────
u2net_dir = os.path.join(os.path.expanduser("~"), ".u2net")
u2net_datas = []
if os.path.isdir(u2net_dir):
    for f in os.listdir(u2net_dir):
        if f.endswith(".onnx"):
            u2net_datas.append(
                (os.path.join(u2net_dir, f), "u2net")
            )

a = Analysis(
    # Include cli_tool so it's findable by subprocess in the frozen build
    ['main.py', 'modules/pdf_unlocker/cli_tool.py'],
    pathex=['.'],
    binaries=[
        ('assets/ffmpeg/ffmpeg.exe',  'assets/ffmpeg'),
        ('assets/ffmpeg/ffprobe.exe', 'assets/ffmpeg'),
    ] + ort_binaries,
    datas=[
        ('assets', 'assets'),
        ('temp',   'temp'),
        # rembg schemas
        (os.path.join(venv_sp, 'rembg', 'sessions'), 'rembg/sessions'),
    ] + u2net_datas,
    hiddenimports=[
        # PySide6
        'PySide6',
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'PySide6.QtMultimedia',
        # Image
        'PIL',
        'PIL.Image',
        'PIL.ImageDraw',
        'cv2',
        'numpy',
        'imagehash',
        'pywt',
        # PDF
        'pypdf',
        'reportlab',
        'reportlab.pdfgen',
        'reportlab.lib',
        'reportlab.lib.pagesizes',
        'fitz',
        'pikepdf',
        'pikepdf.models',
        'pikepdf.models.metadata',
        # Audio
        'pydub',
        'pydub.audio_segment',
        # Crypto
        'cryptography',
        'cryptography.hazmat.primitives.ciphers.aead',
        'cryptography.hazmat.primitives.kdf.pbkdf2',
        'cryptography.hazmat.primitives.hashes',
        # File analysis
        'magic',
        # Scientific
        'scipy',
        'scipy.stats',
        'scipy.ndimage',
        # Stdlib
        'wave',
        'hashlib',
        'subprocess',
        'json',
        # Utilities
        'send2trash',
        'imagehash',
        # Office
        'docx',
        'docx.document',
        'docx.shared',
        'docx.oxml',
        'docx.oxml.ns',
        # Archive
        'py7zr',
        'rarfile',
        # AI
        'rembg',
        'rembg.bg',
        'rembg.session_base',
        'rembg.sessions',
        'rembg.sessions.u2net',
        'rembg.sessions.u2netp',
        'rembg.sessions.u2net_human_seg',
        'onnxruntime',
        'onnxruntime.capi',
        'onnxruntime.capi._pybind_state',
        # Env
        'dotenv',
        # Modules
        'modules.repair.image_repair',
        'modules.repair.zip_repair',
        'modules.repair.pdf_repair',
        'modules.extractor.extractor_engine',
        'modules.compressor.compressor_engine',
        'modules.editor.pdf_editor',
        'modules.editor.docx_editor',
        'modules.pdf_unlocker.unlocker',
        'modules.pdf_unlocker.cli_tool',
        'modules.background.ai_remover',
    ],
    hookspath=['hooks'],   # <-- picks up our hook-pikepdf.py
    runtime_hooks=['hooks/rthook_subprocess_fix.py'],
    excludes=[
        'tkinter',
        'matplotlib',
        'notebook',
        'IPython',
        'pandas',
        'PyQt5',
        'PyQt6',
        'pytest',
        'test',
        'tests',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='FileUtil',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icons/icon.ico",
)