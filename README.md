# Smart Traffic Light CPS

**Adaptive Smart Traffic Light Control System Using Computer Vision and Raspberry Pi**
— a Cyber-Physical System (CPS) college project.

A normal traffic light uses fixed timing: 30 s green even when a road is
empty, 30 s when another road is jammed. This system watches all four
roads with a camera, counts vehicles lane-by-lane with YOLOv8, and gives
the busiest lane a longer green — while guaranteeing every lane gets its
turn (cyclic fairness, so no lane starves).

> ⚠️ **Safety: this is a tabletop college prototype, NOT for real roads.**
> Do not connect it to actual traffic lights. Use LEDs on a breadboard
> and a cardboard/thermocol road model only.

## The CPS loop

```
Camera / video / synthetic traffic
        │  (sense)
        ▼
┌──────────────────────────────┐
│  Raspberry Pi / laptop       │
│  Python + YOLOv8             │
│  • detect vehicles (YOLOv8n) │
│  • count per lane (ROI box)  │
│  • pick green lane + time    │
└──────┬───────────────┬───────┘
       │ (decide)      │ (log)
       ▼               ▼
  GPIO LEDs        traffic_log.csv
  R/Y/G x 4        + Flask dashboard
       │  (actuate)
       ▼
  Vehicles move → camera sees new density → loop repeats
```

| CPS part | In this project |
|---|---|
| Physical system | Roads, vehicles, traffic LEDs |
| Sensors | Camera |
| Computation | Raspberry Pi running Python + YOLOv8 |
| Actuators | Red / yellow / green LEDs |
| Network / software | CSV logs, Flask dashboard |
| Feedback loop | Vehicle count changes signal timing |

## How the adaptive algorithm works

**Green-time table** (guide §12.2):

| Vehicles in the green lane | Green time |
|---|---|
| 0 | 5 s |
| 1–3 | 10 s |
| 4–7 | 15 s |
| 8+ | 20 s (max) |

After green: **yellow 3 s → all-red 1 s → next decision.**

**Fairness / starvation prevention:** the lane with the maximum count
wins; on a tie, the lane next in cyclic order (NORTH → EAST → SOUTH →
WEST) wins; if all lanes are empty, the signal simply cycles in order.
Every lane gets green at least once per full cycle. Green is capped at
20 s and floored at 5 s.

**Example:** counts North=2, East=7, South=1, West=4 → East is busiest
(7 vehicles) → East green for 15 s → yellow 3 s → all red 1 s.

## Hardware

| Item | Qty | Approx. cost (India) |
|---|---|---|
| Raspberry Pi 4 or 5 | 1 | ₹5,000–9,000 |
| Pi camera / USB webcam | 1 | ₹500–2,000 |
| MicroSD card 32/64 GB | 1 | ₹300–700 |
| Power adapter | 1 | ₹600–1,000 |
| Breadboard, jumper wires | 1 set | ~₹200 |
| Red / yellow / green LEDs | 4 each | ~₹60 |
| 220 Ω resistors | 12 | ~₹20 |
| Cardboard / thermocol + toy cars | 1 set | ~₹200–600 |
| **Estimated total** | | **₹6,000–12,000** |

No Raspberry Pi? The whole project runs on a laptop too: simulated
lights (console + dashboard) instead of GPIO LEDs, webcam instead of
Pi camera. See [docs/circuit_diagram.md](docs/circuit_diagram.md).

### GPIO pin table (BCM numbering)

| Direction | Red | Yellow | Green |
|---|---|---|---|
| NORTH | 17 | 27 | 22 |
| EAST | 5 | 6 | 13 |
| SOUTH | 19 | 26 | 21 |
| WEST | 16 | 20 | 12 |

Wiring per LED: `GPIO pin → 220 Ω resistor → LED anode (long leg)`,
`LED cathode (short leg) → GND`. **Always use a resistor.**

## Project structure

