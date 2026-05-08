"""
Image conversion using Pillow.
Supports: PNG, JPG, JPEG, WebP, BMP, TIFF.
Preserves EXIF metadata where the target format allows.
"""
from PIL import Image


# Formats that support EXIF passthrough in Pillow
_EXIF_FORMATS = {"jpeg", "jpg", "tiff", "webp"}


def convert_image(input_path: str, output_path: str, target_format: str):
    """
    Convert image to target_format.
    target_format: 'png' | 'jpg' | 'webp' | 'bmp' | 'tiff'
    """
    fmt = target_format.lower()
    pillow_fmt = "JPEG" if fmt == "jpg" else fmt.upper()

    with Image.open(input_path) as img:
        # Convert RGBA → RGB for JPEG (JPEG doesn't support alpha)
        if pillow_fmt == "JPEG" and img.mode in ("RGBA", "P", "LA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
            img = background

        # Carry EXIF if possible
        exif_data = img.info.get("exif", b"")

        save_kwargs = {}
        if pillow_fmt == "JPEG":
            save_kwargs["quality"] = 95
            save_kwargs["optimize"] = True
            if exif_data:
                save_kwargs["exif"] = exif_data
        elif pillow_fmt == "WEBP":
            save_kwargs["quality"] = 90
            save_kwargs["method"] = 6
            if exif_data:
                save_kwargs["exif"] = exif_data
        elif pillow_fmt == "PNG":
            save_kwargs["optimize"] = True
        elif pillow_fmt == "TIFF":
            if exif_data:
                save_kwargs["exif"] = exif_data

        img.save(output_path, format=pillow_fmt, **save_kwargs)