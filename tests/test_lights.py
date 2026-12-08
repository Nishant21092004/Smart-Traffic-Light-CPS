"""Tests for the simulated lights state machine.

Safety rules under test (guide sections 12.1, 12.3):

* Only one direction is green at a time; all others are red.
* A green phase is followed by yellow for the same direction,
  then all-red.
* ``cleanup()`` turns every light off (test case T7).
"""

import json
import os

import pytest

from simulated_lights import TrafficLights


@pytest.fixture
def lights(tmp_path):
    return TrafficLights(state_file=str(tmp_path / "state.json"),
                         verbose=False)


def test_initial_state_is_all_red(lights):
    assert lights.get_state() == {"NORTH": "RED", "EAST": "RED",
                                  "SOUTH": "RED", "WEST": "RED"}


def test_only_one_green_at_a_time(lights):
    lights.set_green("EAST")
    state = lights.get_state()
    assert state["EAST"] == "GREEN"
    assert [v for k, v in state.items() if k != "EAST"] == ["RED"] * 3


def test_yellow_transition_keeps_others_red(lights):
    lights.set_green("SOUTH")
    lights.set_yellow("SOUTH")
    state = lights.get_state()
    assert state["SOUTH"] == "YELLOW"
    assert all(v == "RED" for k, v in state.items() if k != "SOUTH")


def test_all_red_after_yellow(lights):
    lights.set_green("WEST")
    lights.set_yellow("WEST")
    lights.all_red()
    assert all(v == "RED" for v in lights.get_state().values())


def test_full_cycle_sequence(lights):
    """GREEN -> YELLOW -> ALL RED for one direction."""
    sequence = []
    lights.set_green("NORTH")
    sequence.append(lights.get_state()["NORTH"])
    lights.set_yellow("NORTH")
    sequence.append(lights.get_state()["NORTH"])
    lights.all_red()
    sequence.append(lights.get_state()["NORTH"])
    assert sequence == ["GREEN", "YELLOW", "RED"]


def test_cleanup_turns_everything_off(lights):
    """T7: on shutdown every light must be off."""
    lights.set_green("NORTH")
    lights.cleanup()
    assert all(v == "OFF" for v in lights.get_state().values())


def test_state_file_written_for_dashboard(lights, tmp_path):
    state_file = tmp_path / "state.json"
    lights.set_green("EAST")
    assert state_file.exists()
    with open(state_file) as f:
        payload = json.load(f)
    assert payload["active_direction"] == "EAST"
    assert payload["active_color"] == "GREEN"
    assert payload["lights"]["EAST"] == "GREEN"
    assert payload["lights"]["NORTH"] == "RED"
