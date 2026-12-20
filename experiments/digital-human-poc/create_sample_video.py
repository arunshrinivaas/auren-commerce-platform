"""Create a permitted guided-video test clip from AUREN studio model photos."""

from __future__ import annotations

from pathlib import Path
import cv2
import numpy as np

POC_DIR = Path(__file__).resolve().parent
REPO_ROOT = POC_DIR.parents[1]
OUT_DIR = POC_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SOURCE_IMAGES = [
    REPO_ROOT / "frontend/public/images/products/double-pleated-wool-trouser/front.jpg",
    REPO_ROOT / "frontend/public/images/products/double-pleated-wool-trouser/angle.jpg",
    REPO_ROOT / "frontend/public/images/products/double-pleated-wool-trouser/editorial.jpg",
    REPO_ROOT / "frontend/public/images/products/fine-merino-crewneck/front.jpg",
]


def main() -> None:
    width, height, fps = 720, 960, 15
    out_path = OUT_DIR / "sample_guided_video.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_path), fourcc, fps, (width, height))

    for img_path in SOURCE_IMAGES:
        img = cv2.imread(str(img_path))
        if img is None:
            raise FileNotFoundError(f"Missing permitted studio image: {img_path}")
        # Letterbox/fit preserving aspect ratio onto warm studio canvas
        h, w = img.shape[:2]
        scale = min(width / w, height / h)
        nw, nh = int(w * scale), int(h * scale)
        resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
        canvas = np.full((height, width, 3), (235, 240, 245), dtype=np.uint8)
        y0 = (height - nh) // 2
        x0 = (width - nw) // 2
        canvas[y0 : y0 + nh, x0 : x0 + nw] = resized

        # Write 22 frames (~1.5s) per studio angle with subtle handheld camera micro-motion
        for f_idx in range(22):
            dx = int(round(3 * np.sin(f_idx * 0.3)))
            M = np.float32([[1, 0, dx], [0, 1, 0]])
            shifted = cv2.warpAffine(canvas, M, (width, height), borderMode=cv2.BORDER_REPLICATE)
            writer.write(shifted)

    writer.release()
    print(f"Created permitted sample video: {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
