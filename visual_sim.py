"""Moving-vehicle visual simulation (v2, advanced mode).

A live animated 4-way intersection -- cars actually drive, queue
up at red lights, and clear on green -- instead of just printing
counts to the console.

Run it (Windows / laptop, no extra install -- only stdlib tkinter)::

    python visual_sim.py

Controls (buttons or keys):
  E -- spawn an ambulance: the controller preempts the signal and
       gives its lane an immediate green (emergency priority).
  P -- pedestrian crossing: after the current green, all-red +
       a walk phase before the next decision.
  R -- toggle rush hour (spawn rates double).
  Space -- pause / resume.

How it works: :class:`IntersectionSim` holds the pure simulation
(no tkinter), so it is testable headlessly. The GUI only draws it.
One tick = 100 ms of real time. Signal phases are scaled down
(1 signal-second = 4 ticks) so a full cycle takes seconds, not
minutes, in the demo. Queue counts feed the same
:class:`traffic_controller.TrafficController` as ``main.py``, so
the green times you see are the real adaptive decisions.
"""

import random

from traffic_controller import TrafficController

DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]
# Spawn chance per tick (100 ms) per lane. EAST/NORTH are busier.
BASE_SPAWN = {"NORTH": 0.16, "EAST": 0.22, "SOUTH": 0.10, "WEST": 0.13}
SPAWN_POS = -260      # far end of the approach
EXIT_POS = 170        # past the far side of the junction
STOP_POS = -16        # front bumper stops here on red
CAR_GAP = 32          # minimum nose-to-nose spacing
CAR_SPEED = 3.5
EMERGENCY_SPEED = 5.5
TICKS_PER_SIGNAL_SECOND = 4
YELLOW_TICKS = 12
ALL_RED_TICKS = 4
WALK_TICKS = 30


class Car:
    """One vehicle on one approach. ``pos`` is distance from the
    stop line: negative = approaching, 0 = at the line, positive =
    through the junction."""

    def __init__(self, direction, pos=SPAWN_POS, emergency=False):
        self.direction = direction
        self.pos = pos
        self.emergency = emergency
        self.wait_ticks = 0

    @property
    def speed(self):
        return EMERGENCY_SPEED if self.emergency else CAR_SPEED


