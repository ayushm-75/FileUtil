"""
Comprehensive file analyzer.
Full EXIF, XMP, IPTC, GPS, camera data, video metadata.
Motion photo frame detection.
"""
import os
import math
import hashlib
import datetime
import struct
from pathlib import Path

# ── Optional imports (graceful fallback) ──────────────────────────────────────
try:
    import magic
    HAS_MAGIC = True
except Exception:
    HAS_MAGIC = False

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    HAS_PIL = True
except Exception:
    HAS_PIL = False

try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except Exception:
    HAS_FITZ = False

from .magic_bytes import identify_by_magic


# ── GPS helpers ───────────────────────────────────────────────────────────────

def _to_decimal_degrees(value) -> float:
    """Convert GPS rational tuple (deg, min, sec) to decimal degrees."""
    try:
        d = float(value[0])
        m = float(value[1])
        s = float(value[2])
        return d + m / 60.0 + s / 3600.0
    except Exception:
        return 0.0


def _parse_gps(gps_info: dict) -> dict:
    """Parse raw GPS IFD into human-readable dict."""
    result = {}
    if not gps_info:
        return result

    try:
        raw_lat  = gps_info.get(2)   # GPSLatitude
        lat_ref  = gps_info.get(1)   # GPSLatitudeRef  N/S
        raw_lon  = gps_info.get(4)   # GPSLongitude
        lon_ref  = gps_info.get(3)   # GPSLongitudeRef E/W
        raw_alt  = gps_info.get(6)   # GPSAltitude
        alt_ref  = gps_info.get(5)   # GPSAltitudeRef  0=above, 1=below
        speed    = gps_info.get(13)  # GPSSpeed
        speed_ref= gps_info.get(12)  # GPSSpeedRef K/M/N
        bearing  = gps_info.get(17)  # GPSImgDirection
        timestamp= gps_info.get(7)   # GPSTimeStamp
        datestamp= gps_info.get(29)  # GPSDateStamp

        if raw_lat and lat_ref:
            lat = _to_decimal_degrees(raw_lat)
            if str(lat_ref) == "S":
                lat = -lat
            result["latitude"]  = round(lat, 7)
            result["latitude_ref"] = str(lat_ref)

        if raw_lon and lon_ref:
            lon = _to_decimal_degrees(raw_lon)
            if str(lon_ref) == "W":
                lon = -lon
            result["longitude"] = round(lon, 7)
            result["longitude_ref"] = str(lon_ref)

        if result.get("latitude") and result.get("longitude"):
            result["google_maps_link"] = (
                f"https://www.google.com/maps?q="
                f"{result['latitude']},{result['longitude']}"
            )

        if raw_alt is not None:
            try:
                alt_val = float(raw_alt)
                sign = -1 if (alt_ref and int(alt_ref) == 1) else 1
                result["altitude_m"] = round(sign * alt_val, 2)
            except Exception:
                pass

        if speed is not None:
            try:
                result["speed"] = float(speed)
                result["speed_unit"] = {
                    "K": "km/h", "M": "mph", "N": "knots"
                }.get(str(speed_ref), "unknown")
            except Exception:
                pass

        if bearing is not None:
            try:
                result["image_direction_deg"] = round(float(bearing), 2)
            except Exception:
                pass

        if timestamp:
            try:
                ts = [float(t) for t in timestamp]
                result["gps_time_utc"] = f"{int(ts[0]):02d}:{int(ts[1]):02d}:{int(ts[2]):02d} UTC"
            except Exception:
                pass

        if datestamp:
            result["gps_date"] = str(datestamp)

    except Exception as e:
        result["gps_parse_error"] = str(e)

    return result


def _rational_to_float(val) -> float:
    """Safely convert IFDRational or tuple to float."""
    try:
        return float(val)
    except Exception:
        try:
            return val.numerator / val.denominator
        except Exception:
            return 0.0


# ── EXIF extraction ───────────────────────────────────────────────────────────

