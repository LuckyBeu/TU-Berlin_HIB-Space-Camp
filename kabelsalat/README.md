# Kabelsalat

Cable-wiring mini-game for a Raspberry Pi Pico 2 W, built for the
**TU Berlin HIB Space Camp**.

## Overview

Kabelsalat is exercise 2 of the Space Camp project and runs as a MicroPython
slave on a Pico 2 W. On boot the Pico connects to the Raspberry Pi's WiFi access
point (game master), waits for a UDP game command, runs the wiring round, and
reports the result (win/lose) back over UDP.

```
Raspberry Pi (AP, game master)  ──UDP:5005──▶  Pico 2 W (this firmware)
                                ◀──────────────  {"cmd":"result","win":bool}
```

### Hardware Model

Common-anode LEDs, cathode → GPIO ("switching to ground"):

- **Upper row** (`LED_1_1..LED_1_5`): drive the pin LOW → LED lights;
  set it to high-Z (input) → LED off.
- **Lower row** (`LED_2_1..LED_2_5`): never driven by the Pico. A lower LED
  lights passively once the player patches its socket to an upper socket that is
  currently held LOW. The Pico only reads these pins (input + pull-up) to detect
  the connection.

## Gameplay

A hidden permutation maps each lower LED to one upper LED. One upper target LED
lights at a time (the newest one blinks); the player patches the matching lower
socket to it. When the correct lower LED lights (grounded through the cable),
that step is locked in and the next upper LED lights up. Wiring all five
correctly wins the round.

## Project Structure

```
kabelsalat
├── config.py        # configuration (pins, network, timing)
├── game.py          # game logic and flow
├── main.py          # entry point: WiFi connect + UDP router
├── netsync.py       # WiFi connection and UDP listener/sender
└── README.md
```

## Requirements

- Raspberry Pi Pico 2 W with **MicroPython** firmware
- Two rows of 5 LEDs (common anode) on the configured GPIOs
- Patch cables/sockets to connect the rows
- `mpremote` on the development machine

## Deployment

```powershell
# Clone the repository
git clone git@github.com:LuckyBeu/TU-Berlin_HIB-Space-Camp.git
cd TU-Berlin_HIB-Space-Camp/kabelsalat

# Copy all files onto the Pico
mpremote cp config.py game.py netsync.py main.py :

# (Re)start the firmware
mpremote reset
```

## Configuration

All settings live in [`config.py`](config.py), e.g.:

- Hardware pins (`LED_1_1..LED_1_5`, `LED_2_1..LED_2_5`, `KABEL_LED_COUNT`)
- Network parameters (`WIFI_SSID`, `WIFI_PASSWORD`, `UDP_PORT`)
- Timing (`KABEL_FRAME_MS`, `KABEL_BLINK_MS`, `KABEL_CONNECT_STABLE_MS`,
  `KABEL_GAME_DURATION_MS` as safety timeout)

Adjust these values to your hardware before starting.

## Network Protocol

All messages are JSON objects over UDP on port **5005** on the Pi's
`192.168.4.x` network.

| Message | Direction | Payload |
|---------|-----------|---------|
| Start game | Pi → Pico | `{"cmd":"game","mode":"kabelsalat"}` |
| Abort | Pi → Pico | `{"cmd":"reset"}` |
| Result | Pico → Pi | `{"cmd":"result","win":true\|false}` |

## Components

| File | Description |
|------|-------------|
| [`main.py`](main.py) | WiFi connect (knight-rider feedback) + UDP router. |
| [`game.py`](game.py) | Game logic and flow. |
| [`netsync.py`](netsync.py) | WiFi connection and UDP broadcast listener/sender. |
| [`config.py`](config.py) | Central configuration for pins, network and timing. |

## License

Open source under the MIT License. Part of the TU Berlin HIB Space Camp project.