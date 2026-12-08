# Presentation Outline — Smart Traffic Light CPS

10 slides, ~10 minutes. Speaker notes are in italics.

## Slide 1 — Title

**Adaptive Smart Traffic Light Control System Using Computer Vision
and Raspberry Pi**
*Cyber-Physical System project — your name, college, date.*
*One line: "Fixed timers waste time. This light watches the road."*

## Slide 2 — Problem

- Fixed-time signals: 30 s green even on an empty road.
- Crowded roads don't get enough green; empty roads waste green.
- Manual control is slow and inefficient.
- *Ask the room: "Have you waited at a red light with no cars around?"*

## Slide 3 — Proposed Solution

- Camera observes all four roads.
- Raspberry Pi counts vehicles with YOLOv8.
- Algorithm gives the busiest lane more green time.
- LEDs show the signal on a tabletop road model.
- *Demo hook: "I'll show it running live in a minute."*

## Slide 4 — CPS Architecture

| CPS part | Here |
|---|---|
| Sensor | Camera |
| Computation | Raspberry Pi + Python + YOLOv8 |
| Actuator | Red / yellow / green LEDs |
| Feedback | Vehicle count → signal timing |

*Diagram: camera → Pi → LEDs, with the count feeding back.*

## Slide 5 — Hardware & Software

- Hardware: Raspberry Pi 4/5, Pi camera / webcam, 12 LEDs, 12× 220 Ω
  resistors, breadboard, road model.
- Software: Python 3.9+, OpenCV, Ultralytics YOLOv8, gpiozero, Flask.
- *Point at the model on the table while naming parts.*

## Slide 6 — Algorithm

1. Capture frame.
2. YOLOv8 detects vehicles (car, bus, truck, motorcycle, bicycle).
3. Centre of each bounding box → lane (ROI boxes).
4. Busiest lane wins; tie → next in cyclic order; all empty → cycle.
5. Green time: 0→5 s, 1–3→10 s, 4–7→15 s, 8+→20 s; then yellow 3 s,
   all-red 1 s.
6. Log the cycle to CSV.
- *Work the example: N=2, E=7, S=1, W=4 → East green, 15 s.*

## Slide 7 — Results (live demo)

- Run `./run_demo.sh` and show the terminal: counts, chosen direction,
  green time changing per cycle.
- Open the dashboard at `http://localhost:5000`: live intersection.
- Show `traffic_log.csv` rows.
- *If the demo fails live, fall back to the recorded run / sample CSV.*

## Slide 8 — Advantages

- Less waiting on empty roads (empty road: 30 s fixed → 5 s adaptive,
  ~83% lower).
- Busy lanes get the time they actually need.
- Low-cost prototype (~₹6,000–12,000), scalable concept.
- Data logged for analysis.

## Slide 9 — Limitations

- Depends on camera angle, lighting, detection speed.
- YOLOv8n may miss small / toy vehicles; night and rain untested.
- Prototype only — not validated for real roads.
- *Say this plainly; examiners respect honest limits.*

## Slide 10 — Future Scope & Thank You

- Emergency-vehicle priority, pedestrian detection, cloud dashboard,
  multi-junction coordination, reinforcement-learning timing.
- **Thank you — questions?**
- *Keep the viva Q&A from `docs/report.md` §10 ready.*
