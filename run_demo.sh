#!/usr/bin/env bash
# Run the offline synthetic demo (no camera, no YOLO, no Raspberry Pi).
# Usage: ./run_demo.sh [extra args passed to main.py]
set -e
cd "$(dirname "$0")"
python3 main.py --source synthetic --cycles 4 --fast --no-gui "$@"
