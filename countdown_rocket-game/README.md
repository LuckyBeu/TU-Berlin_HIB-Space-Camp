# Countdown & Rocket Docking (Pico 2 W)

MicroPython slave for a Raspberry Pi Pico 2 W driving a 32×8 WS2812 LED matrix.
Part of the **TU Berlin HIB Space Camp**. The Pico shows the mission's
synchronized countdown and runs the **Docking** mini-game (exercise 3).

## Overview

The Pico is a slave of the Raspberry Pi (game master), which acts as the WiFi
access point. Over UDP (port 5005) the Pico receives commands and switches
between two modes:

- **Countdown** – shows the remaining time as `SS:cc` (seconds : hundredths).
  While idle, a welcome banner scrolls across the matrix.
- **Docking** – a two-phase mini-game that reports the result (win/lose) back to
  the Pi over UDP.

```
Raspberry Pi (AP, game master)  ──UDP:5005──▶  Pico 2 W (this firmware)
                                ◀──────────────  {"cmd":"result","win":bool}
```

## On-Matrix Flow

1. **Boot & self-test** – brief pixel test, then connect to the AP.
2. **Idle** – "WELCOME TO SPACE-CAMP" scrolls across as a banner. Pressing
   either docking button now sends `{"cmd":"start_mission"}` to the Pi, which
   starts a new mission (2 s cooldown against double presses; presses are
   ignored while a countdown or the docking game is running).
3. **Countdown** – on `start` from the Pi the matrix counts down
   (color changes at the warning/critical thresholds, blinks at zero).
4. **Docking** – on `{"cmd":"game","mode":"docking"}` the mini-game starts:
   - *Phase 1 (flight):* dodge obstacles while the world scrolls left.
   - *Phase 2 (docking):* a space station slides in from the right and the
     rocket drives toward it. Fly into the docking port (green lights; they
     turn red while the rocket is not lined up) until the nose touches the
     back wall. Touching the hull, a solar panel or a position light is a crash.
   - *Feedback:* on a crash the impact point blinks red; when docked the whole
     station blinks green.

   ```
   . B . B .      W = hull          B = solar panel
   . B . B .      R = position light (blinks)
   R W W W W      G = docking-port light
   G . . W W   <- docking port (rows with G)
   G . . W W   <-
   R W W W W      The station is defined as a sprite in config.py
   . B . B .      (DOCK_STATION_SPRITE) and can be redesigned there.
   . B . B .
   ```
5. **Mission complete** – a won docking (the last exercise) shows
   "MISSION CANCELLED" as a looping banner until a new mission begins.

## Files

| File | Description |
|------|-------------|
| `main.py` | Entry point: WiFi connect + UDP router (countdown/game mode). |
| `countdown.py` | Countdown logic and `SS:cc` rendering. |
| `docking.py` | `DockingGame` with `run()` → `True` (docked) / `False` (crash/timeout). |
| `display.py` | WS2812 driver for the serpentine-wired 32×8 matrix. |
| `scroller.py` | Non-blocking horizontal text scroller. |
| `netsync.py` | WiFi connection and non-blocking UDP listener/sender. |
| `config.py` | Pins, network, colors, 5×7 font, gameplay/timing constants. |

## Network Protocol

All messages are newline-free JSON objects over UDP on port **5005** on the
Pi's `192.168.4.x` network.

| Message | Direction | Payload |
|---------|-----------|---------|
| Start countdown | Pi → Pico | `{"cmd":"start","ms":<remaining>}` |
| Pause / Resume | Pi → Pico | `{"cmd":"pause"}` / `{"cmd":"resume"}` |
| Correct drift | Pi → Pico | `{"cmd":"sync","ms":<remaining>}` |
| Reset (idle) | Pi → Pico | `{"cmd":"reset"}` |
| Start game | Pi → Pico | `{"cmd":"game","mode":"docking"}` |
| Result | Pico → Pi | `{"cmd":"result","win":true\|false}` |
| Start mission | Pico → Pi (unicast to `PI_IP`) | `{"cmd":"start_mission"}` |

## Requirements

- Raspberry Pi Pico 2 W with **MicroPython** firmware
- 32×8 WS2812 LED matrix (serpentine-wired) on `LED_PIN`
- Two buttons (up/down) for the docking game on `DOCK_BTN_UP_PIN` / `DOCK_BTN_DOWN_PIN`
- `mpremote` on the development machine

## Configuration

All settings live in [`config.py`](config.py), including:

- **Hardware:** `LED_PIN`, `LED_COUNT`, `DISPLAY_WIDTH/HEIGHT`, `DEFAULT_BRIGHTNESS`
- **Network:** `WIFI_SSID`, `WIFI_PASSWORD`, `UDP_PORT`
- **Countdown colors/thresholds:** `WARNING_THRESHOLD_S`, `CRITICAL_THRESHOLD_S`
- **Docking timing/geometry:** the `DOCK_*` constants
- **Space station look:** `DOCK_STATION_SPRITE` (max 5 wide, 8 high) and the
  `DOCK_COLOR_*` colors

## Deployment

```powershell
# Copy all files onto the Pico
mpremote cp config.py display.py netsync.py countdown.py scroller.py main.py docking.py :

# (Re)start the firmware
mpremote reset
```

After a (soft) reset, `main.py` starts automatically.

## License

Open source under the MIT License. Part of the TU Berlin HIB Space Camp project.
