# Space Camp Game

Central game master of the **TU Berlin HIB Space Camp**, running on a Raspberry Pi
(e.g. Model 3B+). The player wears a glove with fingertip buttons and works
through a sequence of three exercises. The Pi plays audio, reads the glove, and
starts the mini-games on two Pico 2 W slaves over UDP.

## Overview

The Raspberry Pi is the WiFi access point (`SpaceCamp`, `192.168.4.1`) and game
master. Each Pico runs a mini-game locally and reports the result (win/lose)
back over UDP.

```
Raspberry Pi (space-camp, master)
  ├─ Game loop & audio
  ├─ Glove (buttons/LEDs)
  └─ WiFi access point
        │ UDP (port 5005)
        ├──────────────▶ Pico 2 W: kabelsalat (cable-wiring game)
        └──────────────▶ Pico 2 W: countdown_rocket-game (countdown + docking)
```

## Mission Flow

`main.py` runs until Ctrl+C: it waits for the start button on the rocket Pico
(`{"cmd":"start_mission"}`), plays one mission, then waits for the next press.
Packets that arrive while a mission is running (extra button presses, late
results) are discarded before waiting again. Each mission gets a new random
Finger Yoga sequence.

The mission consists of three exercises, played in a fixed order:

| # | Exercise | Runs on | Description |
|---|----------|---------|-------------|
| 1 | **Finger Yoga** | Raspberry Pi (glove) | Press a random button sequence within one shared time budget. |
| 2 | **Kabelsalat** | Kabelsalat Pico | Connect the cables in the correct order. |
| 3 | **Docking** | Rocket Pico | Fly a rocket through obstacles and dock at the station. |

Before each task the Pi pauses (`TASK_PAUSE_TIME`) and plays the task
announcement; after a won task it plays that task's win track. All three
completed → **success** (final win track). Failing any exercise → **game over**.

## Project Structure

```
space-camp
├── src
│   ├── main.py                     # entry point
│   ├── game
│   │   ├── game_loop.py            # mission flow
│   │   └── stations.py             # station/exercise definitions
│   ├── hardware
│   │   └── glove.py                # glove (buttons/LEDs via GPIO)
│   ├── audio
│   │   └── audio_player.py         # audio playback (mpg123 / aplay), volume
│   ├── network
│   │   └── countdown_server.py     # UDP server (countdown, minigames, start button)
│   └── config
│       └── settings.py             # pins, network, timing, audio paths
├── assets
│   └── audio                       # MP3 tracks (referenced in settings.py)
├── deploy                          # systemd autostart service + installer
├── tests                           # pytest, uses fakes (no hardware needed)
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Configuration

All settings live in [`src/config/settings.py`](src/config/settings.py):

- **Network:** `UDP_PORT`, `BROADCAST_ADDR`, `AP_BIND_IP`, `AP_BIND_TIMEOUT`, `SYNC_INTERVAL`
- **Timing:** `FINGER_YOGA_TIME` (total Finger Yoga time), `KABELSALAT_TIME`
  (total Kabelsalat time, hard limit), `COUNTDOWN_TIME` (fallback for stations
  without their own duration), `BUTTON_DEBOUNCE_TIME`, `TASK_PAUSE_TIME`
  (pause before each task announcement, so the player can walk to the task)
- **GPIO:** `BUTTON_PINS`, `LED_PINS` (glove)
- **Audio:** `AUDIO_TRACKS` (name → MP3/WAV path), `AUDIO_VOLUME_DB` (output
  level in dB, e.g. `-3.0`; set on the ALSA mixer `AUDIO_MIXER_CARD` /
  `AUDIO_MIXER_CONTROL` at every start)

## Network Protocol

UDP on port **5005** on the Pi's `192.168.4.x` network.

| Message | Direction | Payload |
|---------|-----------|---------|
| Countdown | Pi → Pico | `{"cmd":"start"\|"sync","ms":<remaining>}` |
| Reset / abort | Pi → Pico | `{"cmd":"reset"}` |
| Start game | Pi → Pico | `{"cmd":"game","mode":"kabelsalat"\|"docking"}` |
| Result | Pico → Pi | `{"cmd":"result","win":true\|false}` |
| Start mission | Rocket Pico → Pi | `{"cmd":"start_mission"}` |

## Setup

1. **Hardware:** Wire the glove buttons/LEDs to the GPIO pins from `settings.py`.
2. **Access point:** Set up the Raspberry Pi as the `SpaceCamp` AP (`192.168.4.1`).
   See [Access Point Setup](#access-point-setup) below.
3. **Dependencies:** `pip install -r requirements.txt` and `sudo apt install mpg123`
   (MP3 playback; the audio tracks are part of the repository).
4. **Picos:** Flash and power on both Pico slaves (they auto-connect to the AP).
5. **Autostart:** see [Autostart on boot](#autostart-on-boot).

## Access Point Setup

Turn the Raspberry Pi into a standalone WiFi access point named **`SpaceCamp`**
at `192.168.4.1`. The Picos connect to this network to receive game commands.

> Uses **NetworkManager** on Raspberry Pi OS (Bookworm). Run all commands with
> `sudo`.

### 1. Create the access point

```bash
# Create the SpaceCamp AP on the built-in WiFi (wlan0)
sudo nmcli device wifi hotspot \
  ifname wlan0 \
  con-name SpaceCamp \
  ssid SpaceCamp \
  password "spacecamp123"

