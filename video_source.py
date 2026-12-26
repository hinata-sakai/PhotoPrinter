"""Video input: generated animation, a still image, or attached camera."""
import cv2
import numpy as np


def fit_to_canvas(frame, width, height):
    """Letterbox a camera frame without distorting its aspect ratio."""
    h, w = frame.shape[:2]
    scale = min(width / w, height / h)
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    method = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    resized = cv2.resize(frame, (new_w, new_h), interpolation=method)
    canvas = np.full((height, width, 3), 255, dtype=np.uint8)
    x = (width - new_w) // 2
    y = (height - new_h) // 2
    canvas[y:y + new_h, x:x + new_w] = resized
    return canvas


def demo_frame(frame_count, width, height):
    gradient = np.linspace(0, 255, width, dtype=np.uint8)
    gray = np.tile(gradient, (height, 1))
    frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    cx = 60 + (frame_count * 4) % max(1, width - 120)
    cv2.circle(frame, (cx, height // 2), 55, (30, 100, 255), -1)
    cv2.rectangle(frame, (80, height - 150), (230, height - 60),
                  (30, 30, 30), -1)
    cv2.putText(frame, "PhotoPrinter TEST", (100, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    return frame


class VideoSource:
    def __init__(self, mode, width, height, image_path):
        if mode not in {"demo", "camera", "image"}:
            raise ValueError("PHOTO_PRINTER_MODE must be demo, camera, or image")
        self.mode = mode
        self.width = width
        self.height = height
        self.cap = None
        self.picam2 = None
        self.still = None
        if mode == "camera":
            try:
                from picamera2 import Picamera2
            except ImportError:
                self.cap = cv2.VideoCapture(0)
                if not self.cap.isOpened():
                    raise RuntimeError("Camera could not be opened.")
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            else:
                self.picam2 = Picamera2()
                config = self.picam2.create_video_configuration(
                    main={"size": (width, height), "format": "RGB888"},
                    buffer_count=4
                )
                self.picam2.configure(config)
                self.picam2.start()
        elif mode == "image":
            if not image_path.is_file():
                raise FileNotFoundError(f"Image not found: {image_path}")
            # np.fromfile + imdecode supports Japanese characters in Windows paths.
            data = np.fromfile(str(image_path), dtype=np.uint8)
            self.still = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if self.still is None:
                raise ValueError(f"Could not decode image: {image_path}")
            # Preserve portrait detail. Limit giant photos for responsive previews.
            h, w = self.still.shape[:2]
            if max(h, w) > 1600:
                scale = 1600 / max(h, w)
                self.still = cv2.resize(
                    self.still, (max(1, round(w * scale)), max(1, round(h * scale))),
                    interpolation=cv2.INTER_AREA
                )

    def read(self, frame_count):
        if self.mode == "demo":
            return demo_frame(frame_count, self.width, self.height)
        if self.mode == "image":
            return self.still.copy()
        if self.picam2 is not None:
            frame = self.picam2.capture_array("main")
            return fit_to_canvas(frame, self.width, self.height)
        ok, frame = self.cap.read()
        if not ok:
            return None
        return fit_to_canvas(frame, self.width, self.height)

    def close(self):
        if self.cap is not None:
            self.cap.release()
        if self.picam2 is not None:
            self.picam2.stop()
            self.picam2.close()
