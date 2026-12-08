"""Tests for CSV logging and the end-to-end synthetic demo (T8, smoke).

The demo run is the acceptance test: ``main.py --source synthetic``
must produce a CSV log with a header and one row per cycle.
"""

import csv
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import LOG_HEADER
from main import create_log_file, main, write_log


def test_log_header_and_rows(tmp_path):
    log = str(tmp_path / "traffic_log.csv")
    create_log_file(log)
    write_log({"NORTH": 2, "EAST": 7, "SOUTH": 1, "WEST": 4},
              "EAST", 15, log)
    write_log({"NORTH": 0, "EAST": 0, "SOUTH": 0, "WEST": 0},
              "NORTH", 5, log)
    with open(log, newline="") as f:
        rows = list(csv.reader(f))
    assert rows[0] == LOG_HEADER
    assert len(rows) == 3  # header + 2 rows
    assert rows[1][1:5] == ["2", "7", "1", "4"]
    assert rows[1][5] == "EAST" and rows[1][6] == "15"
    assert rows[2][5] == "NORTH" and rows[2][6] == "5"


def test_create_log_file_does_not_overwrite(tmp_path):
    log = str(tmp_path / "traffic_log.csv")
    create_log_file(log)
    write_log({"NORTH": 1, "EAST": 0, "SOUTH": 0, "WEST": 0},
              "NORTH", 10, log)
    create_log_file(log)  # second call must keep the existing rows
    with open(log, newline="") as f:
        assert len(list(csv.reader(f))) == 2


def test_main_smoke_synthetic_2_cycles(tmp_path, monkeypatch):
    """Full pipeline offline: synthetic source, 2 fast cycles, no GUI."""
    log = str(tmp_path / "traffic_log.csv")
    monkeypatch.chdir(tmp_path)  # keeps traffic_state.json out of the repo
    exit_code = main(["--source", "synthetic", "--cycles", "2",
                      "--fast", "--no-gui", "--log", log])
    assert exit_code == 0
    with open(log, newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert set(rows[0].keys()) == set(LOG_HEADER)
    # Cycle 1: all-zero pattern -> cyclic NORTH, 5 s green.
    assert rows[0]["selected_direction"] == "NORTH"
    assert rows[0]["green_time"] == "5"
    # Cycle 2: EAST busiest (5) -> EAST, 15 s green.
    assert rows[1]["selected_direction"] == "EAST"
    assert rows[1]["green_time"] == "15"


def test_main_video_missing_file_fails_cleanly(tmp_path):
    """T5/T8: a missing video source must error out, not crash."""
    log = str(tmp_path / "traffic_log.csv")
    exit_code = main(["--source", "video", "--video",
                      str(tmp_path / "does_not_exist.mp4"),
                      "--no-gui", "--log", log])
    assert exit_code == 1
