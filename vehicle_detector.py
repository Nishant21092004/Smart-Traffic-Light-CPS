"""Vehicle detection: real YOLOv8 detector + deterministic simulator.

Two detectors live in this module:

* :class:`VehicleDetector` -- the real one. Runs YOLOv8n (Ultralytics)
  on each frame, keeps only vehicle classes, assigns every vehicle to
  a lane by the centre point of its bounding box, and draws the lane
  regions + boxes on the frame. The ``ultralytics`` import is lazy, so
  importing this module on a laptop without torch/YOLO still works;
  constructing ``VehicleDetector`` without ultralytics installed raises
  a clear error telling the user how to install it.

* :class:`SimulatedDetector` -- a deterministic, dependency-free
  stand-in for offline demos and tests. It draws a synthetic 640x480
  intersection with moving vehicle rectangles and returns the exact
  lane counts of the vehicles it drew, so the full pipeline
  (detect -> decide -> lights -> log -> dashboard) runs with no
  camera, no model download and no Raspberry Pi.
"""

import numpy as np

from config import (
    CONFIDENCE_THRESHOLD,
    FRAME_HEIGHT,
    FRAME_WIDTH,
    LANE_REGIONS,
    MODEL_NAME,
    VEHICLE_CLASSES,
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def get_direction_for_point(x, y, regions=None):
    """Return the lane a point (x, y) belongs to, or None.

    A point belongs to a lane when it lies inside that lane's ROI box
    (inclusive bounds). Points outside every region return None --
    this is test case T6 of the project guide.
    """
    regions = regions or LANE_REGIONS
    for direction, (x1, y1, x2, y2) in regions.items():
        if x1 <= x <= x2 and y1 <= y <= y2:
            return direction
    return None


def empty_counts():
    """Zero vehicle counts for all four directions."""
    return {"NORTH": 0, "EAST": 0, "SOUTH": 0, "WEST": 0}


# ---------------------------------------------------------------------------
# Real YOLOv8 detector
# ---------------------------------------------------------------------------


class VehicleDetector:
    """YOLOv8-based lane-wise vehicle counter.

    Args:
        model_name: YOLO weights file, e.g. ``"yolov8n.pt"``.
            Downloaded automatically by Ultralytics on first use.
        confidence: minimum detection confidence (default 0.35).
        regions: lane ROI boxes; defaults to :data:`config.LANE_REGIONS`.
    """

    def __init__(self, model_name=MODEL_NAME,
                 confidence=CONFIDENCE_THRESHOLD, regions=None):
        try:
            from ultralytics import YOLO
        except ImportError as exc:  # pragma: no cover - needs ultralytics
            raise ImportError(
                "ultralytics is not installed, so YOLOv8 detection is "
                "unavailable. Install it with:\n"
                "    pip install ultralytics\n"
                "or run the offline demo instead:\n"
                "    python main.py --source synthetic --cycles 4 --fast --no-gui"
            ) from exc
        self.model = YOLO(model_name)
        self.class_names = self.model.names
        self.confidence = confidence
        self.regions = dict(regions) if regions else dict(LANE_REGIONS)

    # -- lane assignment -------------------------------------------------
    def get_direction(self, x, y):
        """Lane for the centre point (x, y), or None if outside all lanes."""
        return get_direction_for_point(x, y, self.regions)

    # -- detection -------------------------------------------------------
    def detect(self, frame):
        """Detect vehicles in a frame and count them per lane.

        Args:
            frame: BGR image (any size; resized to 640x480).

        Returns:
            ``(counts, annotated_frame)`` where ``counts`` maps each
            direction to its vehicle count and ``annotated_frame`` is
            the frame with lane boxes and vehicle boxes drawn on it.
        """
        import cv2

        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        results = self.model(frame, conf=self.confidence, verbose=False)

        counts = empty_counts()
        detections = []

        for result in results:
            for box in result.boxes:
                class_id = int(box.cls[0])
                class_name = self.class_names[class_id]
                if class_name not in VEHICLE_CLASSES:
                    continue
                confidence = float(box.conf[0])
                x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2
                direction = self.get_direction(center_x, center_y)
                if direction:
                    counts[direction] += 1
                detections.append({
                    "class_name": class_name,
                    "confidence": confidence,
                    "box": (x1, y1, x2, y2),
                    "center": (center_x, center_y),
                    "direction": direction,
                })

        annotated_frame = self.draw_annotations(frame, detections, counts)
        return counts, annotated_frame

    # -- drawing ---------------------------------------------------------
    def draw_annotations(self, frame, detections, counts):
        """Draw lane regions, vehicle boxes and counts on a frame."""
        import cv2

        for direction, (x1, y1, x2, y2) in self.regions.items():
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 0), 2)
            cv2.putText(frame, f"{direction}: {counts[direction]}",
                        (x1 + 5, y1 + 25), cv2.FONT_HERSHEY_SIMPLEX,
                        0.6, (255, 255, 0), 2)

        for det in detections:
            x1, y1, x2, y2 = det["box"]
            center_x, center_y = det["center"]
            color = (0, 255, 0) if det["direction"] else (0, 0, 255)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.circle(frame, (center_x, center_y), 4, color, -1)
            label = f"{det['class_name']} {det['confidence']:.2f}"
            if det["direction"]:
                label += f" {det['direction']}"
            cv2.putText(frame, label, (x1, max(y1 - 8, 12)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        return frame


# ---------------------------------------------------------------------------
# Deterministic simulated detector (offline demo / tests)
# ---------------------------------------------------------------------------

# Fixed traffic pattern: one entry per cycle. Deterministic, so a demo
# run is reproducible and every green-time band is exercised.
# (NORTH, EAST, SOUTH, WEST) vehicle counts per cycle.
SIMULATED_PATTERN = [
    (0, 0, 0, 0),   # all empty -> cyclic, 5 s green
    (2, 5, 1, 0),   # EAST busiest (5) -> 15 s green
    (9, 3, 4, 2),   # NORTH busiest (9) -> 20 s green
    (1, 1, 6, 6),   # SOUTH/WEST tie (6) -> cyclic fairness, 15 s green
    (3, 0, 0, 8),   # WEST busiest (8) -> 20 s green
    (0, 7, 0, 0),   # EAST busiest (7) -> 15 s green
]

# Vehicle colours (BGR) per lane, just to make the synthetic frame readable.
_LANE_COLOURS = {
    "NORTH": (0, 165, 255),   # orange
    "EAST": (255, 0, 0),      # blue
    "SOUTH": (0, 255, 0),     # green
    "WEST": (255, 0, 255),    # magenta
}


class SimulatedDetector:
    """Deterministic synthetic traffic generator.

    Each call to :meth:`detect` returns the next entry of
    :data:`SIMULATED_PATTERN` together with a synthetic 640x480 frame
    showing that many vehicle rectangles inside each lane region.
    Vehicles move a little on every call so the frame is not static.
    After the pattern is exhausted it repeats from the start.

    This is real, working demo data -- not a stub: the counts returned
    are exactly the vehicles drawn on the frame.
    """

    def __init__(self, regions=None, pattern=None):
        self.regions = dict(regions) if regions else dict(LANE_REGIONS)
        self.pattern = list(pattern) if pattern else list(SIMULATED_PATTERN)
        self.step = 0

    def get_direction(self, x, y):
        """Lane for the centre point (x, y), or None if outside all lanes."""
        return get_direction_for_point(x, y, self.regions)

    def _draw_vehicles(self, frame, counts):
        """Draw ``counts`` vehicle rectangles inside their lane regions."""
        import cv2

        offset = (self.step * 17) % 60  # vehicles drift a little each step
        for direction, count in counts.items():
            x1, y1, x2, y2 = self.regions[direction]
            colour = _LANE_COLOURS[direction]
            for i in range(count):
                # Lay vehicles out in a small grid inside the region.
                col = i % 3
                row = i // 3
                w, h = 34, 20
                vx = x1 + 12 + col * 56 + (offset if direction in ("EAST", "WEST") else 0)
                vy = y1 + 14 + row * 34 + (offset if direction in ("NORTH", "SOUTH") else 0)
                vx = min(vx, x2 - w - 4)
                vy = min(vy, y2 - h - 4)
                cv2.rectangle(frame, (vx, vy), (vx + w, vy + h), colour, -1)
                cv2.rectangle(frame, (vx, vy), (vx + w, vy + h), (255, 255, 255), 1)
                cv2.putText(frame, "car", (vx + 4, vy + 14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
        return frame

    def detect(self, frame=None):
        """Return the next synthetic counts and an annotated frame.

        Args:
            frame: ignored (a fresh synthetic frame is generated).

        Returns:
            ``(counts, annotated_frame)`` just like
            :meth:`VehicleDetector.detect`.
        """
        import cv2

        entry = self.pattern[self.step % len(self.pattern)]
        counts = dict(zip(["NORTH", "EAST", "SOUTH", "WEST"], entry))
        self.step += 1

        frame = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)
        frame[:] = (40, 40, 40)  # dark asphalt
        # Draw the road cross.
        cv2.rectangle(frame, (220, 0), (420, 480), (70, 70, 70), -1)
        cv2.rectangle(frame, (0, 160), (640, 320), (70, 70, 70), -1)
        frame = self._draw_vehicles(frame, counts)

        # Draw lane boxes and counts on the synthetic frame.
        annotated = _annotate(frame, counts, self.regions)
        return counts, annotated


def _annotate(frame, counts, regions):
    """Draw lane boxes and counts on a synthetic frame (no detections)."""
    import cv2

    for direction, (x1, y1, x2, y2) in regions.items():
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 0), 2)
        cv2.putText(frame, f"{direction}: {counts[direction]}",
                    (x1 + 5, y1 + 25), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (255, 255, 0), 2)
    return frame
