"""Analog monochrome CRT-inspired styling at printable pixel size.

This is a visual *approximation*, not an emulation of an analog NTSC/PAL signal.
Return grayscale uint8; the caller can dither it to a 1-bit receipt image.
"""
import cv2
import numpy as np

from functools import lru_cache

@lru_cache(maxsize=16)
def _vignette(h, w, intensity):
    """Cache CRT edge shading for a fixed size and intensity."""
    yy = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None, :]

    shade = np.clip(
        1.0 - 0.075 * intensity * (xx**2 + yy**2),
        0.7,
        1.0
    )
    return shade

def analog_crt(gray: np.ndarray, intensity: float = 1.0, frame_index: int = 0) -> np.ndarray:
    """Apply slight defocus, signal echo, scanlines, flicker and analog grain.

    intensity=0 returns an unchanged copy. The noise varies between video frames
    but is reproducible for a given frame_index, so a saved snapshot matches preview.
    """
    intensity = float(np.clip(intensity, 0.0, 2.0))
    if intensity == 0.0:
        return gray.copy()

    h, w = gray.shape
    img = gray.astype(np.float32)

    # Old CRT focus: slight diffusion and faint horizontal signal echo.
    softened = cv2.GaussianBlur(gray, (0, 0), 0.55 + 0.40 * intensity)
    img = (1.0 - 0.16 * intensity) * img + (0.16 * intensity) * softened
    shift = max(1, round(1.5 * intensity))
    echo = np.empty_like(img)
    echo[:, :shift] = img[:, :1]
    echo[:, shift:] = img[:, :-shift]
    img = img * (1 - 0.065 * intensity) + echo * (0.065 * intensity)

    # Horizontal CRT scanlines spaced every four print pixels.
    # A limited dip preserves facial detail after Floyd–Steinberg dithering.
    lines = (np.arange(h) % 4 == 0)
    img[lines] *= (1.0 - 0.25 * intensity)

    # Mild luminance fluctuation and film-like monochrome interference.
    img *= 1.0 + 0.018 * intensity * np.sin(frame_index * 0.25)
    noise = np.random.default_rng(431 + int(frame_index)).normal(
        0.0, 5.0 * intensity, (h, w)
    ).astype(np.float32)
    img += noise

    # Gentle edge shading (CRT screen falloff). No black rounded TV border:
    # this is intended to be printed as a portrait on receipt paper.
    img *= _vignette(h, w, intensity)

    return np.clip(img, 0, 255).astype(np.uint8)
