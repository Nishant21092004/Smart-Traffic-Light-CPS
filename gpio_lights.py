"""Physical traffic lights on a Raspberry Pi (gpiozero).

Wiring (project guide section 11.2), per direction::

    GPIO pin -> 220 ohm resistor -> LED anode (long leg)
    LED cathode (short leg) -> GND

Always use a 220 ohm resistor -- never connect an LED directly to
a GPIO pin. The ``gpiozero`` import is lazy, so this module can be
imported on a laptop; constructing :class:`TrafficLights` on a
machine without GPIO raises a clear error.
"""

import atexit

from config import DIRECTIONS, TRAFFIC_LIGHT_PINS

COLORS = ("RED", "YELLOW", "GREEN")


class TrafficLights:
    """Controls 12 LEDs (red/yellow/green x 4 directions) via GPIO."""

    def __init__(self, pins=None):
        try:
            from gpiozero import LED
        except ImportError as exc:  # pragma: no cover - needs a Pi
            raise ImportError(
                "gpiozero is not installed (or this is not a Raspberry Pi). "
                "Install it with:  pip install gpiozero\n"
                "On a laptop use the simulated lights instead:\n"
                "    python main.py --mode simulate ..."
            ) from exc
        self._LED = LED
        self.pins = pins or TRAFFIC_LIGHT_PINS
        self.lights = {}
        for direction in DIRECTIONS:
            self.lights[direction] = {
                color: LED(self.pins[direction][color]) for color in COLORS
            }
        self.all_red()
        atexit.register(self.cleanup)

    # -- primitives ------------------------------------------------------
    def all_off(self):
        """Switch every LED off."""
        for direction in DIRECTIONS:
            for color in COLORS:
                self.lights[direction][color].off()

    def all_red(self):
        """All four directions red (safe state)."""
        self.all_off()
        for direction in DIRECTIONS:
            self.lights[direction]["RED"].on()

    # -- signal states ---------------------------------------------------
    def set_green(self, active_direction):
        """Green for ``active_direction``, red for all others."""
        self.all_red()
        self.lights[active_direction]["RED"].off()
        self.lights[active_direction]["GREEN"].on()

    def set_yellow(self, active_direction):
        """Yellow for ``active_direction``, red for all others."""
        self.all_red()
        self.lights[active_direction]["RED"].off()
        self.lights[active_direction]["YELLOW"].on()

    # -- state snapshot (for tests / dashboard) --------------------------
    def get_state(self):
        """Return ``{direction: "RED"/"YELLOW"/"GREEN"/"OFF"}``."""
        state = {}
        for direction in DIRECTIONS:
            lit = [c for c in COLORS if self.lights[direction][c].is_lit]
            state[direction] = lit[0] if lit else "OFF"
        return state

    def cleanup(self):
        """Turn all LEDs off (safe shutdown, e.g. on Ctrl+C)."""
        try:
            self.all_off()
        except Exception:
            pass
