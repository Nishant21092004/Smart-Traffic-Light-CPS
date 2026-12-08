# Smart Traffic Light CPS — Circuit Diagram

## ASCII circuit (one direction shown; repeat for all four)

```
Raspberry Pi (BCM numbering)
┌─────────────────────────────┐
│                             │
│  GPIO 17 ──[220Ω]──▶|── GND │   NORTH RED
│  GPIO 27 ──[220Ω]──▶|── GND │   NORTH YELLOW
│  GPIO 22 ──[220Ω]──▶|── GND │   NORTH GREEN
│                             │
│  GPIO  5 ──[220Ω]──▶|── GND │   EAST RED
│  GPIO  6 ──[220Ω]──▶|── GND │   EAST YELLOW
│  GPIO 13 ──[220Ω]──▶|── GND │   EAST GREEN
│                             │
│  GPIO 19 ──[220Ω]──▶|── GND │   SOUTH RED
│  GPIO 26 ──[220Ω]──▶|── GND │   SOUTH YELLOW
│  GPIO 21 ──[220Ω]──▶|── GND │   SOUTH GREEN
│                             │
│  GPIO 16 ──[220Ω]──▶|── GND │   WEST RED
│  GPIO 20 ──[220Ω]──▶|── GND │   WEST YELLOW
│  GPIO 12 ──[220Ω]──▶|── GND │   WEST GREEN
│                             │
│  GND ───────────────────────│── common ground rail
└─────────────────────────────┘

▶|  = LED, anode (LONG leg) on the resistor side,
     cathode (SHORT leg) to GND.
[220Ω] = 220 ohm resistor, one per LED (12 total).
```

## Pin table

| Direction | Red LED | Yellow LED | Green LED |
|---|---|---|---|
| NORTH | GPIO 17 | GPIO 27 | GPIO 22 |
| EAST | GPIO 5 | GPIO 6 | GPIO 13 |
| SOUTH | GPIO 19 | GPIO 26 | GPIO 21 |
| WEST | GPIO 16 | GPIO 20 | GPIO 12 |

## Breadboard layout (suggested)

```
        NORTH LEDs
      R(17) Y(27) G(22)
          ┌───────┐
          │  road │
WEST      │ model │      EAST
R Y G     │       │    R Y G
16 20 12  └───────┘  5 6 13
      R(19) Y(26) G(21)
        SOUTH LEDs

Each LED: GPIO → 220Ω resistor → LED anode → LED cathode → GND rail.
Use one common GND rail; any Pi GND pin works (e.g. pins 6, 9, 14, 20).
```

## Parts

- 12× LEDs (4 red, 4 yellow, 4 green), 5 mm
- 12× 220 Ω resistors
- ~30 jumper wires (male-to-female for Pi → breadboard)
- 1× breadboard, Raspberry Pi 4/5, Pi camera or USB webcam

## Safety

1. Always use a 220 Ω resistor per LED — an LED connected directly to
   GPIO will burn out and can damage the pin.
2. Long leg = anode (+) → resistor side. Short leg = cathode (−) → GND.
3. Double-check pin numbers against `config.py` before powering on.
4. Use a proper 5 V / 3 A Pi power adapter; shut the Pi down properly
   before removing power.
5. **Prototype only — never connect to real traffic-light hardware.**