def _extract_exif(filepath: str) -> dict:
    """Full EXIF extraction from image file."""
    if not HAS_PIL:
        return {}

    result = {}
    try:
        img = Image.open(filepath)
        raw_exif = img._getexif() if hasattr(img, '_getexif') else None

        # Basic image properties
        result["image_width"]  = img.width
        result["image_height"] = img.height
        result["image_mode"]   = img.mode
        result["image_format"] = img.format or Path(filepath).suffix.lstrip(".").upper()

        # PNG metadata
        if img.format == "PNG" and img.info:
            for k, v in img.info.items():
                if isinstance(v, (str, int, float)):
                    result[f"png_{k}"] = str(v)

        if not raw_exif:
            # Try PIL .info dict (for PNG, WebP, etc.)
            if hasattr(img, 'info'):
                for k, v in img.info.items():
                    if k not in ("exif", "icc_profile", "photoshop") and isinstance(v, (str, int, float)):
                        result[f"meta_{k}"] = str(v)
            return result

        gps_data = {}

        for tag_id, value in raw_exif.items():
            tag_name = TAGS.get(tag_id, f"tag_{tag_id}")

            # GPS block — parse separately
            if tag_name == "GPSInfo":
                gps_raw = {}
                for gps_tag, gps_val in value.items():
                    gps_raw[gps_tag] = gps_val
                gps_data = _parse_gps(gps_raw)
                continue

            # MakerNote — skip (binary blob, vendor-specific)
            if tag_name in ("MakerNote", "UserComment"):
                result[tag_name] = "[binary data]"
                continue

            # Convert rational values
            if hasattr(value, 'numerator'):
                value = _rational_to_float(value)
            elif isinstance(value, tuple) and len(value) == 2 and all(isinstance(x, int) for x in value):
                # Old-style rational (numerator, denominator)
                value = value[0] / value[1] if value[1] != 0 else 0

            # Expose Aperture, ShutterSpeed etc. nicely
            if tag_name == "FNumber" and value:
                result["aperture"] = f"f/{round(float(value), 1)}"
            elif tag_name == "ExposureTime" and value:
                v = float(value)
                if v < 1:
                    result["shutter_speed"] = f"1/{round(1/v)}"
                else:
                    result["shutter_speed"] = f"{v}s"
            elif tag_name == "ISOSpeedRatings":
                result["iso"] = str(value)
            elif tag_name == "FocalLength" and value:
                result["focal_length_mm"] = round(float(value), 1)
            elif tag_name == "FocalLengthIn35mmFilm" and value:
                result["focal_length_35mm_equiv"] = int(value)
            elif tag_name == "Flash":
                flash_val = int(value) if value is not None else 0
                result["flash"] = "Fired" if (flash_val & 0x1) else "Did not fire"
                result["flash_raw"] = flash_val
            elif tag_name == "WhiteBalance":
                result["white_balance"] = "Manual" if value == 1 else "Auto"
            elif tag_name == "MeteringMode":
                modes = {0:"Unknown",1:"Average",2:"CenterWeightedAverage",
                         3:"Spot",4:"MultiSpot",5:"Pattern",6:"Partial"}
                result["metering_mode"] = modes.get(int(value) if value else 0, str(value))
            elif tag_name == "ExposureMode":
                result["exposure_mode"] = {0:"Auto",1:"Manual",2:"Bracket"}.get(
                    int(value) if value else 0, str(value))
            elif tag_name == "ExposureProgram":
                modes = {0:"Not defined",1:"Manual",2:"Program AE",3:"Aperture priority",
                         4:"Shutter priority",5:"Creative",6:"Action",7:"Portrait",8:"Landscape"}
                result["exposure_program"] = modes.get(int(value) if value else 0, str(value))
            elif tag_name == "Orientation":
                orientations = {1:"Normal",2:"Mirrored",3:"Rotated 180°",4:"Mirrored+180°",
                                5:"Mirrored+90° CCW",6:"Rotated 90° CW",7:"Mirrored+90° CW",8:"Rotated 90° CCW"}
                result["orientation"] = orientations.get(int(value) if value else 1, str(value))
            elif tag_name == "ColorSpace":
                result["color_space"] = "sRGB" if value == 1 else "Uncalibrated" if value == 65535 else str(value)
            elif tag_name == "SceneCaptureType":
                result["scene_type"] = {0:"Standard",1:"Landscape",2:"Portrait",3:"Night"}.get(
                    int(value) if value else 0, str(value))
            elif tag_name == "DigitalZoomRatio" and value:
                result["digital_zoom"] = round(float(value), 2)
            elif tag_name == "BrightnessValue" and value:
                result["brightness_ev"] = round(float(value), 2)
            elif tag_name == "ExposureBiasValue" and value:
                result["exposure_bias_ev"] = round(float(value), 2)
            elif tag_name == "LightSource":
                sources = {0:"Unknown",1:"Daylight",2:"Fluorescent",3:"Tungsten",4:"Flash",
                           9:"Fine weather",10:"Cloudy",11:"Shade",17:"Daylight fluorescent",
                           18:"Day white fluorescent",19:"Cool white",20:"White",21:"Warm white",
                           255:"Other"}
                result["light_source"] = sources.get(int(value) if value else 0, str(value))
            elif tag_name == "Contrast":
                result["contrast"] = {0:"Normal",1:"Soft",2:"Hard"}.get(
                    int(value) if value else 0, str(value))
            elif tag_name == "Saturation":
                result["saturation"] = {0:"Normal",1:"Low",2:"High"}.get(
                    int(value) if value else 0, str(value))
            elif tag_name == "Sharpness":
                result["sharpness"] = {0:"Normal",1:"Soft",2:"Hard"}.get(
                    int(value) if value else 0, str(value))
            elif tag_name == "SubjectDistanceRange":
                result["subject_distance"] = {0:"Unknown",1:"Macro",2:"Close",3:"Distant"}.get(
                    int(value) if value else 0, str(value))
            else:
                # Generic: store as string, skip bytes
                if isinstance(value, bytes):
                    result[tag_name] = f"[{len(value)} bytes binary]"
                elif isinstance(value, (list, tuple)):
                    result[tag_name] = str(value)
                else:
                    result[tag_name] = str(value) if value is not None else ""

        if gps_data:
            result["__gps__"] = gps_data

        img.close()

    except Exception as e:
        result["exif_error"] = str(e)

    return result