```
Smart-Traffic-Light-CPS/
├── main.py                 # entry point: detect -> decide -> lights -> log
├── config.py               # pins, timing, ROI boxes, YOLO settings
├── traffic_controller.py   # fair adaptive algorithm (green time + lane pick)
├── vehicle_detector.py     # YOLOv8 detector + deterministic SimulatedDetector
├── gpio_lights.py          # real Raspberry Pi LEDs (gpiozero)
├── simulated_lights.py     # console lights + traffic_state.json for dashboard
├── dashboard.py            # Flask dashboard (live intersection, /api/*)
├── demo.py                 # offline demo shortcut
├── run_demo.sh / run_dashboard.sh
├── requirements.txt / requirements-pi.txt
├── traffic_log.sample.csv  # example log output
├── tests/                  # pytest suite (controller, ROI, lights, logging)
├── tools/
│   ├── generate_sample_video.py   # makes videos/test_traffic.mp4
│   └── generate_sample_image.py   # makes videos/test_traffic.jpg
├── videos/                 # put test_traffic.mp4 here (generated, not committed)
└── docs/
    ├── report.md           # full college report + viva Q&A
    ├── circuit_diagram.md  # ASCII circuit + pin table
    └── presentation-outline.md
```

## Installation

### Laptop (Windows / macOS / Linux)

