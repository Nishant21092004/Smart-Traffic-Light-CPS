"""Adaptive traffic-signal decision controller.

Implements the fair adaptive algorithm from the project guide
(section 12.2 / 12.3):

1. The lane with the maximum vehicle count gets the next green.
2. On a tie, the lane that comes next in cyclic order
   (NORTH -> EAST -> SOUTH -> WEST -> NORTH ...) wins.
3. If all lanes are empty, the controller simply follows the
   normal cyclic order (starvation prevention: every lane gets
   green at least once per full cycle).
4. Green time is bounded: minimum 5 s, maximum 20 s.
"""

from config import GREEN_TIME_BANDS, MAX_GREEN_TIME, MIN_GREEN_TIME


class TrafficController:
    """Decides which direction gets green and for how long."""

    def __init__(self):
        self.directions = ["NORTH", "EAST", "SOUTH", "WEST"]
        # Index of the direction that got green most recently (-1 = none yet).
        self.last_direction_index = -1

    # ------------------------------------------------------------------
    # Green time
    # ------------------------------------------------------------------
    def calculate_green_time(self, vehicle_count):
        """Return green time in seconds for a given vehicle count.

        Timing table (project guide section 12.2):

        ============  ============
        vehicles      green time
        ============  ============
        0             5 s
        1-3           10 s
        4-7           15 s
        8+            20 s
        ============  ============
        """
        count = max(0, int(vehicle_count))
        for max_count, seconds in GREEN_TIME_BANDS:
            if count <= max_count:
                return seconds
        return MAX_GREEN_TIME  # pragma: no cover - bands cover all counts

    # ------------------------------------------------------------------
    # Direction selection
    # ------------------------------------------------------------------
    def choose_next_direction(self, counts):
        """Pick the next direction to turn green.

        Args:
            counts: dict mapping direction name -> vehicle count.

        Returns:
            The chosen direction name.
        """
        max_count = max(counts.values())

        # All lanes empty -> plain cyclic order (starvation prevention).
        if max_count == 0:
            return self.get_next_cyclic_direction()

        candidates = [d for d, c in counts.items() if c == max_count]

        # Among the tied candidates, pick the one that appears next
        # in cyclic order after the last direction served.
        for i in range(1, len(self.directions) + 1):
            next_index = (self.last_direction_index + i) % len(self.directions)
            next_direction = self.directions[next_index]
            if next_direction in candidates:
                self.last_direction_index = next_index
                return next_direction

        # Unreachable in practice (candidates is never empty here),
        # but fall back to cyclic order to stay safe.
        return self.get_next_cyclic_direction()

    def get_next_cyclic_direction(self):
        """Advance one step in the fixed NORTH-EAST-SOUTH-WEST cycle."""
        self.last_direction_index = (
            self.last_direction_index + 1
        ) % len(self.directions)
        return self.directions[self.last_direction_index]