class IntersectionSim:
    """Pure simulation state -- no GUI code, no display needed."""

    def __init__(self, seed=1, rush_hour=False):
        self.rng = random.Random(seed)
        self.controller = TrafficController()
        self.rush_hour = rush_hour
        self.cars = {d: [] for d in DIRECTIONS}
        self.phase = "GREEN"          # GREEN / YELLOW / ALL_RED / WALK
        self.green_dir = "NORTH"
        self.phase_ticks_left = 20
        self.pending_emergency = None
        self.pedestrian_requested = False
        self.paused = False
        self.passed = 0
        self.total_wait_ticks = 0
        self.cars_finished = 0
        self.max_queue = 0
        self.cycles = 0
        self.emergency_preemptions = 0

    # -- queries ------------------------------------------------------
    def queue_counts(self):
        """Cars still approaching / waiting per lane."""
        return {d: len([c for c in self.cars[d] if c.pos < 0])
                for d in DIRECTIONS}

    def light_for(self, direction):
        if self.phase == "WALK" or self.phase == "ALL_RED":
            return "RED"
        if direction == self.green_dir:
            return "GREEN" if self.phase == "GREEN" else "YELLOW"
        return "RED"

    @property
    def avg_wait_seconds(self):
        if not self.cars_finished:
            return 0.0
        return round(self.total_wait_ticks * 0.1 / self.cars_finished, 1)

    # -- inputs -------------------------------------------------------
    def spawn_emergency(self, direction=None):
        """Add an ambulance and preempt the signal for its lane."""
        direction = direction or self.rng.choice(DIRECTIONS)
        car = Car(direction, pos=SPAWN_POS, emergency=True)
        self.cars[direction].append(car)
        self.pending_emergency = direction
        self.emergency_preemptions += 1
        if self.green_dir != direction and self.phase == "GREEN":
            self.phase = "YELLOW"
            self.phase_ticks_left = 6  # short yellow, then switch fast
        return direction

    def request_crossing(self):
        self.pedestrian_requested = True

    # -- simulation step ----------------------------------------------
    def _spawn(self):
        for d in DIRECTIONS:
            rate = BASE_SPAWN[d] * (2 if self.rush_hour else 1)
            if self.rng.random() >= rate:
                continue
            lane = self.cars[d]
            if lane and lane[0].pos < SPAWN_POS + CAR_GAP:
                continue  # spawn point still occupied
            lane.insert(0, Car(d, pos=SPAWN_POS))

    def _move_cars(self):
        for d in DIRECTIONS:
            lane = self.cars[d]
            light = self.light_for(d)
            # Cars are stored back-to-front; move front car first.
            for i in range(len(lane) - 1, -1, -1):
                car = lane[i]
                ahead = lane[i + 1] if i + 1 < len(lane) else None
                # Stop line: on red/yellow, do not cross it.
                limit = EXIT_POS + 100
                if car.pos < 0 and light in ("RED", "YELLOW"):
                    limit = STOP_POS
                if ahead is not None:
                    limit = min(limit, ahead.pos - CAR_GAP)
                new_pos = min(car.pos + car.speed, limit)
                if new_pos == car.pos and car.pos < 0:
                    car.wait_ticks += 1  # queued, not moving
                car.pos = new_pos
            # Cars past the exit leave the simulation.
            while lane and lane[-1].pos >= EXIT_POS:
                done = lane.pop()
                self.passed += 1
                self.cars_finished += 1
                self.total_wait_ticks += done.wait_ticks

    def _next_green(self):
        """Decide the next green lane (emergency wins, else adaptive)."""
        counts = self.queue_counts()
        emergency = self.pending_emergency
        self.pending_emergency = None
        if emergency is not None:
            green_time = self.controller.calculate_emergency_green_time(
                counts[emergency])
        else:
            green_dir = self.controller.choose_next_direction(counts)
            green_time = self.controller.calculate_green_time(counts[green_dir])
            self.green_dir = green_dir
            self.phase = "GREEN"
            self.phase_ticks_left = max(8, green_time * TICKS_PER_SIGNAL_SECOND)
            self.cycles += 1
            return
        self.green_dir = emergency
        self.phase = "GREEN"
        self.phase_ticks_left = max(8, green_time * TICKS_PER_SIGNAL_SECOND)
        self.cycles += 1

    def tick(self):
        """Advance the simulation by one 100 ms tick."""
        if self.paused:
            return
        self._spawn()
        self._move_cars()
        self.max_queue = max(self.max_queue, max(self.queue_counts().values()))
        self.phase_ticks_left -= 1
        if self.phase_ticks_left > 0:
            return
        if self.phase == "GREEN":
            self.phase = "YELLOW"
            self.phase_ticks_left = YELLOW_TICKS
        elif self.phase == "YELLOW":
            self.phase = "ALL_RED"
            self.phase_ticks_left = ALL_RED_TICKS
        elif self.phase == "ALL_RED":
            if self.pedestrian_requested:
                self.pedestrian_requested = False
                self.phase = "WALK"
                self.phase_ticks_left = WALK_TICKS
            else:
                self._next_green()
        elif self.phase == "WALK":
            self._next_green()


# ---------------------------------------------------------------------------
# GUI (tkinter only -- imported lazily so tests can run headless)
# ---------------------------------------------------------------------------

# Canvas geometry: 700x700, intersection 300..400 on both axes.
CANVAS = 700
CAR_W, CAR_H = 26, 16
LANE_COLOUR = {"NORTH": "#ff9933", "EAST": "#3399ff",
               "SOUTH": "#33cc66", "WEST": "#cc66ff"}


def _car_xy(direction, pos):
    """Map a car's 1-D position to canvas (x, y, angle)."""
    if direction == "NORTH":   # drives down
        return 325, 300 + pos, 0
    if direction == "SOUTH":   # drives up
        return 375, 400 - pos, 0
    if direction == "EAST":    # drives left
        return 400 - pos, 325, 90
    return 300 + pos, 375, 90  # WEST drives right


def _light_xy(direction):
    return {"NORTH": (352, 285), "EAST": (415, 352),
            "SOUTH": (348, 415), "WEST": (285, 348)}[direction]


