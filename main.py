"""Main program: Smart Traffic Light Cyber-Physical System (CPS).

Pipeline (one cycle)::

    camera / video / synthetic frame
        -> YOLOv8 (or simulated) vehicle detection, lane-wise counts
        -> TrafficController picks the next green direction + green time
        -> lights: GREEN -> YELLOW (3 s) -> ALL RED (1 s)
        -> CSV log row written

Modes::

    --source synthetic   deterministic offline demo, no camera/model/Pi
    --source video       video file (needs YOLOv8 via ultralytics)
    --source camera      webcam index 0 (needs YOLOv8 via ultralytics)
    --mode pi            real GPIO LEDs (Raspberry Pi)
    --mode simulate      console + JSON-file lights (default, laptop-safe)

Safety behaviour (project guide test cases):

* T5 camera disconnected  -> clear error, clean exit, lights off.
* T7 Ctrl+C               -> lights turned off safely, files closed.
* T8 video file ends      -> program stops safely, lights off.
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime

from config import (
    ALL_RED_TIME,
    CAMERA_SOURCE,
    DIRECTIONS,
    LOG_FILE,
    LOG_HEADER,
    YELLOW_TIME,
)
from traffic_controller import TrafficController

# ---------------------------------------------------------------------------
# CSV logging
# ---------------------------------------------------------------------------


def create_log_file(log_file=LOG_FILE):
    """Create the CSV log with a header if it does not exist yet."""
    if not os.path.exists(log_file):
        with open(log_file, mode="w", newline="") as f:
            csv.writer(f).writerow(LOG_HEADER)


def write_log(counts, selected_direction, green_time, log_file=LOG_FILE):
    """Append one cycle's result to the CSV log."""
    with open(log_file, mode="a", newline="") as f:
        csv.writer(f).writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            counts["NORTH"],
            counts["EAST"],
            counts["SOUTH"],
            counts["WEST"],
            selected_direction,
            green_time,
        ])


# ---------------------------------------------------------------------------
# Signal cycle
# ---------------------------------------------------------------------------


def run_signal_cycle(lights, selected_direction, green_time,
                     yellow_time=YELLOW_TIME, all_red_time=ALL_RED_TIME,
                     time_scale=1.0):
    """Run one full signal phase: GREEN -> YELLOW -> ALL RED.

    ``time_scale`` multiplies every phase (``--fast`` uses 0.2 so a
    demo cycle takes seconds instead of tens of seconds).
    """
    green = green_time * time_scale
    yellow = yellow_time * time_scale
    all_red = all_red_time * time_scale

    print(f"[SIGNAL] {selected_direction} GREEN for {green_time} seconds"
          + (f" (fast: {green:.1f} s)" if time_scale != 1.0 else ""))
    lights.set_green(selected_direction)
    time.sleep(green)

    print(f"[SIGNAL] {selected_direction} YELLOW for {YELLOW_TIME} seconds")
    lights.set_yellow(selected_direction)
    time.sleep(yellow)

    print(f"[SIGNAL] All RED for {ALL_RED_TIME} second")
    lights.all_red()
    time.sleep(all_red)


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------


