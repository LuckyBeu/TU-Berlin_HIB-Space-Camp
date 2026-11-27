"""Configuration settings for the Space Camp game master.

Defines audio paths, network (UDP/AP) settings, timing budgets and GPIO pin
assignments for the glove buttons and LEDs.
"""

import os

# Project root, resolved relative to this file so paths work from any CWD
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIO_DIR = os.path.join(PROJECT_ROOT, "assets", "audio")

# Countdown network settings
UDP_PORT = 5005
BROADCAST_ADDR = "192.168.4.255"   # subnet broadcast of the AP (wlan0) network
AP_BIND_IP = "192.168.4.1"         # the Pi's AP interface address
AP_BIND_TIMEOUT = 120              # seconds to wait for the AP address at boot
SYNC_INTERVAL = 1.0  # seconds between sync packets

# Audio volume: ALSA mixer level in dB, set at every program start.
# 0.0 = unchanged hardware level, negative = quieter (-3.0 = 3 dB quieter),
# max +4.0. Applies to all tracks (background, announcements, MP3 and WAV).
AUDIO_VOLUME_DB = -3.0
AUDIO_MIXER_CARD = "Headphones"   # ALSA card (Pi 3.5 mm jack); see `aplay -l`
AUDIO_MIXER_CONTROL = "PCM"       # mixer control on that card; see `amixer scontrols`

# Audio track file paths
AUDIO_TRACKS = {
    "intro": os.path.join(AUDIO_DIR, "1_welcome.mp3"),                      # played at game start
    "exercise_1": os.path.join(AUDIO_DIR, "2_task1.mp3"),            # before start task 1
    "exercise_1_win": os.path.join(AUDIO_DIR, "3_task1_win.mp3"),        # task 1 completed
    "exercise_2": os.path.join(AUDIO_DIR, "4_task2.mp3"),            # before start task 2
    "exercise_2_win": os.path.join(AUDIO_DIR, "5_task2_win.mp3"),        # task 2 completed
    "exercise_3": os.path.join(AUDIO_DIR, "6_task3.mp3"),            # before start task 3
    "game_over": os.path.join(AUDIO_DIR, "game_over.mp3"),              # game over
    "congrats": os.path.join(AUDIO_DIR, "7_win.mp3"),             # game won
    "background": os.path.join(AUDIO_DIR, "0_helicopter-on-mars.mp3"),  # background noise
}

# Timing settings
COUNTDOWN_TIME = 10  # Fallback time for stations without their own duration
FINGER_YOGA_TIME = 30  # Total time for the whole Finger Yoga sequence
KABELSALAT_TIME = 60  # Total time for the Kabelsalat minigame
BUTTON_DEBOUNCE_TIME = 0.2  # Debounce time in seconds for button presses
TASK_PAUSE_TIME = 3  # Pause in seconds before each task announcement (after the
                     # intro / the previous win track) so the player can walk over

# GPIO pin settings
BUTTON_PINS = {
    "button1": 17, # index finger
    "button2": 27, # middle finger
    "button3": 22, # ring finger
    "button4": 10, # pinky finger
}

LED_PINS = {
    "led1": 14, # index finger
    "led2": 15, # middle finger
    "led3": 18, # ring finger
    "led4": 23, # pinky finger
}