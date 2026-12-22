# PhotoPrinter — Stage 4: vintage monochrome CRT style

This project runs with **no camera or printer**, and later supports Windows webcams and a Raspberry Pi. The printer driver and true background removal are **not yet implemented**.

## Windows PowerShell

Extract the ZIP **into your existing PhotoPrinter directory** (overwrite project `.py` files; keep your `.venv`, `.git` and `sample.jpg`). Then:

```powershell
cd "$HOME\PhotoPrinter"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PHOTO_PRINTER_MODE = "image"
.\.venv\Scripts\python.exe main.py
```

For generated animation, use `"demo"` instead of `"image"`. The image mode reads `sample.jpg` from the project root. If the image isn't there, use `$env:PHOTO_PRINTER_IMAGE = "myphoto.jpg"`.

## Keys

| Key | Function |
|---|---|
| `1` – `6` | Select filter (`4` Floyd–Steinberg by default, `6` vintage monochrome CRT) |
| `V` | Compare Floyd (4) and vintage CRT (6) side by side |
| `U` / `I` | Decrease/increase the CRT effect strength (0..2 in steps of 0.25) |
| `C` | Compare Bayer, Floyd, Receipt style |
| `T` | Compare unadjusted Floyd vs **current tuned** Floyd |
| `A` / `D` | Brightness down/up (step 8) |
| `Z` / `X` | Contrast down/up (step 0.1) |
| `J` / `K` | Sharpness down/up (step 0.2) |
| `W` | Switch saved width 384 ↔ 576 dots |
| `R` | Reset tuning (keep output width) |
| `Space` | Save selected filter as `output/photo_*.png` |
| `Q` / `Esc` | Exit |

Adjustments are shown as exact values in the **PowerShell console**. To judge printed quality, use the PNG saved by Space, not a scaled screen screenshot.

The output width is **exactly** 384 or 576 pixels, preserving the photo's aspect ratio. These are common examples, **not universal print widths**. Later, match your purchased printer's documented printable-dot width.

Note: `C` and `T` control *preview only*. `Space` always saves the **currently selected filter** (number 1–6), without labels. In particular, `T` compares original and tuned Floyd, but saving will use whichever filter is selected.

For a portrait similar to the previously shared reference, start with filter 4, press `T`, and try `X` once or twice (higher contrast), `D` once (brighter), and `K` once (light sharpening). The right panel should change; the left is your baseline. The ideal setting depends on the photo and printer.

The `5` filter adds CLAHE-based contrast, but does **not** delete or whiten the background. Only use portraits you have permission to process or publish. `sample.jpg` and `output/` stay out of Git by the included `.gitignore`.

## GitHub

Once local tests pass:

```powershell
git status
git add main.py config.py video_source.py image_processing.py photo_storage.py requirements.txt README.md .gitignore
git commit -m "Add adjustable receipt photo quality filters"
git push
```

Note: this code package is the complete Stage 3 project. If you have edits on your PC, back up those files or inspect the ZIP before overwriting.

## Vintage B/W TV (filter 6)

Press `6` to apply a subtle blur/echo, horizontal CRT scanlines, varying analog grain,
a tiny luminance flicker, and a soft edge vignette. The result is Floyd–Steinberg
dithered into strictly **black-and-white pixels** suitable for eventual receipt printing.
`U` and `I` change strength (default 1.0), and `V` shows filter 4 vs 6.

Note: a *moving CRT display* can show flicker, while a printed receipt is a still frame;
this project prints only the captured texture. The app does not include a physical
TV border, phosphor glow, or true CRT curvature; those may be added as optional
screen-only effects later.

GitHub: after verifying, use `git add .`, `git commit -m "Add vintage CRT receipt filter"`, `git push`.