```bash
git clone <your-repo-url> Smart-Traffic-Light-CPS
cd Smart-Traffic-Light-CPS
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Raspberry Pi

```bash
sudo apt update && sudo apt install python3-pip python3-venv python3-opencv -y
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-pi.txt
```

The first YOLO run downloads `yolov8n.pt` (~6 MB) automatically.

## How to run

### 1. Offline demo — no camera, no YOLO, no Pi (fastest check)

```bash
python main.py --source synthetic --cycles 4 --fast --no-gui
# or: python demo.py        /        ./run_demo.sh
```

Runs 4 cycles with deterministic simulated traffic, prints counts /
selected direction / green time, writes `traffic_log.csv`, exits cleanly.
Takes ~12 seconds.

### 2. Video file (needs YOLOv8)

```bash
python tools/generate_sample_video.py        # creates videos/test_traffic.mp4
python main.py --source video --video videos/test_traffic.mp4 --no-gui
```

For a real traffic video, drop any `.mp4` at `videos/test_traffic.mp4`.
Toy/drawn cars are often **not** detected by YOLO (it was trained on real
vehicles) — use a real traffic video for meaningful counts.

### 3. Webcam

```bash
python main.py --source camera --camera 0
```

Press `q` in the video window or `Ctrl+C` to stop — lights turn off safely.

### 4. Raspberry Pi with real LEDs

```bash
python main.py --source camera --mode pi
# if you get a permission error: sudo python main.py --source camera --mode pi
```

### 5. Dashboard (second terminal)

```bash
python dashboard.py        # or: ./run_dashboard.sh
# open http://localhost:5000  (on the LAN: http://<pi-ip>:5000)
```

Live 4-way intersection with lights + counts + green timer, refreshing
every 2 s. API: `/api/status`, `/api/latest`, `/api/history?limit=50`.

## v2 — Advanced mode (added 8 Dec 2026)

The basic demo above is the console version. v2 adds the parts that
make it a proper advanced CPS project:

### 6. Visual simulation — cars actually move (no extra install)

```bash
python visual_sim.py
```

A live animated intersection (stdlib `tkinter` only, so it runs on his
Windows PC with the Python he just installed). Cars spawn per lane,
queue up at red, and clear on green. Buttons / keys:

| Key | What it does |
|---|---|
| `E` | Ambulance: spawns one and preempts the signal — its lane gets an immediate green (min 15 s) |
| `P` | Pedestrian crossing: all-red + walk phase after the current green |
| `R` | Rush hour on/off (spawn rates double) |
| `Space` | Pause / resume |

Stats shown live: cycles, cars passed, per-lane queues, average wait,
max queue, emergency preemptions.

### 7. Adaptive vs fixed-time — proof, not just a claim

```bash
python compare.py              # 60 cycles, skewed rush-hour traffic
python compare.py --cycles 120 --seed 7
```

Same traffic through both controllers. On the default run adaptive
cuts average wait by **~55%** vs a fixed 15 s timer (7.8 vs 17.5 cycles,
589 vs 338 cars passed in 60 cycles) and writes `compare_results.csv`.
Use this table in the college report / viva — it answers "why adaptive?"

### 8. Emergency priority (console demo too)

```bash
python main.py --source synthetic --cycles 2 --fast --no-gui --emergency WEST
```

The WEST lane gets green first even with 0 cars there. The controller
also has an anti-starvation guard: a lane cannot win 3 cycles in a row
while another lane has 4+ vehicles waiting.

**Tests:** 59 pass (`pytest -q`) — 49 original + 10 v2 tests covering
emergency priority, the starvation guard, the comparison, and the
visual-sim logic headlessly (no display needed).

### Useful flags

| Flag | Meaning |
|---|---|
| `--source camera\|video\|synthetic` | Frame source |
| `--video PATH` | Video file for `--source video` |
| `--camera N` | Webcam index (default 0) |
| `--mode pi\|simulate` | Real GPIO LEDs vs console lights |
| `--cycles N` | Stop after N cycles (0 = forever) |
| `--fast` | Scale green/yellow/all-red ×0.2 (quick demo) |
| `--no-gui` | No video window (headless / SSH) |
| `--log FILE` | CSV log path (default `traffic_log.csv`) |
| `--emergency DIR` | v2: that lane gets an immediate green on cycle 1 |

## Calibration

The lane boxes are defined for a 640×480 frame in `config.py`
(`LANE_REGIONS`): NORTH (220,0,420,180), EAST (420,160,640,320),
SOUTH (220,300,420,480), WEST (0,160,220,320). A vehicle belongs to a
lane when the **centre of its bounding box** falls inside that lane's
box. If your camera angle differs, run the program, watch the yellow
lane boxes on screen, and adjust the coordinates until vehicles fall
in the correct boxes. Test with 5–10 different frames.

## Tests

```bash
python -m pytest -v
```

Covers: green-time table for all bands, tie-fairness, cyclic/starvation
behaviour, all-zero case, ROI centre-point assignment (incl. outside
region → not counted), simulated-lights state machine (only one green,
yellow transition, all-red, cleanup off), CSV header/rows, and a full
2-cycle synthetic smoke run.

## Test cases (from the guide)

| ID | Condition | Expected result | Covered by |
|---|---|---|---|
| T1 | No vehicles in any lane | Normal cyclic signal | `test_traffic_controller.py` |
| T2 | North has most vehicles | North gets green | `test_traffic_controller.py` |
| T3 | East & West tie | Next fair direction gets green | `test_traffic_controller.py` |
| T4 | 8+ vehicles in one lane | Green time = 20 s | `test_traffic_controller.py` |
| T5 | Camera disconnected | Error message shown | `main.py` + `test_logging.py` |
| T6 | Vehicle outside region | Vehicle not counted | `test_detector_roi.py` |
| T7 | Program interrupted | LEDs turn off safely | `test_lights.py`, `main.py` |
| T8 | Video file ends | Program stops safely | `main.py` + `test_logging.py` |

## Troubleshooting

| Problem | Fix |
|---|---|
| Camera not opening | Try `--camera 1`; check the camera is not used by another app |
| `ultralytics is not installed` | `pip install ultralytics`, or use `--source synthetic` |
| YOLO very slow on Pi | Use `yolov8n.pt` (already the smallest), reduce frame size |
| LEDs not glowing | Check LED polarity (long leg = +) and pin numbers in `config.py` |
| LED burns out | You forgot the 220 Ω resistor — always use one |
| Vehicle count is wrong | Recalibrate `LANE_REGIONS` in `config.py` |
| Toy cars not detected | YOLO knows real vehicles — use a real traffic video / printed car images |
| `gpiozero` import error on laptop | Use `--mode simulate` (default) |
| Dashboard not updating | Run `main.py` first so `traffic_log.csv` exists |

## Limitations & future scope

- Depends on camera angle, lighting and detection speed; not tested at
  night or in bad weather.
- YOLOv8n may miss small/toy vehicles; it detects car, bus, truck,
  motorcycle, bicycle only.
- Prototype only — no industrial-grade validation for real roads.
- Future: emergency-vehicle priority, pedestrian detection, cloud
  dashboard, multi-junction coordination, reinforcement-learning timing.

## License

MIT — see [LICENSE](LICENSE).
