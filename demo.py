"""Convenience demo runner: offline synthetic demo, no hardware needed.

Equivalent to::

    python main.py --source synthetic --cycles 4 --fast --no-gui

Runs 4 adaptive signal cycles with simulated traffic, prints the
counts / selected direction / green time for each cycle, and writes
``traffic_log.csv``. Exits cleanly on its own; safe to run on any
laptop. Pass extra arguments through, e.g. ``python demo.py --cycles 8``.
"""

import sys

from main import main

if __name__ == "__main__":
    sys.exit(main(["--source", "synthetic", "--cycles", "4",
                   "--fast", "--no-gui"] + sys.argv[1:]))
