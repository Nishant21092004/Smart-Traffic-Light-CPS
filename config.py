"""Configuration for the Smart Traffic Light CPS project.

All values follow the project guide exactly:

* 4 directions: NORTH, EAST, SOUTH, WEST
* GPIO pins per direction (RED / YELLOW / GREEN)
* Adaptive green-time table based on vehicle count
* ROI (region of interest) boxes for a 640x480 frame
* YOLOv8n model with confidence threshold 0.35
"""

import os

# ---------------------------------------------------------------------------
# Directions and GPIO pins (Raspberry Pi, BCM numbering)
# ---------------------------------------------------------------------------
DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]

TRAFFIC_LIGHT_PINS = {
    "NORTH": {"RED": 17, "YELLOW": 27, "GREEN": 22},
    "EAST": {"RED": 5, "YELLOW": 6, "GREEN": 13},
    "SOUTH": {"RED": 19, "YELLOW": 26, "GREEN": 21},
    "WEST": {"RED": 16, "YELLOW": 20, "GREEN": 12},
}

# ---------------------------------------------------------------------------
# Signal timing (seconds) -- from the project guide, section 12
# ---------------------------------------------------------------------------
# Vehicle count -> green time:
#   0 vehicles       ->  5 s
#   1-3 vehicles     -> 10 s
#   4-7 vehicles     -> 15 s
#   8+ vehicles      -> 20 s
MIN_GREEN_TIME = 5
MAX_GREEN_TIME = 20
YELLOW_TIME = 3
ALL_RED_TIME = 1

# Green-time bands: (max vehicle count in band, green seconds).
# Evaluated in order; the last band catches 8+ vehicles.
GREEN_TIME_BANDS = (
    (0, 5),    # 0 vehicles
    (3, 10),   # 1-3 vehicles
    (7, 15),   # 4-7 vehicles
    (10**9, 20),  # 8+ vehicles
)

# ---------------------------------------------------------------------------
# Vehicle detection (YOLOv8, COCO classes)
# ---------------------------------------------------------------------------
VEHICLE_CLASSES = ["car", "motorcycle", "bus", "truck", "bicycle"]

MODEL_NAME = "yolov8n.pt"
CONFIDENCE_THRESHOLD = 0.35

# ---------------------------------------------------------------------------
# Camera / frame settings
# ---------------------------------------------------------------------------
CAMERA_SOURCE = 0  # 0 = default webcam; or a path like "videos/test_traffic.mp4"
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Region of interest boxes, format: direction -> (x1, y1, x2, y2).
# A vehicle belongs to a lane when the centre of its bounding box
# falls inside that lane's box. Coordinates are for a 640x480 frame.
LANE_REGIONS = {
    "NORTH": (220, 0, 420, 180),
    "EAST": (420, 160, 640, 320),
    "SOUTH": (220, 300, 420, 480),
    "WEST": (0, 160, 220, 320),
}

# ---------------------------------------------------------------------------
# Logging / live state
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "traffic_log.csv")
STATE_FILE = os.path.join(BASE_DIR, "traffic_state.json")

LOG_HEADER = [
    "timestamp",
    "north_count",
    "east_count",
    "south_count",
    "west_count",
    "selected_direction",
    "green_time",
]