class VisualSimApp:
    def __init__(self, root):
        import tkinter as tk
        self.tk = tk
        self.sim = IntersectionSim(seed=7)
        self.root = root
        root.title("Smart Traffic Light CPS - Visual Simulation (v2)")
        self.canvas = tk.Canvas(root, width=CANVAS, height=CANVAS, bg="#202020")
        self.canvas.pack()
        self._draw_roads()
        self.stats = tk.Label(root, font=("Arial", 12), justify="left")
        self.stats.pack(pady=4)
        bar = tk.Frame(root)
        bar.pack(pady=4)
        for label, cmd in [
                ("Ambulance (E)", self._emergency),
                ("Pedestrian (P)", self._pedestrian),
                ("Rush hour (R)", self._rush),
                ("Pause (Space)", self._pause)]:
            tk.Button(bar, text=label, command=cmd).pack(side="left", padx=4)
        root.bind("e", lambda e: self._emergency())
        root.bind("E", lambda e: self._emergency())
        root.bind("p", lambda e: self._pedestrian())
        root.bind("P", lambda e: self._pedestrian())
        root.bind("r", lambda e: self._rush())
        root.bind("R", lambda e: self._rush)
        root.bind("<space>", lambda e: self._pause())
        self._schedule()

    def _draw_roads(self):
        c = self.canvas
        c.create_rectangle(300, 0, 400, CANVAS, fill="#3a3a3a", outline="")
        c.create_rectangle(0, 300, CANVAS, 400, fill="#3a3a3a", outline="")
        # Centre lines (dashed yellow).
        for y in range(10, 290, 30):
            c.create_rectangle(348, y, 352, y + 16, fill="#ffcc00", outline="")
            c.create_rectangle(348, 410 + y, 352, 426 + y, fill="#ffcc00", outline="")
        for x in range(10, 290, 30):
            c.create_rectangle(x, 348, x + 16, 352, fill="#ffcc00", outline="")
            c.create_rectangle(410 + x, 348, 426 + x, 352, fill="#ffcc00", outline="")

    def _emergency(self):
        d = self.sim.spawn_emergency()
        self._flash(f"Ambulance {d} lane me -- signal preempted!")

    def _pedestrian(self):
        self.sim.request_crossing()
        self._flash("Pedestrian crossing requested -- agle cycle me walk phase.")

    def _rush(self):
        self.sim.rush_hour = not self.sim.rush_hour
        self._flash("Rush hour ON" if self.sim.rush_hour else "Rush hour OFF")

    def _pause(self):
        self.sim.paused = not self.sim.paused
        self._flash("Paused" if self.sim.paused else "Resumed")

    def _flash(self, msg):
        self.stats.config(text=msg)

    def _draw(self):
        sim = self.sim
        c = self.canvas
        c.delete("car")
        c.delete("light")
        for d in DIRECTIONS:
            for car in sim.cars[d]:
                x, y, _angle = _car_xy(d, car.pos)
                colour = "#ff2222" if car.emergency else LANE_COLOUR[d]
                c.create_rectangle(x - 13, y - 8, x + 13, y + 8,
                                   fill=colour, outline="white", tags="car")
                if car.emergency:
                    c.create_text(x, y, text="A", fill="white",
                                  font=("Arial", 9, "bold"), tags="car")
            lx, ly = _light_xy(d)
            light = sim.light_for(d)
            fill = {"GREEN": "#00e65c", "YELLOW": "#ffcc00",
                    "RED": "#ff2d2d"}[light]
            c.create_oval(lx - 11, ly - 11, lx + 11, ly + 11,
                          fill=fill, outline="white", tags="light")
            c.create_text(lx, ly - 24, text=d, fill="white",
                          font=("Arial", 9, "bold"), tags="light")
        counts = sim.queue_counts()
        self.stats.config(
            text=(f"Phase: {sim.phase}  Green: {sim.green_dir}  "
                  f"Cycles: {sim.cycles}  Passed: {sim.passed}\n"
                  f"Queues  N:{counts['NORTH']}  E:{counts['EAST']}  "
                  f"S:{counts['SOUTH']}  W:{counts['WEST']}  |  "
                  f"Avg wait: {sim.avg_wait_seconds}s  "
                  f"Max queue: {sim.max_queue}  "
                  f"Emergency preemptions: {sim.emergency_preemptions}"))

    def _schedule(self):
        self.sim.tick()
        self._draw()
        self.root.after(100, self._schedule)


def main():
    import tkinter as tk
    root = tk.Tk()
    VisualSimApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
