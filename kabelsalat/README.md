# Kabelsalat

Verkabelungs-Minispiel für einen Raspberry Pi Pico 2 W, entwickelt im Rahmen
des **TU-Berlin HIB Space Camp**.

## Überblick

Kabelsalat ist Station 2 des Space-Camp-Projekts und läuft als MicroPython-Slave
auf einem Pico 2 W. Der Pico verbindet sich beim Start mit dem WLAN-Access-Point
des Raspberry Pi (Game-Master), wartet auf einen UDP-Spielbefehl, führt die
Verkabelungsrunde aus und meldet das Ergebnis (Sieg/Niederlage) per UDP zurück.

## Projektstruktur

```
kabelsalat
├── config.py        # Konfiguration (Pins, Netzwerk, Timing)
├── game.py          # Spiellogik und Spielablauf
├── main.py          # Einstiegspunkt: WiFi-Connect + UDP-Router
├── netsync.py       # WiFi-Verbindung und UDP-Listener/Sender
└── README.md
```

## Voraussetzungen

- Raspberry Pi Pico 2 W mit **MicroPython**-Firmware
- Zwei LED-Reihen à 5 LEDs (gemeinsame Anode) an den konfigurierten GPIOs
- Patch-Kabel/Buchsen zum Verbinden der Reihen
- `mpremote` auf dem Entwicklungsrechner

## Deployment

```powershell
# Repository klonen
git clone git@github.com:LuckyBeu/TU-Berlin_HIB-Space-Camp.git
cd TU-Berlin_HIB-Space-Camp/kabelsalat

# Alle Dateien auf den Pico kopieren
mpremote cp config.py game.py netsync.py main.py :

# Firmware (neu) starten
mpremote reset
```

## Konfiguration

Alle Einstellungen werden in [`config.py`](config.py) vorgenommen, z. B.:

- Hardware-Pins (`LED_1_1..LED_1_5`, `LED_2_1..LED_2_5`, `KABEL_LED_COUNT`)
- Netzwerk-Parameter (`WIFI_SSID`, `WIFI_PASSWORD`, `UDP_PORT`)
- Timing (`KABEL_FRAME_MS`, `KABEL_BLINK_MS`, `KABEL_CONNECT_STABLE_MS`,
  `KABEL_GAME_DURATION_MS` als Sicherheits-Timeout)

Passe diese Werte vor dem Start an deine Hardware an.

## Netzwerkprotokoll

Alle Nachrichten sind JSON-Objekte über UDP auf Port **5005** im
`192.168.4.x`-Netz des Pi.

| Nachricht | Richtung | Payload |
|-----------|----------|---------|
| Spiel starten | Pi → Pico | `{"cmd":"game","mode":"kabelsalat"}` |
| Abbrechen | Pi → Pico | `{"cmd":"reset"}` |
| Ergebnis | Pico → Pi | `{"cmd":"result","win":true\|false}` |

## Komponenten

| Datei | Beschreibung |
|-------|--------------|
| [`main.py`](main.py) | WiFi-Connect (Knight-Rider-Feedback) + UDP-Router. |
| [`game.py`](game.py) | Enthält die Spiellogik und den Ablauf. |
| [`netsync.py`](netsync.py) | WiFi-Verbindung und UDP-Broadcast-Listener/Sender. |
| [`config.py`](config.py) | Zentrale Konfiguration für Pins, Netzwerk und Timing. |

## Lizenz

Open Source unter der MIT-Lizenz. Teil des TU-Berlin HIB Space Camp Projekts.