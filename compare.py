"""Adaptive vs fixed-time comparison (v2, advanced mode).

Runs the *same* traffic through two controllers and compares them,
so the demo can prove the adaptive system is actually better --
not just claim it:

* ``adaptive`` -- TrafficController: busiest lane wins, green time
  from the guide's table (5/10/15/20 s).
* ``fixed`` -- a classic fixed timer: 15 s green, strict cyclic
  order NORTH -> EAST -> SOUTH -> WEST, whatever the traffic is.

One cycle = one signal decision. In each cycle every lane gets new
arrivals, the green lane lets cars through (roughly 1 car per 2 s
of green), and every car still waiting adds 1 cycle to total wait.

Run it::

    python compare.py              # 60 cycles, skewed rush-hour traffic
    python compare.py --cycles 120 --seed 7

It prints a table and writes ``compare_results.csv``. No camera,
no YOLO, no extra install -- pure Python, so it runs on his PC
with the same ``python`` he just installed.
"""

import argparse
import csv
import random
import sys
from datetime import datetime

from traffic_controller import TrafficController

DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]
# Skewed rush-hour traffic: NORTH is the busy road, the others are
# light. This is exactly where a fixed timer wastes green on empty
# roads while the busy road queues up.
ARRIVAL_RANGES = {"NORTH": (6, 10), "EAST": (0, 3), "SOUTH": (0, 2), "WEST": (1, 4)}
FIXED_GREEN = 15


def cars_through(green_time):
    """Cars that clear the junction in ``green_time`` seconds.

    About 1 car per 2 seconds of green (start-up + headway), at
    least 1 car even on the shortest green.
    """
    return max(1, green_time // 2)


def simulate(policy, cycles=60, seed=42):
    """Simulate one policy over ``cycles`` cycles of seeded traffic.

    Returns a dict with total cars arrived/passed, average wait
    (cycles per car), max queue seen, and the per-cycle log.
    """
    rng = random.Random(seed)
    ctrl = TrafficController()
    queues = {d: 0 for d in DIRECTIONS}
    fixed_index = -1
    total_arrived = total_passed = total_wait = 0
    max_queue = 0
    log = []

    for cycle in range(1, cycles + 1):
        arrivals = {d: rng.randint(*ARRIVAL_RANGES[d]) for d in DIRECTIONS}
        for d in DIRECTIONS:
            queues[d] += arrivals[d]
            total_arrived += arrivals[d]
        max_queue = max(max_queue, max(queues.values()))

        if policy == "adaptive":
            green_dir = ctrl.choose_next_direction(dict(queues))
            green_time = ctrl.calculate_green_time(queues[green_dir])
        else:  # fixed
            fixed_index = (fixed_index + 1) % len(DIRECTIONS)
            green_dir = DIRECTIONS[fixed_index]
            green_time = FIXED_GREEN

        passed = min(queues[green_dir], cars_through(green_time))
        queues[green_dir] -= passed
        total_passed += passed
        # Every car still queued waits one more cycle.
        total_wait += sum(queues.values())
        log.append({"cycle": cycle, "green": green_dir,
                    "green_time": green_time, "passed": passed,
                    "queued": dict(queues)})

    still_waiting = sum(queues.values())
    return {
        "policy": policy,
        "cycles": cycles,
        "arrived": total_arrived,
        "passed": total_passed,
        "still_waiting": still_waiting,
        "avg_wait_cycles": round(total_wait / max(total_arrived, 1), 2),
        "max_queue": max_queue,
        "log": log,
    }


def run_comparison(cycles=60, seed=42):
    """Run both policies on identical traffic and compare them."""
    adaptive = simulate("adaptive", cycles=cycles, seed=seed)
    fixed = simulate("fixed", cycles=cycles, seed=seed)
    improvement = round(
        100 * (fixed["avg_wait_cycles"] - adaptive["avg_wait_cycles"])
        / max(fixed["avg_wait_cycles"], 0.01), 1)
    return {"adaptive": adaptive, "fixed": fixed,
            "wait_improvement_pct": improvement,
            "cycles": cycles, "seed": seed}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Adaptive vs fixed-time traffic signal comparison.")
    parser.add_argument("--cycles", type=int, default=60)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--csv", default="compare_results.csv")
    args = parser.parse_args(argv)

    result = run_comparison(cycles=args.cycles, seed=args.seed)
    a, f = result["adaptive"], result["fixed"]

    print(f"[COMPARE] {args.cycles} cycles, seed {args.seed}, "
          "skewed rush-hour traffic (NORTH busy)")
    print("-" * 64)
    print(f"{'':22} {'ADAPTIVE':>12} {'FIXED 15s':>12}")
    print(f"{'Cars arrived':22} {a['arrived']:>12} {f['arrived']:>12}")
    print(f"{'Cars passed':22} {a['passed']:>12} {f['passed']:>12}")
    print(f"{'Still waiting':22} {a['still_waiting']:>12} {f['still_waiting']:>12}")
    print(f"{'Avg wait (cycles)':22} {a['avg_wait_cycles']:>12} {f['avg_wait_cycles']:>12}")
    print(f"{'Max queue':22} {a['max_queue']:>12} {f['max_queue']:>12}")
    print("-" * 64)
    print(f"[RESULT] Adaptive cuts average wait by "
          f"{result['wait_improvement_pct']}% vs fixed-time.")
    print("[RESULT] Fixed timer wastes green on empty lanes while "
          "NORTH queues up; adaptive gives NORTH the longer green.")

    with open(args.csv, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["timestamp", "policy", "cycles", "seed", "arrived",
                    "passed", "still_waiting", "avg_wait_cycles", "max_queue"])
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for r in (a, f):
            w.writerow([ts, r["policy"], r["cycles"], args.seed, r["arrived"],
                        r["passed"], r["still_waiting"],
                        r["avg_wait_cycles"], r["max_queue"]])
    print(f"[COMPARE] Wrote {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