# ── Motion/Live Photo detection ───────────────────────────────────────────────

def _detect_motion_photo(filepath: str) -> dict:
    """
    Detect Google Motion Photo / Samsung Motion Photo / Apple Live Photo.

    Google/Samsung Motion Photos embed an MP4 video after the JPEG data.
    The JPEG ends at its EOI marker (FF D9).
    Apple Live Photos store video as a separate .MOV — not detectable
    from the image file alone (would need the paired .MOV).

    Returns dict with detection result and frame info.
    """
    result = {
        "is_motion_photo": False,
        "type": None,
        "embedded_video_offset": None,
        "embedded_video_size": None,
        "frames_extractable": False,
        "note": None,
    }

    ext = Path(filepath).suffix.lower()
    if ext not in [".jpg", ".jpeg"]:
        result["note"] = "Motion photo detection only applies to JPEG files."
        return result

    try:
        with open(filepath, "rb") as f:
            data = f.read()

        # Find JPEG EOI (end of image)
        eoi_pos = data.rfind(b'\xff\xd9')
        if eoi_pos == -1:
            return result

        jpeg_end = eoi_pos + 2
        trailing = data[jpeg_end:]

        if len(trailing) < 8:
            return result

        # Check for MP4 ftyp box (Google/Samsung motion photo)
        # MP4 starts with a box: [4 byte size][4 byte 'ftyp']
        mp4_header_pos = trailing.find(b'ftyp')
        if mp4_header_pos != -1 and mp4_header_pos <= 12:
            video_offset = jpeg_end + max(0, mp4_header_pos - 4)
            video_size   = len(data) - video_offset
            result.update({
                "is_motion_photo":        True,
                "type":                   "Google/Samsung Motion Photo (JPEG+MP4)",
                "embedded_video_offset":  video_offset,
                "embedded_video_size":    video_size,
                "embedded_video_size_hr": _human_size(video_size),
                "frames_extractable":     True,
                "note": (
                    f"Embedded MP4 video found at byte offset {video_offset}. "
                    f"Size: {_human_size(video_size)}. "
                    "Use 'Extract Motion Video' to save the embedded clip."
                )
            })
            return result

        # Check for XMP metadata indicating motion photo
        xmp_start = data.find(b'<x:xmpmeta')
        if xmp_start != -1:
            xmp_end = data.find(b'</x:xmpmeta>', xmp_start)
            if xmp_end != -1:
                xmp_data = data[xmp_start:xmp_end+12].decode("utf-8", errors="ignore")
                if "MotionPhoto" in xmp_data or "GCamera:MotionPhoto" in xmp_data:
                    result.update({
                        "is_motion_photo": True,
                        "type": "Google Motion Photo (XMP flagged)",
                        "frames_extractable": False,
                        "note": "XMP metadata indicates Motion Photo but embedded video not located."
                    })

        # Samsung: check for "MotionPhoto_Data" marker
        if b'MotionPhoto_Data' in data:
            mp_marker = data.find(b'MotionPhoto_Data')
            video_offset = mp_marker + len(b'MotionPhoto_Data')
            video_size   = len(data) - video_offset
            result.update({
                "is_motion_photo":        True,
                "type":                   "Samsung Motion Photo",
                "embedded_video_offset":  video_offset,
                "embedded_video_size":    video_size,
                "embedded_video_size_hr": _human_size(video_size),
                "frames_extractable":     True,
                "note": f"Samsung Motion Photo video at offset {video_offset}."
            })

    except Exception as e:
        result["note"] = f"Motion photo detection error: {e}"

    return result


