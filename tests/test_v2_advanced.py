"""Tests for v2 advanced features: emergency priority, the
anti-starvation guard, the adaptive-vs-fixed comparison, and the
headless visual-simulation logic (no display needed)."""

from compare import run_comparison, simulate
from traffic_controller import TrafficController
from visual_sim import IntersectionSim


def counts(north=0, east=0, south=0, west=0):
    return {"NORTH": north, "EAST": east, "SOUTH": south, "WEST": west}


class TestEmergencyPriority:
    def test_emergency_wins_over_busiest_lane(self):
        ctrl = TrafficController()
        # WEST has 9 cars, NORTH has an ambulance and 0 cars.
        assert ctrl.choose_next_direction(
            counts(north=0, east=0, south=0, west=9),
            emergency="NORTH") == "NORTH"

    def test_emergency_green_is_at_least_15s(self):
        ctrl = TrafficController()
        assert ctrl.calculate_emergency_green_time(0) == 15
        assert ctrl.calculate_emergency_green_time(9) == 20

    def test_no_emergency_keeps_normal_behaviour(self):
        ctrl = TrafficController()
        assert ctrl.choose_next_direction(counts(north=2, east=7)) == "EAST"


class TestAntiStarvationGuard:
    def test_busy_lane_cannot_win_forever(self):
        ctrl = TrafficController()
        # NORTH is always busiest, EAST always has 4+ waiting.
        winners = [ctrl.choose_next_direction(counts(north=9, east=5))
                   for _ in range(6)]
        assert "EAST" in winners  # guard forces EAST in within 3 cycles


class TestComparison:
    def test_adaptive_beats_fixed_on_skewed_traffic(self):
        result = run_comparison(cycles=60, seed=42)
        assert result["adaptive"]["avg_wait_cycles"] < \
            result["fixed"]["avg_wait_cycles"]
        assert result["wait_improvement_pct"] > 0
        assert result["adaptive"]["passed"] >= result["fixed"]["passed"]

    def test_same_traffic_for_both_policies(self):
        a = simulate("adaptive", cycles=30, seed=7)
        f = simulate("fixed", cycles=30, seed=7)
        assert a["arrived"] == f["arrived"]  # identical arrivals


class TestVisualSim:
    def test_cars_spawn_and_move_on_green(self):
        sim = IntersectionSim(seed=3)
        sim.green_dir = "NORTH"
        sim.phase = "GREEN"
        sim.phase_ticks_left = 500
        for _ in range(200):
            sim.tick()
        # Some cars must have crossed the junction by now.
        assert sim.passed > 0

    def test_red_light_stops_cars_at_the_line(self):
        sim = IntersectionSim(seed=3)
        sim.green_dir = "NORTH"
        sim.phase = "GREEN"
        sim.phase_ticks_left = 500
        # Let a WEST car approach, then hold WEST on red.
        for _ in range(120):
            sim.tick()
        waiting = [c for c in sim.cars["WEST"] if c.pos < 0]
        assert waiting, "expected WEST cars to have spawned"
        assert all(c.pos <= -16 for c in waiting), \
            "no WEST car may cross the stop line on red"

    def test_emergency_preempts_the_signal(self):
        sim = IntersectionSim(seed=3)
        sim.green_dir = "EAST"
        sim.phase = "GREEN"
        sim.phase_ticks_left = 500
        direction = sim.spawn_emergency("WEST")
        assert direction == "WEST"
        assert sim.emergency_preemptions == 1
        # Run until the preemption takes effect.
        for _ in range(40):
            sim.tick()
            if sim.green_dir == "WEST" and sim.phase == "GREEN":
                break
        assert sim.green_dir == "WEST"

    def test_pedestrian_walk_phase_happens(self):
        sim = IntersectionSim(seed=3)
        sim.request_crossing()
        seen_walk = False
        for _ in range(600):
            sim.tick()
            if sim.phase == "WALK":
                seen_walk = True
                break
        assert seen_walk
