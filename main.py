"""PhotoPrinter: live filter tuning and A/B evaluation before thermal printing."""
from dataclasses import replace
import cv2

from config import HEIGHT, IMAGE_PATH, MODE, OUTPUT_DIR, WIDTH
from image_processing import FILTER_NAMES, PRINT_WIDTHS, ImageSettings, apply_filter
from photo_storage import save_photo
from video_source import VideoSource
from time import perf_counter

WINDOW_NAME = "PhotoPrinter"


def _annotate(gray, label):
    """Display caption only; never put it into saved pixels."""
    view = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(view, (0, 0), (view.shape[1], 32), (28, 28, 28), -1)
    cv2.putText(view, label, (8, 22), cv2.FONT_HERSHEY_SIMPLEX,
                0.54, (255, 255, 255), 1, cv2.LINE_AA)
    return view


def _panel(gray, label, width=350):
    """Scale only PREVIEW, preserving white/black pixel edges."""
    h, w = gray.shape
    shown_h = max(1, round(h * width / w))
    resized = cv2.resize(gray, (width, shown_h), interpolation=cv2.INTER_NEAREST)
    return _annotate(resized, label)


def _side_by_side(panels):
    """Pad panels to equal height, retaining their aspect ratio."""
    height = max(p.shape[0] for p in panels)
    padded = []
    for panel in panels:
        pad = height - panel.shape[0]
        if pad:
            panel = cv2.copyMakeBorder(panel, 0, pad, 0, 0,
                                       cv2.BORDER_CONSTANT, value=(255, 255, 255))
        padded.append(panel)
    return cv2.hconcat(padded)


def _preview(frame, selected, settings, view_mode, frame_index):
    if view_mode == "compare":
        panels = [
            _panel(apply_filter(frame, i, settings, frame_index=frame_index), f"{i} {FILTER_NAMES[i]}")
            for i in (3, 4, 5)
        ]
        return _side_by_side(panels)

    if view_mode == "ab":
        base = apply_filter(frame, 4, settings, baseline=True, frame_index=frame_index)
        tuned = apply_filter(frame, 4, settings, frame_index=frame_index)
        return _side_by_side([
            _panel(base, "Floyd: original"),
            _panel(tuned, "Floyd: adjusted")
        ])

    if view_mode == "crt_compare":
        original = apply_filter(frame, 4, settings, frame_index=frame_index)
        retro = apply_filter(frame, 6, settings, frame_index=frame_index)
        return _side_by_side([
            _panel(original, "4 Floyd-Steinberg"),
            _panel(retro, "6 Vintage B/W TV")
        ])


    # Use a smaller processing width for live CRT preview only.
    # Saved photos still use the original print_width.
    preview_settings = settings

    if selected == 6:
        preview_settings = replace(
            settings,
            print_width=256
        )

    processed = apply_filter(
        frame,
        selected,
        preview_settings,
        frame_index=frame_index
    )

    label = f"{selected} {FILTER_NAMES[selected]}"

    return _panel(
        processed,
        label,
        width=min(settings.print_width, 720)
    )



def _status(settings, selected, view_mode):
    return (f"Filter={selected}  View={view_mode}  "
            f"Brightness={settings.brightness:+d}  Contrast={settings.contrast:.1f}  "
            f"Sharpness={settings.sharpen:.1f}  CRT={settings.crt_intensity:.2f}  "
            f"Print={settings.print_width} dots")


