"""Print-size-aware monochrome image processing, shared by Windows and Pi.

Print-ready output is an 8-bit single-channel NumPy array. Dithered output
contains only 0 and 255. Preview overlays must NOT be added to this array.
"""
from dataclasses import dataclass, replace

import cv2
import numpy as np
from PIL import Image
from crt_effect import analog_crt

FILTER_NAMES = {
    1: "Grayscale",
    2: "Pixel art",
    3: "Bayer dither",
    4: "Floyd-Steinberg",
    5: "Receipt portrait",
    6: "Vintage B/W TV",
}
PRINT_WIDTHS = (384, 576)  # Examples only: match the real printer's printable dots.

_BAYER = np.array([
    [0, 48, 12, 60, 3, 51, 15, 63],
    [32, 16, 44, 28, 35, 19, 47, 31],
    [8, 56, 4, 52, 11, 59, 7, 55],
    [40, 24, 36, 20, 43, 27, 39, 23],
    [2, 50, 14, 62, 1, 49, 13, 61],
    [34, 18, 46, 30, 33, 17, 45, 29],
    [10, 58, 6, 54, 9, 57, 5, 53],
    [42, 26, 38, 22, 41, 25, 37, 21],
], dtype=np.float32)


@dataclass(frozen=True)
class ImageSettings:
    brightness: int = 0             # -80 .. +80
    contrast: float = 1.0           # 0.6 .. 2.0
    sharpen: float = 0.0            # 0.0 .. 1.5
    print_width: int = 384          # output resolution in dots
    crt_intensity: float = 1.0      # 0.0 .. 2.0


def _gray_at_print_width(frame, width):
    """Resize BEFORE dithering; preserve aspect ratio, no forced crop."""
    if frame.ndim == 2:
        gray = frame
    else:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if w <= 0 or h <= 0:
        raise ValueError("Empty frame")
    target_height = max(1, int(round(h * width / w)))
    method = cv2.INTER_AREA if width < w else cv2.INTER_CUBIC
    return cv2.resize(gray, (width, target_height), interpolation=method)


def _tune(gray, settings):
    """Contrast and brightness, then optional unsharp masking."""
    adjusted = (gray.astype(np.float32) - 127.5) * settings.contrast
    adjusted += 127.5 + settings.brightness
    adjusted = np.clip(adjusted, 0, 255)
    if settings.sharpen > 0:
        blurred = cv2.GaussianBlur(adjusted, (0, 0), 0.85)
        adjusted = np.clip(adjusted + settings.sharpen * (adjusted - blurred), 0, 255)
    return adjusted.astype(np.uint8)


def _bayer(gray):
    h, w = gray.shape
    thresholds = (_BAYER + 0.5) * (255 / 64)
    tiled = np.tile(thresholds, ((h + 7) // 8, (w + 7) // 8))[:h, :w]
    return np.where(gray.astype(np.float32) >= tiled, 255, 0).astype(np.uint8)


def _floyd_steinberg(gray):
    binary = Image.fromarray(gray).convert(
        "1", dither=Image.Dither.FLOYDSTEINBERG
    )
    return np.asarray(binary).astype(np.uint8) * 255


def apply_filter(frame, filter_id, settings=None, *, baseline=False, frame_index=0):
    """Return processed pixels at exact printer width.

    baseline=True disables user tuning for a meaningful filter-4 A/B comparison.
    """
    if settings is None:
        settings = ImageSettings()
    if baseline:
        settings = replace(settings, brightness=0, contrast=1.0, sharpen=0.0)
    gray = _gray_at_print_width(frame, settings.print_width)
    gray = _tune(gray, settings)

    if filter_id == 1:
        return gray
    if filter_id == 2:
        h, w = gray.shape
        small = cv2.resize(gray, (max(1, w // 8), max(1, h // 8)),
                           interpolation=cv2.INTER_AREA)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
    if filter_id == 3:
        return _bayer(gray)
    if filter_id == 4:
        return _floyd_steinberg(gray)
    if filter_id == 5:
        # Additional local contrast before Floyd–Steinberg. No background segmentation.
        local = cv2.createCLAHE(clipLimit=1.7, tileGridSize=(8, 8)).apply(gray)
        local = np.clip((local.astype(np.float32) - 127.5) * 1.12 + 131,
                        0, 255).astype(np.uint8)
        return _floyd_steinberg(local)
    if filter_id == 6:
        # CRT-like tone + Floyd dither for a real monochrome receipt.
        crt_gray = analog_crt(gray, settings.crt_intensity, frame_index=frame_index)
        return _floyd_steinberg(crt_gray)
    raise ValueError(f"Unknown filter: {filter_id}")
