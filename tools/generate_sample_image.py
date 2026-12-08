"""Generate a synthetic test image (single frame) of the intersection.

Creates ``videos/test_traffic.jpg`` (640x480): the same top-down
4-way intersection used by the video generator, with one frame of
vehicles in each lane. Useful for quickly checking ROI calibration
and for the report/presentation screenshots without playing a video.

Usage::

    python tools/generate_sample_image.py [--output videos/test_traffic.jpg]
"""

import argparse
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.generate_sample_video import draw_frame  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="videos/test_traffic.jpg")
    args = parser.parse_args()

    frame = draw_frame(10)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    cv2.imwrite(args.output, frame)
    size_kb = os.path.getsize(args.output) // 1024
    print(f"[OK] Wrote {args.output} "
          f"({frame.shape[1]}x{frame.shape[0]}, {size_kb} KB)")


if __name__ == "__main__":
    main()
