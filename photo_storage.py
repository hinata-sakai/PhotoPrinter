"""Save processed pictures locally (not pushed to GitHub)."""
from datetime import datetime
from PIL import Image


def save_photo(image, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = datetime.now().strftime("photo_%Y%m%d_%H%M%S_%f.png")
    target = output_dir / filename
    Image.fromarray(image).save(target)
    return target
