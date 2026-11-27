# HIB Space Camp

An interactive, multi-device space mission built for the **TU Berlin HIB Space
Camp**. The player wears a glove with fingertip buttons and solves three tasks
at physical stations, coordinated by a Raspberry Pi and two Raspberry Pi Pico 2 W
over a local WiFi network.

```
                 ┌─────────────────────────┐
                 │      Raspberry Pi       │
                 │   (space-camp, master)  │
                 │  - mission flow & audio │
                 │  - glove (buttons/LEDs) │
                 │  - WiFi access point    │
                 └───────────┬─────────────┘
                             │ UDP (port 5005)
              ┌──────────────┴───────────────┐
   ┌──────────▼──────────┐       ┌───────────▼─────────────┐
   │      Pico 2 W       │       │        Pico 2 W         │
   │     kabelsalat      │       │  countdown_rocket-game  │
   │  cable-wiring game  │       │  countdown, start button│
   │                     │       │  docking game           │
   └─────────────────────┘       └─────────────────────────┘
```

## Subprojects

| Folder | Runs on | Details |
|--------|---------|---------|
| [`space-camp/`](space-camp/README.md) | Raspberry Pi (Python 3) | Mission flow, glove, audio, UDP server, autostart service, access point setup |
| [`kabelsalat/`](kabelsalat/README.md) | Pico 2 W (MicroPython) | Task 2: cable-wiring game |
| [`countdown_rocket-game/`](countdown_rocket-game/README.md) | Pico 2 W (MicroPython) | Countdown display, start button, task 3: docking game |
| `3d_files_for_printing/` | – | STL files for the glove |

## Mission Flow

1. **Start:** press either button on the rocket Pico while its welcome banner
   scrolls. The Pi plays the welcome track (background ambience runs throughout).
2. **Three tasks**, each preceded by a short pause (time to walk over) and an
   announcement, and followed by a win track:

   | # | Task | Runs on | Goal |
   |---|------|---------|------|
   | 1 | **Finger Yoga** | Pi + glove | Press the lit fingertip buttons: 10 random steps, never the same finger twice in a row, 30 s in total. |
   | 2 | **Kabelsalat** | Kabelsalat Pico | Patch the cables in the shown order within 60 s. |
   | 3 | **Docking** | Rocket Pico | Dodge obstacles, then fly into the space station's docking port. |

3. **End:** all three solved → win track; any task failed → game over.
   The Pi then waits for the next button press.

## Network Protocol

UDP port **5005** on the Pi's access point network `192.168.4.x`
(SSID `SpaceCamp`, Pi = `192.168.4.1`). One JSON object per datagram.

| Message | Direction | Payload |
|---------|-----------|---------|
| Start mission (button) | Rocket Pico → Pi (unicast) | `{"cmd":"start_mission"}` |
| Start minigame | Pi → Picos (broadcast) | `{"cmd":"game","mode":"kabelsalat"\|"docking"}` |
| Countdown | Pi → Picos (broadcast) | `{"cmd":"start"\|"sync","ms":<remaining>}` |
| Reset / abort | Pi → Picos (broadcast) | `{"cmd":"reset"}` |
| Minigame result | Pico → Pi (unicast) | `{"cmd":"result","win":true\|false}` |

Both Picos receive every broadcast; each only starts its own `mode`.

## Quick Start

1. **Pi:** set up the `SpaceCamp` access point, install `mpg123` and the
   autostart service, see [`space-camp/README.md`](space-camp/README.md).
2. **Picos:** flash MicroPython and copy the files with `mpremote`, see the
   READMEs in [`kabelsalat/`](kabelsalat/README.md) and
   [`countdown_rocket-game/`](countdown_rocket-game/README.md).
3. Power on the Pi and both Picos. When the welcome banner scrolls, press a
   button on the rocket Pico to start a mission. No computer needed.

## License

This project is part of the TU Berlin HIB Space Camp project.