# Fix the subnet so the Pi is reachable at 192.168.4.1
sudo nmcli connection modify SpaceCamp \
  ipv4.method shared \
  ipv4.addresses 192.168.4.1/24

# Start the AP automatically on boot
sudo nmcli connection modify SpaceCamp connection.autoconnect yes

# Disable WiFi power saving: with it on, the Pi's Broadcom chip in AP mode
# drops the Picos (they get an IP but receive no packets)
sudo nmcli connection modify SpaceCamp 802-11-wireless.powersave 2

# Bring it up now
sudo nmcli connection up SpaceCamp
```

### 2. Verify

```bash
ip addr show wlan0                 # expect 192.168.4.1/24
sudo nmcli connection show SpaceCamp   # shows the AP + connected Picos
```

Make sure WiFi isn't soft-blocked if the network doesn't appear:

```bash
sudo rfkill unblock wlan
```

### 3. Match the game configuration

These must match the AP settings above
(in [`src/config/settings.py`](src/config/settings.py)):

| Setting | Value |
|---------|-------|
| `AP_BIND_IP` | `192.168.4.1` |
| `BROADCAST_ADDR` | `192.168.4.255` |
| `UDP_PORT` | `5005` |

The Pico firmware must use the same SSID/password (`SpaceCamp` /
`spacecamp123`) and the same `UDP_PORT`.

### Troubleshooting

| Symptom | Fix |
|---------|-----|
| `SpaceCamp` network not visible | `sudo rfkill unblock wlan`; check `sudo nmcli connection show SpaceCamp`. |
| Pi not at `192.168.4.1` | Re-apply `ipv4.addresses 192.168.4.1/24`, then `sudo nmcli connection up SpaceCamp`. |
| Pico connects but gets no game command | Confirm `BROADCAST_ADDR=192.168.4.255` and that the server bound to `192.168.4.1` (see server startup log). |
| AP doesn't start on boot | Ensure `connection.autoconnect yes` is set. |
| Picos get an IP but are not reachable / keep reconnecting | Disable WiFi power saving (`802-11-wireless.powersave 2`, see above) and check the power supply: `vcgencmd get_throttled` should be `0x0` (undervoltage destabilises the WiFi chip). |

## Run

```bash
cd space-camp/src
python3 main.py
```

## Autostart on boot

A systemd service starts the game master automatically when the Pi boots, so
the game can be played without a computer: power on the Pi and the Picos,
wait for the welcome banner, press the start button.

Install once (from the `space-camp` folder on the Pi):

```bash
sudo ./deploy/install-service.sh
```

The service ([`deploy/spacecamp.service`](deploy/spacecamp.service)) runs
`src/main.py` as user `hib`, waits for the access point address, restarts the
game after a crash and stops it like Ctrl+C (GPIO and audio are cleaned up).

| Task | Command |
|------|---------|
| Status | `systemctl status spacecamp` |
| Live log | `journalctl -u spacecamp -f` |
| Stop / start / restart | `sudo systemctl stop\|start\|restart spacecamp` |
| Disable autostart | `sudo systemctl disable --now spacecamp` |

> Stop the service (`sudo systemctl stop spacecamp`) before running
> `python3 main.py` by hand, otherwise UDP port 5005 is already in use.
> After updating the code, run `sudo systemctl restart spacecamp`.

## Tests

The tests replace glove, audio and network with fakes, so they also run on a
normal PC (no Raspberry Pi, `RPi.GPIO` or `aplay` required):

```bash
cd space-camp
pip install pytest
python3 -m pytest tests/
```

## License

Open source under the MIT License. Part of the TU Berlin HIB Space Camp project.