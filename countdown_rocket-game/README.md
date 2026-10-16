# Countdown & Rocket Docking (Pico 2 W)

MicroPython-Slave für einen Raspberry Pi Pico 2 W mit einer 32×8 WS2812-LED-Matrix.
Teil des **TU-Berlin HIB Space Camp**. Der Pico zeigt den synchronisierten
Countdown der Mission an und führt das **Docking**-Minispiel (Station 3) aus.

## Überblick

Der Pico ist ein Slave des Raspberry Pi (Game-Master), der als WLAN-Access-Point
dient. Über UDP (Port 5005) empfängt der Pico Befehle und wechselt zwischen zwei
Modi:

- **Countdown** – zeigt die verbleibende Zeit als `SS:cc` (Sekunden : Hundertstel).
  Im Leerlauf läuft ein Willkommens-Banner über die Matrix.
- **Docking** – ein zweiphasiges Minispiel, das das Ergebnis (Sieg/Niederlage)
  per UDP an den Pi zurückmeldet.

```
Raspberry Pi (AP, Game-Master)  ──UDP:5005──▶  Pico 2 W (diese Firmware)
                                ◀──────────────  {"cmd":"result","win":bool}
```

## Spielablauf auf der Matrix

1. **Boot & Self-Test** – kurzer Pixel-Test, dann Verbindung zum AP.
2. **Idle** – „WELCOME TO SPACE-CAMP" läuft als Laufschrift durch.
3. **Countdown** – auf `start` vom Pi zählt die Matrix herunter
   (Farbe wechselt bei Warn-/Kritisch-Schwelle, blinkt bei Null).
4. **Docking** – auf `{"cmd":"game","mode":"docking"}` startet das Minispiel:
   - *Phase 1 (Flug):* Hindernissen ausweichen, während die Welt nach links scrollt.
   - *Phase 2 (Docking):* die Rakete fährt zur Station und muss auf der Zielreihe andocken.
5. **Missionsabschluss** – ein gewonnenes Docking (letzte Station) zeigt
   „MISSION CANCELLED" als Dauer-Laufschrift, bis eine neue Mission beginnt.

## Dateien

| Datei | Beschreibung |
|-------|--------------|
| `main.py` | Einstiegspunkt: WiFi-Connect + UDP-Router (Countdown-/Game-Modus). |
| `countdown.py` | Countdown-Logik und `SS:cc`-Rendering. |
| `docking.py` | `DockingGame` mit `run()` → `True` (angedockt) / `False` (Crash/Timeout). |
| `display.py` | WS2812-Treiber für die serpentinenverdrahtete 32×8-Matrix. |
| `scroller.py` | Nicht-blockierende horizontale Laufschrift. |
| `netsync.py` | WiFi-Verbindung und nicht-blockierender UDP-Listener/Sender. |
| `config.py` | Pins, Netzwerk, Farben, 5×7-Font, Spiel-/Timing-Konstanten. |

## Netzwerkprotokoll

Alle Nachrichten sind newline-freie JSON-Objekte über UDP auf Port **5005**
im `192.168.4.x`-Netz des Pi.

| Nachricht | Richtung | Payload |
|-----------|----------|---------|
| Countdown starten | Pi → Pico | `{"cmd":"start","ms":<verbleibend>}` |
| Pausieren / Fortsetzen | Pi → Pico | `{"cmd":"pause"}` / `{"cmd":"resume"}` |
| Drift korrigieren | Pi → Pico | `{"cmd":"sync","ms":<verbleibend>}` |
| Zurücksetzen (Idle) | Pi → Pico | `{"cmd":"reset"}` |
| Spiel starten | Pi → Pico | `{"cmd":"game","mode":"docking"}` |
| Ergebnis | Pico → Pi | `{"cmd":"result","win":true\|false}` |

## Voraussetzungen

- Raspberry Pi Pico 2 W mit **MicroPython**-Firmware
- 32×8 WS2812-LED-Matrix (serpentinenverdrahtet) an `LED_PIN`
- Zwei Taster (Hoch/Runter) für das Docking-Spiel an `DOCK_BTN_UP_PIN` / `DOCK_BTN_DOWN_PIN`
- `mpremote` auf dem Entwicklungsrechner

## Konfiguration

Alle Einstellungen liegen in [`config.py`](config.py), u. a.:

- **Hardware:** `LED_PIN`, `LED_COUNT`, `DISPLAY_WIDTH/HEIGHT`, `DEFAULT_BRIGHTNESS`
- **Netzwerk:** `WIFI_SSID`, `WIFI_PASSWORD`, `UDP_PORT`
- **Countdown-Farben/Schwellen:** `WARNING_THRESHOLD_S`, `CRITICAL_THRESHOLD_S`
- **Docking-Timing/Geometrie:** `DOCK_*`-Konstanten

## Deployment

```powershell
# Alle Dateien auf den Pico kopieren
mpremote cp config.py display.py netsync.py countdown.py scroller.py main.py docking.py :

# Firmware (neu) starten
mpremote reset
```

Nach einem (Soft-)Reset startet automatisch `main.py`.

## Lizenz

Open Source unter der MIT-Lizenz. Teil des TU-Berlin HIB Space Camp Projekts.