def main():
    source = VideoSource(MODE, WIDTH, HEIGHT, IMAGE_PATH)
    filter_id = 4  # Previously preferred by the user.
    settings = ImageSettings()
    view_mode = "single"
    frame_count = 0
    fps_start = perf_counter()
    fps_frames = 0
    current_fps = 0.0

    print("PhotoPrinter stage 4 | mode:", MODE)
    print("1-6 filter | C: compare 3/4/5 | T: original vs adjusted Floyd")
    print("V: compare Floyd vs Vintage B/W TV | U/I: CRT intensity -/+")
    print("A/D: brightness -/+  | Z/X: contrast -/+  | J/K: sharpness -/+")
    print("W: 384/576-dot output width | R: reset | Space: save | Q/Esc: exit")
    print(_status(settings, filter_id, view_mode))

    try:
        while True:
            frame = source.read(frame_count)
            if frame is None:
                print("Camera frame unavailable.")
                break


            image = _preview(frame, filter_id, settings, view_mode, frame_count)

            # FPS display overlay (preview only)
            h = image.shape[0]
            cv2.rectangle(image, (0, h - 30), (150, h), (20, 20, 20), -1)
            cv2.putText(
                image, f"FPS: {current_fps:.1f}",
                (8, h - 9),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (255, 255, 255), 1, cv2.LINE_AA
            )

            cv2.imshow(WINDOW_NAME, image)
            key = cv2.waitKey(30) & 0xFF

            # Measure FPS over approximately 2 seconds
            fps_frames += 1
            elapsed = perf_counter() - fps_start

            if elapsed >= 2.0:
                current_fps = fps_frames / elapsed
                print(
                    f"[FPS] Filter={filter_id} "
                    f"Width={settings.print_width} "
                    f"View={view_mode} "
                    f"FPS={current_fps:.1f}"
                )
                fps_start = perf_counter()
                fps_frames = 0

            changed = False
            if ord("1") <= key <= ord("6"):
                filter_id = key - ord("0")
                view_mode = "single"
                changed = True
            elif key in (ord("c"), ord("C")):
                view_mode = "single" if view_mode == "compare" else "compare"
                changed = True
            elif key in (ord("t"), ord("T")):
                view_mode = "single" if view_mode == "ab" else "ab"
                changed = True
            elif key in (ord("v"), ord("V")):
                view_mode = "single" if view_mode == "crt_compare" else "crt_compare"
                changed = True
            elif key in (ord("u"), ord("U")):
                settings = replace(settings, crt_intensity=round(max(0.0, settings.crt_intensity - 0.25), 2))
                changed = True
            elif key in (ord("i"), ord("I")):
                settings = replace(settings, crt_intensity=round(min(2.0, settings.crt_intensity + 0.25), 2))
                changed = True
            elif key in (ord("a"), ord("A")):
                settings = replace(settings, brightness=max(-80, settings.brightness - 8))
                changed = True
            elif key in (ord("d"), ord("D")):
                settings = replace(settings, brightness=min(80, settings.brightness + 8))
                changed = True
            elif key in (ord("z"), ord("Z")):
                settings = replace(settings, contrast=round(max(0.6, settings.contrast - 0.1), 1))
                changed = True
            elif key in (ord("x"), ord("X")):
                settings = replace(settings, contrast=round(min(2.0, settings.contrast + 0.1), 1))
                changed = True
            elif key in (ord("j"), ord("J")):
                settings = replace(settings, sharpen=round(max(0.0, settings.sharpen - 0.2), 1))
                changed = True
            elif key in (ord("k"), ord("K")):
                settings = replace(settings, sharpen=round(min(1.5, settings.sharpen + 0.2), 1))
                changed = True
            elif key in (ord("w"), ord("W")):
                next_width = PRINT_WIDTHS[1] if settings.print_width == PRINT_WIDTHS[0] else PRINT_WIDTHS[0]
                settings = replace(settings, print_width=next_width)
                changed = True
            elif key in (ord("r"), ord("R")):
                settings = ImageSettings(print_width=settings.print_width)
                changed = True
            elif key == 32:
                photo = apply_filter(frame, filter_id, settings, frame_index=frame_count)
                path = save_photo(photo, OUTPUT_DIR)
                print(f"Saved {photo.shape[1]}x{photo.shape[0]} PNG: {path}")
            elif key in (ord("q"), ord("Q"), 27):
                break

            if changed:
                print(_status(settings, filter_id, view_mode))
                fps_start = perf_counter()
                fps_frames = 0
                current_fps = 0.0
            frame_count += 1
    except KeyboardInterrupt:
        print("Stopped with Ctrl+C")
    finally:
        source.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
