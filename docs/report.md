# Smart Traffic Light CPS — Project Report

**Title:** Adaptive Smart Traffic Light Control System Using Computer
Vision and Raspberry Pi — a Cyber-Physical System (CPS) prototype

## 1. Abstract

This project presents an adaptive smart traffic light control system
using computer vision and Raspberry Pi. Traditional traffic lights use
fixed timing and often cause unnecessary waiting when traffic density
changes. The proposed system captures traffic video using a camera,
detects vehicles using a YOLOv8 object detection model and dynamically
changes green-light duration based on vehicle count. The system
controls physical LED traffic signals through Raspberry Pi GPIO pins
and logs traffic data for analysis. The prototype demonstrates how
cyber-physical systems can improve traffic signal efficiency using
real-time sensing, computation and actuation.

## 2. Introduction

Urban traffic congestion is a major problem in many cities. Fixed-time
traffic signals cannot react to changing traffic conditions. During low
traffic, vehicles may wait unnecessarily even when other roads are
empty. During high traffic, a fixed signal may not provide enough green
time to crowded lanes. A smart traffic light system can solve this
problem by measuring vehicle density and adjusting signal timing
automatically. This project uses a camera as the sensing device,
Raspberry Pi as the controller and LEDs as traffic signal actuators.

## 3. Problem Statement

To design and implement a cyber-physical smart traffic light system
that detects vehicle density in real time and controls traffic signal
timing automatically to reduce unnecessary waiting time.

## 4. Objectives

1. To detect vehicles using a camera and an object detection model.
2. To count vehicles lane-wise.
3. To design an adaptive traffic signal timing algorithm.
4. To control physical traffic LEDs using Raspberry Pi.
5. To log traffic data for analysis.
6. To demonstrate a working CPS prototype.

## 5. Methodology

The system captures video frames from a camera. Each frame is
processed using a YOLOv8 object detection model to identify vehicle
classes such as cars, buses, trucks, motorcycles and bicycles. The
image is divided into four lane regions (regions of interest). The
centre point of each detected vehicle's bounding box is used to assign
it to a lane. The vehicle count of each lane is passed to the traffic
controller. The controller selects the lane with the highest traffic
density while maintaining fairness using cyclic priority. The Raspberry
Pi then activates the corresponding green LED and keeps other
directions red. The system logs vehicle count, selected direction and
green time in a CSV file, and a Flask dashboard shows the live state.

### 5.1 CPS feedback loop

```
sense (camera) -> compute (YOLOv8 + controller) -> actuate (LEDs)
        ^                                              |
        └────── vehicles move, density changes ─────────┘
```

### 5.2 Adaptive algorithm

| Vehicles in the green lane | Green time |
|---|---|
| 0 | 5 s |
| 1–3 | 10 s |
| 4–7 | 15 s |
| 8+ | 20 s |

After green: yellow 3 s, then all-red 1 s, then the next decision.
Lane selection: the lane with the maximum count wins; on a tie the
lane next in cyclic order (NORTH → EAST → SOUTH → WEST) wins; if all
lanes are empty the signal follows the plain cyclic order. This
prevents starvation — no lane waits forever — and the 20 s cap stops
one busy lane from monopolising the junction.

### 5.3 Worked example

Counts: North=2, East=7, South=1, West=4. The highest count is East
(7 vehicles) → East gets green for 15 s (4–7 band) → yellow 3 s →
all-red 1 s → next decision.

## 6. Hardware and Software Used

**Hardware:** Raspberry Pi 4 or 5; Pi camera or USB webcam; 12 LEDs
(4 red, 4 yellow, 4 green); 12× 220 Ω resistors; breadboard; jumper
wires; microSD card; power adapter; cardboard/thermocol road model.

**Software:** Raspberry Pi OS; Python 3.9+; OpenCV; Ultralytics
YOLOv8 (yolov8n.pt, confidence 0.35); gpiozero; Flask; pytest.

**GPIO pins (BCM):** NORTH 17/27/22, EAST 5/6/13, SOUTH 19/26/21,
WEST 16/20/12 (red/yellow/green). Full wiring: see
[`circuit_diagram.md`](circuit_diagram.md).

