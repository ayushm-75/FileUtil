"""
Background replacement.
Replaces transparent pixels in a PNG with a new background.
"""
from PIL import Image
import numpy as np


def replace_background_color(input_png: str, output_path: str, color: tuple):
    """
    Replace transparent areas with a solid color.
    color: (R, G, B)
    """
    fg = Image.open(input_png).convert("RGBA")
    bg = Image.new("RGBA", fg.size, color + (255,))
    combined = Image.alpha_composite(bg, fg)
    combined.convert("RGB").save(output_path)


def replace_background_image(input_png: str, bg_image_path: str, output_path: str):
    """
    Replace transparent areas with another image.
    bg_image is scaled to match input_png size.
    """
    fg = Image.open(input_png).convert("RGBA")
    bg = Image.open(bg_image_path).convert("RGBA")
    bg = bg.resize(fg.size, Image.LANCZOS)
    combined = Image.alpha_composite(bg, fg)
    combined.convert("RGB").save(output_path)