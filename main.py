
import os
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

# 実行モード
# demo   : カメラなしでテスト
# camera : USBカメラ・内蔵カメラ
MODE = os.getenv("PHOTO_PRINTER_MODE", "demo")

WIDTH = 640
HEIGHT = 480

# 保存先フォルダ
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

# ディザリング用8x8行列
BAYER = np.array([
    [0, 48, 12, 60, 3, 51, 15, 63],
    [32, 16, 44, 28, 35, 19, 47, 31],
    [8, 56, 4, 52, 11, 59, 7, 55],
    [40, 24, 36, 20, 43, 27, 39, 23],
    [2, 50, 14, 62, 1, 49, 13, 61],
    [34, 18, 46, 30, 33, 17, 45, 29],
    [10, 58, 6, 54, 9, 57, 5, 53],
    [42, 26, 38, 22, 41, 25, 37, 21]
], dtype=np.float32)


def generate_demo_frame(frame_count):
    """カメラの代わりに動くテスト映像を生成"""

    gradient = np.linspace(
        0, 255, WIDTH, dtype=np.uint8
    )

    gray = np.tile(gradient, (HEIGHT, 1))
    frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    # 左右に動く円
    x = 60 + (frame_count * 4) % (WIDTH - 120)

    cv2.circle(
        frame, (x, 240), 55,
        (30, 100, 255), -1
    )

    cv2.rectangle(
        frame, (80, 330), (230, 420),
        (30, 30, 30), -1
    )

    cv2.putText(
        frame, "PhotoPrinter TEST",
        (100, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        1, (255, 255, 255), 2
    )

    return frame


def apply_filter(frame, filter_id):
    """画像に指定されたフィルターを適用"""

    gray = cv2.cvtColor(
        frame, cv2.COLOR_BGR2GRAY
    )

    if filter_id == 1:
        # 白黒写真
        return gray

    elif filter_id == 2:
        # ドット絵風
        h, w = gray.shape

        small = cv2.resize(
            gray,
            (max(1, w // 8), max(1, h // 8)),
            interpolation=cv2.INTER_AREA
        )

        return cv2.resize(
            small, (w, h),
            interpolation=cv2.INTER_NEAREST
        )

    elif filter_id == 3:
        # レシート印刷向けのディザリング
        h, w = gray.shape

        thresholds = (BAYER + 0.5) * (255 / 64)

        tiled = np.tile(
            thresholds,
            ((h + 7) // 8, (w + 7) // 8)
        )[:h, :w]

        return np.where(
            gray.astype(np.float32) >= tiled,
            255, 0
        ).astype(np.uint8)

    return gray


def save_photo(image):
    """現在の加工画像を保存"""

    filename = datetime.now().strftime(
        "photo_%Y%m%d_%H%M%S_%f.png"
    )

    path = OUTPUT_DIR / filename

    if cv2.imwrite(str(path), image):
        print(f"写真を保存しました: {path}")
    else:
        print("写真の保存に失敗しました")


def main():
    filter_id = 1
    frame_count = 0

    cap = None

    if MODE == "camera":
        cap = cv2.VideoCapture(0)

        if not cap.isOpened():
            raise RuntimeError(
                "カメラを起動できませんでした"
            )

    print("PhotoPrinter 起動")
    print("1: 白黒")
    print("2: ドット絵")
    print("3: レシート風")
    print("SPACE: 写真保存")
    print("Q: 終了")

    try:
        while True:

            if MODE == "demo":
                frame = generate_demo_frame(frame_count)

            else:
                ret, frame = cap.read()

                if not ret:
                    print("映像取得失敗")
                    break

            # 画像加工
            processed = apply_filter(
                frame, filter_id
            )

            # プレビュー用画像
            preview = cv2.cvtColor(
                processed, cv2.COLOR_GRAY2BGR
            )

            # 操作説明をプレビューに表示
            cv2.rectangle(
                preview, (0, 0),
                (WIDTH, 35), (40, 40, 40), -1
            )

            cv2.putText(
                preview,
                f"FILTER: {filter_id} | 1-3: Change | SPACE: Save | Q: Quit",
                (10, 23),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48, (255, 255, 255), 1
            )

            cv2.imshow("PhotoPrinter", preview)

            key = cv2.waitKey(30) & 0xFF

            if key == ord("1"):
                filter_id = 1

            elif key == ord("2"):
                filter_id = 2

            elif key == ord("3"):
                filter_id = 3

            elif key == 32:
                save_photo(processed)

            elif key == ord("q"):
                break

            frame_count += 1

    finally:
        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