def extract_motion_video(filepath: str, output_path: str) -> str:
    """
    Extract the embedded MP4 from a Google/Samsung Motion Photo.
    Returns output path on success.
    """
    with open(filepath, "rb") as f:
        data = f.read()

    eoi_pos = data.rfind(b'\xff\xd9')
    if eoi_pos == -1:
        raise ValueError("No JPEG EOI found.")

    jpeg_end  = eoi_pos + 2
    trailing  = data[jpeg_end:]
    mp4_pos   = trailing.find(b'ftyp')

    if mp4_pos == -1:
        raise ValueError("No embedded MP4 found in this file.")

    video_start = jpeg_end + max(0, mp4_pos - 4)
    video_data  = data[video_start:]

    with open(output_path, "wb") as f:
        f.write(video_data)

    return output_path


# ── PDF metadata ──────────────────────────────────────────────────────────────

def _extract_pdf_meta(filepath: str) -> dict:
    if not HAS_FITZ:
        return {}
    try:
        doc = fitz.open(filepath)
        meta = doc.metadata
        result = {k: v for k, v in meta.items() if v}
        result["page_count"] = doc.page_count
        result["is_encrypted"] = doc.is_encrypted
        doc.close()
        return result
    except Exception as e:
        return {"pdf_meta_error": str(e)}


# ── Audio/Video via ffprobe ───────────────────────────────────────────────────

def _extract_media_meta(filepath: str) -> dict:
    """Use ffprobe to extract all stream and format metadata."""
    try:
        import subprocess
        import json
        from config import FFPROBE_PATH

        cmd = [
            FFPROBE_PATH,
            "-v", "quiet",
            "-print_format", "json",
            "-show_streams",
            "-show_format",
            "-show_chapters",
            filepath
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and result.stdout:
            return json.loads(result.stdout)
    except Exception as e:
        return {"ffprobe_error": str(e)}
    return {}


# ── Entropy ───────────────────────────────────────────────────────────────────

def _calculate_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    freq = [0] * 256
    for b in data:
        freq[b] += 1
    length = len(data)
    entropy = 0.0
    for count in freq:
        if count > 0:
            p = count / length
            entropy -= p * math.log2(p)
    return entropy


def _human_size(size: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


# ── Master analysis function ──────────────────────────────────────────────────

def analyze_file(filepath: str) -> dict:
    """Complete file analysis — all metadata, all formats."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")

    stat = os.stat(filepath)
    size = stat.st_size
    ext  = Path(filepath).suffix.lstrip(".").lower()

    with open(filepath, "rb") as f:
        header = f.read(512)

    magic_result = identify_by_magic(header)

    if HAS_MAGIC:
        try:
            m = magic.Magic(mime=True)
            real_mime = m.from_file(filepath)
            m2 = magic.Magic()
            real_desc = m2.from_file(filepath)
        except Exception:
            real_mime = "unknown"
            real_desc = "unknown"
    else:
        real_mime = magic_result.get("mime", "unknown")
        real_desc = magic_result.get("name", "unknown")

    # Hashes
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            md5.update(chunk)
            sha256.update(chunk)

    ext_mime_map = {
        "png":"image/png","jpg":"image/jpeg","jpeg":"image/jpeg",
        "pdf":"application/pdf","zip":"application/zip",
        "mp3":"audio/mpeg","wav":"audio/",
        "mp4":"video/mp4","avi":"video/",
        "txt":"text/","html":"text/html","gif":"image/gif",
        "bmp":"image/bmp","exe":"application/x-dosexec",
        "webp":"image/webp","tiff":"image/tiff",
    }
    expected_mime = ext_mime_map.get(ext, "")
    mismatch = bool(expected_mime and not real_mime.startswith(expected_mime.rstrip("/")))

    entropy = _calculate_entropy(header)
    mod_time = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    create_time = datetime.datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")

    base = {
        "filename":           Path(filepath).name,
        "path":               filepath,
        "size_bytes":         size,
        "size_human":         _human_size(size),
        "extension":          ext,
        "real_mime":          real_mime,
        "magic_desc":         real_desc,
        "magic_name":         magic_result["name"],
        "magic_mime":         magic_result["mime"],
        "extension_mismatch": mismatch,
        "header_hex":         header[:32].hex(),
        "entropy":            round(entropy, 4),
        "high_entropy":       entropy > 7.0,
        "md5":                md5.hexdigest(),
        "sha256":             sha256.hexdigest(),
        "modified":           mod_time,
        "created":            create_time,
    }

    # Format-specific metadata
    if ext in ["jpg","jpeg","png","bmp","webp","tiff","gif","heic","heif"]:
        base["__exif__"] = _extract_exif(filepath)
        base["__motion__"] = _detect_motion_photo(filepath)

    if ext == "pdf":
        base["__pdf__"] = _extract_pdf_meta(filepath)

    if ext in ["mp3","wav","mp4","avi","mkv","mov","flac","ogg","aac","m4a","m4v","webm","wmv"]:
        base["__media__"] = _extract_media_meta(filepath)

    return base