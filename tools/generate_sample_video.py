"""Generate a synthetic traffic video for testing YOLO detection.

Creates ``videos/test_traffic.mp4`` (640x480, ~15 s): a top-down
4-way intersection with coloured vehicle rectangles driving through
each lane. The rectangles are big and high-contrast so they are easy
to see; note that YOLOv8 was trained on real vehicles, so toy /
drawn rectangles are mainly useful for pipeline smoke tests and ROI
calibration, not for measuring detection accuracy (guide section 21).

Usage::

    python tools/generate_sample_video.py [--output videos/test_traffic.mp4]
                                          [--seconds 15] [--fps 20]
"""

import argparse
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import FRAME_HEIGHT, FRAME_WIDTH, LANE_REGIONS  # noqa: E402

LANE_COLOURS = {
    "NORTH": (0, 165, 255),
    "EAST": (255, 0, 0),
    "SOUTH": (0, 255, 0),
    "WEST": (255, 0, 255),
}

# (direction, start offset along the lane, speed px/frame, vehicle size)
LANES = [
    ("NORTH", "vertical", 3),
    ("EAST", "horizontal", 4),
    ("SOUTH", "vertical", 3),
    ("WEST", "horizontal", 4),
]


def draw_frame(frame_index):
    """Draw one frame of the synthetic intersection."""
    frame = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)
    frame[:] = (40, 40, 40)
    cv2.rectangle(frame, (220, 0), (420, 480), (70, 70, 70), -1)
    cv2.rectangle(frame, (0, 160), (640, 320), (70, 70, 70), -1)

    # NORTH/SOUTH lanes: vehicles move vertically inside x 220-420.
    for i, (direction, axis, speed) in enumerate(LANES):
        x1, y1, x2, y2 = LANE_REGIONS[direction]
        colour = LANE_COLOURS[direction]
        for k in range(3):
            span = (y2 - y1) if axis == "vertical" else (x2 - x1)
            pos = (frame_index * speed + k * span // 3 + i * 40) % span
            if axis == "vertical":
                vx, vy = x1 + 20 + (k % 2) * 90, y1 + pos
                w, h = 50, 28
            else:
                vx, vy = x1 + pos, y1 + 20 + (k % 2) * 90
                w, h = 50, 28
            vx = min(vx, x2 - w - 2)
            vy = min(vy, y2 - h - 2)
            cv2.rectangle(frame, (vx, vy), (vx + w, vy + h), colour, -1)
            cv2.rectangle(frame, (vx, vy), (vx + w, vy + h),
                          (255, 255, 255), 1)

    for direction, (x1, y1, x2, y2) in LANE_REGIONS.items():
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 0), 2)
        cv2.putText(frame, direction, (x1 + 5, y1 + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    return frame


def generate_video(output, seconds=15, fps=20):
    """Write the synthetic video; return (path, frame_count)."""
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output, fourcc, fps, (FRAME_WIDTH, FRAME_HEIGHT))
    if not writer.isOpened():
        raise RuntimeError(f"Could not open video writer for {output!r}")
    total = int(seconds * fps)
    for i in range(total):
        writer.write(draw_frame(i))
    writer.release()
    return output, total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="videos/test_traffic.mp4")
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--fps", type=int, default=20)
    args = parser.parse_args()

    path, frames = generate_video(args.output, args.seconds, args.fps)
    size_kb = os.path.getsize(path) // 1024
    print(f"[OK] Wrote {path} ({frames} frames, "
          f"{args.seconds} s @ {args.fps} fps, {size_kb} KB)")


if __name__ == "__main__":
    main()
