
import os
import cv2
import numpy as np

MODE = os.getenv("PHOTO_PRINTER_MODE", "demo")

cap = None

if MODE == "camera":
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        raise RuntimeError("カメラを起動できません")

frame_count = 0

try:
    while True:
        if MODE == "demo":
            # カメラの代わりにテスト映像を生成
            frame = np.full(
                (480, 640, 3), 255, dtype=np.uint8
            )

            x = 50 + (frame_count * 4) % 540

            cv2.circle(
                frame, (x, 240), 50,
                (255, 0, 0), -1
            )

            cv2.putText(
                frame, "PhotoPrinter TEST",
                (100, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                1, (0, 0, 0), 2
            )

        else:
            ret, frame = cap.read()

            if not ret:
                break

        # リアルタイム白黒加工
        gray = cv2.cvtColor(
            frame, cv2.COLOR_BGR2GRAY
        )

        cv2.imshow("PhotoPrinter", gray)

        frame_count += 1

        # Qキーで終了
        if cv2.waitKey(30) & 0xFF == ord("q"):
            break

finally:
    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()
