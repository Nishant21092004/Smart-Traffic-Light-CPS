"""Verify the real YOLOv8 detector logic with a fake ultralytics model.

torch/ultralytics is too heavy for this VM, so instead of installing
it we inject a stub ``ultralytics`` module exposing a fake ``YOLO``
class whose ``__call__`` returns canned detections. This proves the
detector's filtering (vehicle classes only), centre-point lane
assignment and annotation code actually work against the real
``VehicleDetector`` implementation.
"""

import sys
import types

import numpy as np
import pytest


class _FakeBox:
    def __init__(self, class_id, confidence, xyxy):
        self.cls = np.array([class_id], dtype=np.float32)
        self.conf = np.array([confidence], dtype=np.float32)
        self.xyxy = np.array([xyxy], dtype=np.float32)


class _FakeResult:
    def __init__(self, boxes):
        self.boxes = boxes


class _FakeYOLO:
    # class names as YOLOv8n (COCO) would report them
    names = {0: "person", 2: "car", 5: "bus", 7: "truck"}

    def __init__(self, model_name):
        self.model_name = model_name
        self.calls = []

    def __call__(self, frame, conf=None, verbose=False):
        self.calls.append((frame.shape, conf))
        # car centred in NORTH (320, 90); bus centred in EAST (530, 240);
        # person centred in SOUTH (must be ignored - not a vehicle);
        # truck centred in the middle gap (320, 240 - no lane, uncounted);
        # low-confidence car in WEST (below threshold in real runs, but
        # the stub does not filter - the detector relies on YOLO's conf).
        boxes = [
            _FakeBox(2, 0.90, (300, 70, 340, 110)),    # car -> NORTH
            _FakeBox(5, 0.85, (510, 220, 550, 260)),   # bus -> EAST
            _FakeBox(0, 0.95, (300, 370, 340, 410)),   # person -> ignored
            _FakeBox(7, 0.80, (300, 220, 340, 260)),   # truck -> no lane
        ]
        return [_FakeResult(boxes)]


@pytest.fixture
def fake_ultralytics(monkeypatch):
    module = types.ModuleType("ultralytics")
    module.YOLO = _FakeYOLO
    monkeypatch.setitem(sys.modules, "ultralytics", module)
    return module


def test_detector_with_fake_yolo(fake_ultralytics):
    from vehicle_detector import VehicleDetector

    detector = VehicleDetector(model_name="yolov8n.pt")
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    counts, annotated = detector.detect(frame)

    assert counts == {"NORTH": 1, "EAST": 1, "SOUTH": 0, "WEST": 0}
    assert annotated.shape == (480, 640, 3)
    # Model was called once with the configured confidence threshold.
    assert detector.model.calls[0][1] == 0.35


def test_detector_import_error_without_ultralytics(monkeypatch):
    """Without ultralytics installed, construction must fail with a
    clear install hint instead of a cryptic traceback."""
    monkeypatch.delitem(sys.modules, "ultralytics", raising=False)
    from vehicle_detector import VehicleDetector
    with pytest.raises(ImportError, match="ultralytics is not installed"):
        VehicleDetector()
