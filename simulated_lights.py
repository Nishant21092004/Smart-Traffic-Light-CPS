"""Simulated traffic lights for laptop / offline use.

Same public interface as :class:`gpio_lights.TrafficLights`
(``all_red``, ``set_green``, ``set_yellow``, ``all_off``,
``get_state``, ``cleanup``) but prints to the console instead of
driving GPIO pins, and writes the current state to
``traffic_state.json`` so the Flask dashboard can show the live
signal without any hardware.
"""

import json
import os
import time

from config import DIRECTIONS, STATE_FILE

COLORS = ("RED", "YELLOW", "GREEN")


class TrafficLights:
    """Console + JSON-file traffic light simulator."""

    def __init__(self, state_file=None, verbose=True):
        self.state_file = state_file or STATE_FILE
        self.verbose = verbose
        self.state = {direction: "RED" for direction in DIRECTIONS}
        self.active_direction = None
        self.active_color = "RED"
        self._write_state()
        if self.verbose:
            print("[LIGHTS] Simulated traffic lights started")

    # -- internal --------------------------------------------------------
    def _write_state(self):
        """Persist current state for the dashboard (best effort)."""
        payload = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "active_direction": self.active_direction,
            "active_color": self.active_color,
            "lights": dict(self.state),
        }
        try:
            tmp = self.state_file + ".tmp"
            with open(tmp, "w") as f:
                json.dump(payload, f)
            os.replace(tmp, self.state_file)
        except OSError:
            pass  # state file is best-effort; lights still work

    def _apply(self, active_direction, color):
        self.state = {d: "RED" for d in DIRECTIONS}
        if active_direction is not None:
            self.state[active_direction] = color
        self.active_direction = active_direction
        self.active_color = color
        self._write_state()

    # -- primitives ------------------------------------------------------
    def all_off(self):
        """Switch every light off."""
        self.state = {d: "OFF" for d in DIRECTIONS}
        self.active_direction = None
        self.active_color = "OFF"
        self._write_state()
        if self.verbose:
            print("[LIGHTS] All lights OFF")

    def all_red(self):
        """All four directions red (safe state)."""
        self._apply(None, "RED")
        if self.verbose:
            print("[LIGHTS] All directions RED")

    # -- signal states ---------------------------------------------------
    def set_green(self, active_direction):
        """Green for ``active_direction``, red for all others."""
        self._apply(active_direction, "GREEN")
        if self.verbose:
            print(f"[LIGHTS] {active_direction} GREEN, all others RED")

    def set_yellow(self, active_direction):
        """Yellow for ``active_direction``, red for all others."""
        self._apply(active_direction, "YELLOW")
        if self.verbose:
            print(f"[LIGHTS] {active_direction} YELLOW, all others RED")

    # -- state snapshot --------------------------------------------------
    def get_state(self):
        """Return ``{direction: "RED"/"YELLOW"/"GREEN"/"OFF"}``."""
        return dict(self.state)

    def cleanup(self):
        """Turn all lights off (safe shutdown, e.g. on Ctrl+C)."""
        self.all_off()
        if self.verbose:
            print("[LIGHTS] Simulation stopped")
