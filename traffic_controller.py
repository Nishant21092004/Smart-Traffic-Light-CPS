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

v2 additions (advanced mode):

5. Emergency-vehicle priority: if ``emergency`` names a direction,
   that direction gets green immediately, whatever the counts say.
   An ambulance never waits behind a busy lane.
6. Anti-starvation guard: a lane may not win three cycles in a row
   while another lane has 4+ vehicles waiting -- the busiest waiting
   lane is served instead. The plain adaptive rule already rotates
   on ties; this guard covers the skewed-traffic case where one
   lane is *always* busiest.
"""

from config import GREEN_TIME_BANDS, MAX_GREEN_TIME, MIN_GREEN_TIME


class TrafficController:
    """Decides which direction gets green and for how long."""

    def __init__(self):
        self.directions = ["NORTH", "EAST", "SOUTH", "WEST"]
        # Index of the direction that got green most recently (-1 = none yet).
        self.last_direction_index = -1
        # v2: consecutive wins by the same direction, for the guard.
        self._last_winner = None
        self._win_streak = 0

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

    def calculate_emergency_green_time(self, vehicle_count):
        """Green time for an emergency preemption: at least 15 s, so an
        ambulance (and the queue behind it) actually clears the junction,
        capped at the normal 20 s maximum."""
        return max(15, self.calculate_green_time(vehicle_count))

    # ------------------------------------------------------------------
    # Direction selection
    # ------------------------------------------------------------------
    def choose_next_direction(self, counts, emergency=None):
        """Pick the next direction to turn green.

        Args:
            counts: dict mapping direction name -> vehicle count.
            emergency: optional direction with an emergency vehicle
                (ambulance / fire truck). It wins immediately.

        Returns:
            The chosen direction name.
        """
        # v2 (5): emergency preemption -- no counting, no tie-break.
        if emergency in counts:
            self._record_win(emergency)
            return emergency

        max_count = max(counts.values())

        # All lanes empty -> plain cyclic order (starvation prevention).
        if max_count == 0:
            winner = self.get_next_cyclic_direction()
            self._record_win(winner)
            return winner

        candidates = [d for d, c in counts.items() if c == max_count]

        # Among the tied candidates, pick the one that appears next
        # in cyclic order after the last direction served.
        winner = None
        for i in range(1, len(self.directions) + 1):
            next_index = (self.last_direction_index + i) % len(self.directions)
            next_direction = self.directions[next_index]
            if next_direction in candidates:
                self.last_direction_index = next_index
                winner = next_direction
                break

        # Unreachable in practice (candidates is never empty here),
        # but fall back to cyclic order to stay safe.
        if winner is None:  # pragma: no cover
            winner = self.get_next_cyclic_direction()

        # v2 (6): anti-starvation guard. A lane that has already won
        # twice in a row must yield if another lane has 4+ waiting.
        if (self._last_winner == winner and self._win_streak >= 2):
            waiting = [d for d in self.directions
                       if d != winner and counts[d] >= 4]
            if waiting:
                winner = max(waiting, key=lambda d: counts[d])
                self.last_direction_index = self.directions.index(winner)

        self._record_win(winner)
        return winner

    def _record_win(self, winner):
        """Update the consecutive-win streak for ``winner``."""
        if winner == self._last_winner:
            self._win_streak += 1
        else:
            self._last_winner = winner
            self._win_streak = 1

    def get_next_cyclic_direction(self):
        """Advance one step in the fixed NORTH-EAST-SOUTH-WEST cycle."""
        self.last_direction_index = (
            self.last_direction_index + 1
        ) % len(self.directions)
        return self.directions[self.last_direction_index]