def parse_args(argv=None):
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Smart Traffic Light CPS -- adaptive signal control "
                    "using YOLOv8 vehicle detection.")
    parser.add_argument("--source", choices=["camera", "video", "synthetic"],
                        default="synthetic",
                        help="frame source (default: synthetic)")
    parser.add_argument("--video", default="videos/test_traffic.mp4",
                        help="video file for --source video")
    parser.add_argument("--camera", type=int, default=0,
                        help="webcam index for --source camera (default: 0)")
    parser.add_argument("--mode", choices=["pi", "simulate"],
                        default="simulate",
                        help="pi = real GPIO LEDs, simulate = console "
                             "lights (default: simulate)")
    parser.add_argument("--cycles", type=int, default=0,
                        help="stop after N cycles (0 = run forever, "
                             "default: 0; camera/video default to forever)")
    parser.add_argument("--fast", action="store_true",
                        help="scale green/yellow/all-red times x0.2 "
                             "(quick demo)")
    parser.add_argument("--no-gui", action="store_true",
                        help="do not open a video window (headless use)")
    parser.add_argument("--emergency", choices=["NORTH", "EAST", "SOUTH", "WEST"],
                        default=None,
                        help="v2: emergency-vehicle lane -- that lane gets "
                             "an immediate green on the first cycle, "
                             "whatever the counts say")
    parser.add_argument("--log", default=LOG_FILE,
                        help=f"CSV log file (default: {LOG_FILE})")
    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main(argv=None):
    """Entry point. Returns exit code 0 on a clean stop, 1 on error."""
    args = parse_args(argv)
    time_scale = 0.2 if args.fast else 1.0

    create_log_file(args.log)

    # --- lights -------------------------------------------------------
    if args.mode == "pi":
        from gpio_lights import TrafficLights
    else:
        from simulated_lights import TrafficLights
    lights = TrafficLights()

    # --- detector + video source --------------------------------------
    cap = None
    if args.source == "synthetic":
        from vehicle_detector import SimulatedDetector
        detector = SimulatedDetector()
        print("[INFO] Using simulated traffic (offline demo, no camera/YOLO)")
    else:
        from vehicle_detector import VehicleDetector
        try:
            detector = VehicleDetector()
        except ImportError as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            lights.cleanup()
            return 1
        import cv2
        source = args.video if args.source == "video" else args.camera
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            # Test case T5: camera disconnected / bad source.
            print(f"[ERROR] Could not open camera/video source: {source!r}",
                  file=sys.stderr)
            print("[HINT] For camera: try --camera 1. For video: check the "
                  "file path, or generate one with "
                  "python tools/generate_sample_video.py", file=sys.stderr)
            lights.cleanup()
            return 1

    controller = TrafficController()
    show_gui = not args.no_gui
    if show_gui:
        import cv2

    print("[INFO] Smart Traffic Light System Started")
    print(f"[INFO] Source={args.source}  Mode={args.mode}  "
          f"Fast={'yes (x0.2)' if args.fast else 'no'}  "
          f"Cycles={'unlimited' if args.cycles <= 0 else args.cycles}")
    if show_gui:
        print("[INFO] Press 'q' in the video window to quit")
    print("[INFO] Press Ctrl+C to stop safely")

    cycles_done = 0
    exit_code = 0
    try:
        while True:
            if args.source == "synthetic":
                counts, annotated_frame = detector.detect()
            else:
                ret, frame = cap.read()
                if not ret:
                    # Test case T8: video ended / frame not received.
                    print("[INFO] Video ended or frame not received -- "
                          "stopping safely")
                    break
                counts, annotated_frame = detector.detect(frame)

            # v2: emergency preemption on the first cycle only.
            emergency = args.emergency if cycles_done == 0 else None
            selected = controller.choose_next_direction(counts, emergency=emergency)
            if emergency is not None:
                green_time = controller.calculate_emergency_green_time(
                    counts[selected])
                print(f"[EMERGENCY] {selected} lane preempted for "
                      f"emergency vehicle -- green {green_time}s")
            else:
                green_time = controller.calculate_green_time(counts[selected])

            print("-" * 40)
            print(f"Vehicle counts: {counts}")
            print(f"Selected direction: {selected}")
            print(f"Green time: {green_time} seconds")

            write_log(counts, selected, green_time, args.log)

            if show_gui:
                cv2.imshow("Smart Traffic Detection", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    print("[INFO] Quit requested from video window")
                    break

            run_signal_cycle(lights, selected, green_time,
                             time_scale=time_scale)

            cycles_done += 1
            if args.cycles > 0 and cycles_done >= args.cycles:
                print(f"[INFO] Completed {cycles_done} cycle(s) as requested")
                break

    except KeyboardInterrupt:
        # Test case T7: interrupted -> lights off safely.
        print("\n[INFO] Stopped by user (Ctrl+C)")
    finally:
        if cap is not None:
            cap.release()
        if show_gui:
            import cv2
            cv2.destroyAllWindows()
        lights.cleanup()
        print(f"[INFO] System stopped safely after {cycles_done} cycle(s). "
              f"Log: {args.log}")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
