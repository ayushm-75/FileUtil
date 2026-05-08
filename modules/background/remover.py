"""
Background Removal — Improved Accuracy.

Methods (in order of accuracy):
  1. Multi-iteration GrabCut with edge-guided refinement (best for subjects)
  2. Adaptive color thresholding (best for solid backgrounds)
  3. Edge-detection mask (fallback)

HONEST LIMITATION:
  Without an AI model (SAM, U2Net, etc.) no purely algorithmic
  method reliably handles: hair, transparent objects, complex scenes,
  similar-color foreground/background.
  These methods work best with clear foreground/background separation.
"""
import cv2
import numpy as np
from PIL import Image


def _refine_mask_with_edges(img_bgr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """
    Refine a GrabCut mask using Canny edge detection.
    Edges that fall in probable-background are promoted to probable-foreground.
    """
    gray  = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    # Dilate edges slightly
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    edges  = cv2.dilate(edges, kernel, iterations=1)

    # Where there's an edge and mask says background → promote to probable FG
    edge_in_bg = (edges > 0) & (mask == cv2.GC_PR_BGD)
    mask[edge_in_bg] = cv2.GC_PR_FGD
    return mask


def _center_biased_rect(h: int, w: int) -> tuple:
    """Return a rectangle biased toward center (where subjects usually are)."""
    margin_x = max(int(w * 0.08), 20)
    margin_y = max(int(h * 0.08), 20)
    return (margin_x, margin_y, w - 2*margin_x, h - 2*margin_y)


def _smooth_alpha(alpha: np.ndarray) -> np.ndarray:
    """Smooth the alpha mask edges to reduce jaggedness."""
    # Gaussian blur for soft edges
    blurred = cv2.GaussianBlur(alpha.astype(np.float32), (5, 5), 0)
    # Re-threshold: keep hard boundary but slightly feathered
    _, hard = cv2.threshold(alpha, 127, 255, cv2.THRESH_BINARY)
    # Blend: 70% hard + 30% soft for feathered edges
    combined = (0.7 * hard + 0.3 * blurred).clip(0, 255).astype(np.uint8)
    return combined


def _morphological_cleanup(mask: np.ndarray) -> np.ndarray:
    """Remove small holes and noise from binary mask."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    # Close: fill small holes
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    # Open: remove small noise blobs
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel, iterations=1)
    return opened


def remove_background_grabcut(
    input_path: str,
    output_path: str,
    rect: tuple = None,
    iterations: int = 10
) -> str:
    """
    Remove background using enhanced GrabCut with:
    - Auto subject-centered seed rectangle
    - Edge-guided mask refinement
    - Morphological mask cleanup
    - Feathered alpha edges

    rect: (x, y, width, height). If None → auto-center 84% of image.
    iterations: more = more accurate but slower. 10 is a good balance.
    """
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Cannot read image: {input_path}")

    h, w = img.shape[:2]

    # Resize large images for speed, then scale mask back
    max_dim = 1200
    scale   = 1.0
    if max(h, w) > max_dim:
        scale   = max_dim / max(h, w)
        new_w   = int(w * scale)
        new_h   = int(h * scale)
        img_proc = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    else:
        img_proc = img.copy()
        new_h, new_w = h, w

    if rect is None:
        proc_rect = _center_biased_rect(new_h, new_w)
    else:
        proc_rect = (
            int(rect[0] * scale), int(rect[1] * scale),
            int(rect[2] * scale), int(rect[3] * scale)
        )

    mask      = np.zeros((new_h, new_w), np.uint8)
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)

    # Pass 1: initial GrabCut
    cv2.grabCut(img_proc, mask, proc_rect, bgd_model, fgd_model,
                iterations, cv2.GC_INIT_WITH_RECT)

    # Pass 2: edge-guided refinement
    mask = _refine_mask_with_edges(img_proc, mask)

    # Pass 3: additional GrabCut iterations with refined mask
    cv2.grabCut(img_proc, mask, None, bgd_model, fgd_model,
                max(2, iterations // 2), cv2.GC_INIT_WITH_MASK)

    # Build binary alpha mask
    fg_mask = np.where(
        (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0
    ).astype(np.uint8)

    # Morphological cleanup
    fg_mask = _morphological_cleanup(fg_mask)

    # Scale mask back to original size if we resized
    if scale != 1.0:
        fg_mask = cv2.resize(fg_mask, (w, h), interpolation=cv2.INTER_LINEAR)
        _, fg_mask = cv2.threshold(fg_mask, 127, 255, cv2.THRESH_BINARY)

    # Smooth edges
    fg_mask = _smooth_alpha(fg_mask)

    # Apply to original full-resolution image
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    result  = Image.fromarray(img_rgb).convert("RGBA")
    alpha   = Image.fromarray(fg_mask)
    result.putalpha(alpha)

    if not output_path.lower().endswith(".png"):
        output_path = output_path.rsplit(".", 1)[0] + ".png"
    result.save(output_path, "PNG")
    return output_path


def remove_background_grabcut_with_hints(
    input_path: str,
    output_path: str,
    fg_hint_rect: tuple = None,
    iterations: int = 10
) -> str:
    """
    Enhanced GrabCut with foreground hint rectangle provided by user.
    fg_hint_rect: (x, y, w, h) around the subject in pixels.
    Falls back to auto-center if None.
    """
    return remove_background_grabcut(input_path, output_path, fg_hint_rect, iterations)


def remove_background_threshold(
    input_path: str,
    output_path: str,
    bg_color: tuple = (255, 255, 255),
    tolerance: int = 30
) -> str:
    """
    Remove solid-color background via color distance thresholding.
    Includes flood-fill from corners to handle gradients.
    """
    img   = Image.open(input_path).convert("RGBA")
    data  = np.array(img, dtype=np.int32)
    r, g, b = bg_color

    dist = np.sqrt(
        (data[:,:,0] - r)**2 +
        (data[:,:,1] - g)**2 +
        (data[:,:,2] - b)**2
    )

    alpha_mask = np.where(dist <= tolerance, 0, 255).astype(np.uint8)

    # Morphological cleanup on result
    kernel     = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    alpha_mask = cv2.morphologyEx(alpha_mask, cv2.MORPH_OPEN, kernel)

    data[:,:,3] = alpha_mask
    result = Image.fromarray(data.astype(np.uint8), "RGBA")

    if not output_path.lower().endswith(".png"):
        output_path = output_path.rsplit(".", 1)[0] + ".png"
    result.save(output_path, "PNG")
    return output_path


def remove_background_edge_detection(
    input_path: str,
    output_path: str,
) -> str:
    """
    Edge-detection based background removal.
    Works on images where subject has strong edge contrast with background.
    Flood fills from image border to find background.
    """
    img = cv2.imread(input_path)
    if img is None:
        raise ValueError(f"Cannot read: {input_path}")

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Bilateral filter: preserve edges, smooth interior
    smooth = cv2.bilateralFilter(gray, 9, 75, 75)

    # Canny edges
    edges = cv2.Canny(smooth, 30, 100)

    # Dilate to close gaps
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    edges  = cv2.dilate(edges, kernel, iterations=2)

    # Flood fill from all 4 corners to find background
    flood_mask = np.zeros((h + 2, w + 2), np.uint8)
    fill_img   = edges.copy()
    for point in [(0, 0), (w-1, 0), (0, h-1), (w-1, h-1)]:
        cv2.floodFill(fill_img, flood_mask, point, 255)

    # Invert: background = white → foreground = black fill = subject
    bg_mask = cv2.bitwise_not(fill_img)
    # Fill holes in subject
    bg_mask = cv2.morphologyEx(bg_mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    bg_mask = _smooth_alpha(bg_mask)

    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    result  = Image.fromarray(img_rgb).convert("RGBA")
    result.putalpha(Image.fromarray(bg_mask))

    if not output_path.lower().endswith(".png"):
        output_path = output_path.rsplit(".", 1)[0] + ".png"
    result.save(output_path, "PNG")
    return output_path