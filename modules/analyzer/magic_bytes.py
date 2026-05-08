"""
Magic byte database and detection.
Extended beyond what python-magic provides.
"""

MAGIC_DB = {
    b'\x89PNG\r\n\x1a\n':  ("PNG Image",         "image/png"),
    b'\xff\xd8\xff':        ("JPEG Image",         "image/jpeg"),
    b'GIF87a':              ("GIF Image",          "image/gif"),
    b'GIF89a':              ("GIF Image",          "image/gif"),
    b'RIFF':                ("RIFF container",     "audio/wav or video/avi"),
    b'ID3':                 ("MP3 Audio",          "audio/mpeg"),
    b'\xff\xfb':            ("MP3 Audio",          "audio/mpeg"),
    b'\xff\xf3':            ("MP3 Audio",          "audio/mpeg"),
    b'fLaC':                ("FLAC Audio",         "audio/flac"),
    b'%PDF':                ("PDF Document",       "application/pdf"),
    b'PK\x03\x04':          ("ZIP Archive",        "application/zip"),
    b'PK\x05\x06':          ("ZIP Archive (empty)","application/zip"),
    b'Rar!':                ("RAR Archive",        "application/rar"),
    b'\x1f\x8b':            ("GZIP Archive",       "application/gzip"),
    b'BZh':                 ("BZIP2 Archive",      "application/bzip2"),
    b'\xfd7zXZ\x00':        ("XZ Archive",         "application/xz"),
    b'7z\xbc\xaf\x27\x1c': ("7-Zip Archive",      "application/7z"),
    b'\x7fELF':             ("ELF Executable",     "application/x-elf"),
    b'MZ':                  ("Windows PE/EXE",     "application/x-dosexec"),
    b'<!DOCTYPE':           ("HTML Document",      "text/html"),
    b'<html':               ("HTML Document",      "text/html"),
    b'<?xml':               ("XML Document",       "text/xml"),
    b'MSCF':                ("Cabinet Archive",    "application/vnd.ms-cab"),
    b'\x00\x00\x00\x0cftyp':("MP4 Video",         "video/mp4"),
    b'OggS':                ("OGG Audio/Video",    "application/ogg"),
    b'\x1aE\xdf\xa3':       ("MKV/WebM Video",    "video/x-matroska"),
    b'\x30\x26\xb2\x75':    ("ASF/WMV/WMA",       "video/x-ms-wmv"),
    b'BM':                  ("BMP Image",          "image/bmp"),
    b'WEBP':                ("WebP Image",         "image/webp"),
    b'\x00\x00\x01\x00':    ("ICO Icon",           "image/x-icon"),
    b'II\x2a\x00':          ("TIFF Image (LE)",    "image/tiff"),
    b'MM\x00\x2a':          ("TIFF Image (BE)",    "image/tiff"),
    b'\xcf\xfa\xed\xfe':    ("Mach-O Binary",      "application/x-mach-binary"),
    b'CAFE\xba\xbe':        ("Java Class",         "application/java"),
    b'\xca\xfe\xba\xbe':    ("Java Class",         "application/java"),
    b'\xd0\xcf\x11\xe0':    ("MS Office (OLE)",    "application/msoffice"),
    b'PK\x03\x04\x14\x00\x06': ("OOXML (docx/xlsx)", "application/zip"),
    b'\x25\x21':            ("PostScript",         "application/postscript"),
    b'SQLite format 3\x00': ("SQLite Database",    "application/x-sqlite3"),
    b'#!/':                  ("Shell Script",       "text/x-shellscript"),
}


def identify_by_magic(data: bytes) -> dict:
    """Try to identify file type from raw bytes."""
    for signature, (name, mime) in MAGIC_DB.items():
        # Check at offset 0
        if data[:len(signature)] == signature:
            return {"name": name, "mime": mime, "offset": 0, "matched": True}

    # Check WEBP at offset 8
    if len(data) >= 12 and data[8:12] == b'WEBP':
        return {"name": "WebP Image", "mime": "image/webp", "offset": 8, "matched": True}

    # Check ftyp MP4 variants
    if len(data) >= 8 and data[4:8] == b'ftyp':
        return {"name": "MP4/MOV Video", "mime": "video/mp4", "offset": 4, "matched": True}

    return {"name": "Unknown", "mime": "application/octet-stream", "offset": -1, "matched": False}