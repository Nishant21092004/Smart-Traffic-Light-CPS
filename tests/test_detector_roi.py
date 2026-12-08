"""Tests for lane (ROI) assignment -- guide test case T6.

A vehicle belongs to a lane when the centre of its bounding box
falls inside that lane's ROI. Points outside every region return
None and are not counted.
"""

import pytest

from config import LANE_REGIONS
from vehicle_detector import SimulatedDetector, get_direction_for_point


@pytest.mark.parametrize("point,expected", [
    ((320, 90), "NORTH"),    # centre of the NORTH box
    ((530, 240), "EAST"),    # centre of the EAST box
    ((320, 390), "SOUTH"),   # centre of the SOUTH box
    ((110, 240), "WEST"),    # centre of the WEST box
    ((220, 0), "NORTH"),     # top-left corner, inclusive bounds
    ((420, 180), "NORTH"),   # bottom-right corner, inclusive bounds
    ((0, 160), "WEST"),      # corner of WEST box
    ((640, 320), "EAST"),    # corner of EAST box
])
def test_centre_point_inside_lane(point, expected):
    assert get_direction_for_point(*point) == expected


@pytest.mark.parametrize("point", [
    (320, 240),   # dead centre of the intersection (no lane owns it)
    (100, 100),   # top-left gap between NORTH and WEST
    (540, 100),   # top-right gap
    (100, 400),   # bottom-left gap
    (540, 400),   # bottom-right gap
    (-5, 100),    # outside the frame
    (700, 240),   # outside the frame
])
def test_point_outside_all_regions_is_none(point):
    """T6: a vehicle outside every region is not counted."""
    assert get_direction_for_point(*point) is None


def test_regions_match_guide_coordinates():
    """ROI boxes must be exactly the ones in the project guide."""
    assert LANE_REGIONS == {
        "NORTH": (220, 0, 420, 180),
        "EAST": (420, 160, 640, 320),
        "SOUTH": (220, 300, 420, 480),
        "WEST": (0, 160, 220, 320),
    }


def test_simulated_detector_counts_match_drawn_vehicles():
    """The simulator returns exactly the vehicles it drew."""
    det = SimulatedDetector()
    counts, frame = det.detect()
    assert frame.shape == (480, 640, 3)
    assert counts == {"NORTH": 0, "EAST": 0, "SOUTH": 0, "WEST": 0}
    counts, _ = det.detect()
    assert counts == {"NORTH": 2, "EAST": 5, "SOUTH": 1, "WEST": 0}


def test_simulated_detector_pattern_repeats():
    det = SimulatedDetector(pattern=[(1, 0, 0, 0), (0, 2, 0, 0)])
    assert det.detect()[0]["NORTH"] == 1
    assert det.detect()[0]["EAST"] == 2
    assert det.detect()[0]["NORTH"] == 1  # pattern wraps around