**Lane regions (640×480 frame):** NORTH (220,0,420,180),
EAST (420,160,640,320), SOUTH (220,300,420,480), WEST (0,160,220,320).

## 7. Results

The system was tested in three modes: offline synthetic traffic,
a generated traffic video, and (on the Pi) a live camera with LEDs.

**Offline demo (deterministic, reproducible):**

| Cycle | Counts (N/E/S/W) | Selected | Green |
|---|---|---|---|
| 1 | 0 / 0 / 0 / 0 | NORTH (cyclic) | 5 s |
| 2 | 2 / 5 / 1 / 0 | EAST | 15 s |
| 3 | 9 / 3 / 4 / 2 | NORTH | 20 s |
| 4 | 1 / 1 / 6 / 6 | SOUTH (tie, cyclic) | 15 s |

Every cycle was written to `traffic_log.csv` and shown live on the
Flask dashboard. All 30+ automated tests pass (`pytest -v`), covering
the timing table, tie-fairness, cyclic/starvation behaviour, ROI
assignment, the lights state machine and CSV logging.

**Observed improvements vs fixed 30 s timing** (guide §26, to be
re-measured on your own runs and replaced with your numbers):

| Scenario | Fixed waiting | Smart waiting | Improvement |
|---|---|---|---|
| Low traffic on North | 30 s | 10 s | 66.7% lower |
| Heavy traffic on East | 30 s | 15 s | Better allocation |
| Empty road | 30 s | 5 s | 83.3% lower |

## 8. Conclusion

The project successfully demonstrates a cyber-physical traffic
management system. It combines sensing, computation and actuation to
control a physical traffic light prototype. The system improves over
fixed-time signals by adapting signal duration based on real-time
vehicle density, while cyclic fairness guarantees no lane starves.

## 9. Future Scope

Emergency vehicle priority; pedestrian crossing support; cloud
dashboard; mobile app; reinforcement-learning signal optimisation;
multi-junction coordination; night/low-light mode; number-plate
recognition.

## 10. Viva Questions & Answers

**Q1. Why is this a cyber-physical system?**
Because it connects the physical world and computation. The camera
senses physical traffic, the Raspberry Pi processes data, and physical
LEDs act as traffic signals — with a feedback loop between them.

**Q2. Why did you use YOLOv8?**
YOLOv8 is a modern object detection model with pretrained weights and
Python support. The lightweight `yolov8n` model detects vehicle
classes such as cars, buses, trucks and motorcycles in real time.

**Q3. What is the role of the Raspberry Pi?**
It is the central controller: it captures video, runs detection,
makes decisions and controls the LEDs.

**Q4. What happens if no vehicles are detected?**
The system follows a normal cyclic signal pattern with minimum green
time (5 s).

**Q5. What is starvation in traffic control?**
Starvation means one lane waits too long because other lanes keep
getting priority. This project avoids it with cyclic fairness and a
maximum green time of 20 s.

**Q6. Why use a yellow light?**
Yellow gives a warning period before changing to red, making the
signal cycle safer and more realistic.

**Q7. What are the limitations?**
The system depends on camera angle, lighting and detection speed. It
is a prototype and is not safe for real traffic deployment without
industrial-grade validation.

**Q8. Can it detect emergency vehicles?**
Yes, in v2 (8 Dec 2026): `visual_sim.py` (key `E`) and
`main.py --emergency WEST` give the ambulance lane an immediate
green (min 15 s), preempting the current cycle. In a real deployment
the trigger would come from a YOLO class / siren sensor; here the
priority logic itself is implemented and tested.

**Q9. Fixed vs adaptive signals?**
Fixed lights use predefined timing. Adaptive lights change timing
based on real-time traffic conditions.

**Q10. What data is stored?**
Timestamp, vehicle count per direction, selected green direction and
green duration — in `traffic_log.csv`.

## 11. Safety note

This is a tabletop college prototype. Do not test on real roads and
do not connect it to actual traffic signal hardware. Use only
low-voltage LEDs with 220 Ω resistors.
