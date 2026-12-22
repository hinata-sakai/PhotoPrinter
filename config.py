"""Cross-platform settings for PhotoPrinter."""
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
WIDTH = 640
HEIGHT = 480
MODE = os.getenv("PHOTO_PRINTER_MODE", "demo").strip().lower()
IMAGE_PATH = Path(os.getenv("PHOTO_PRINTER_IMAGE", "sample.jpg"))
if not IMAGE_PATH.is_absolute():
    IMAGE_PATH = PROJECT_DIR / IMAGE_PATH
OUTPUT_DIR = PROJECT_DIR / "output"
