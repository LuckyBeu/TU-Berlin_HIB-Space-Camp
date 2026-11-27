"""Entry point for the Space Camp game master.

Runs forever: waits for the start button on the countdown Pico, plays one
mission, then waits for the next start. Stop with Ctrl+C.
"""
from config import settings
from hardware.glove import Glove
from audio.audio_player import AudioPlayer
from game.game_loop import GameLoop
from game.stations import create_stations
from network.countdown_server import CountdownServer


def new_mission(glove, audio, countdown_server):
    """Build a fresh GameLoop (new random Finger Yoga sequence each time)."""
    return GameLoop(
        glove,
        audio,
        countdown_time=settings.COUNTDOWN_TIME,
        debounce_time=settings.BUTTON_DEBOUNCE_TIME,
        countdown_server=countdown_server,
        stations=create_stations(list(settings.BUTTON_PINS.keys())),
        finger_yoga_time=settings.FINGER_YOGA_TIME,
        kabelsalat_time=settings.KABELSALAT_TIME,
        task_pause=settings.TASK_PAUSE_TIME,
    )


def serve(countdown_server, make_mission, max_missions=None):
    """Wait for the start button, run a mission, repeat.

    max_missions limits the number of runs (None = forever, used by tests).
    """
    played = 0
    while max_missions is None or played < max_missions:
        countdown_server.flush()  # ignore presses/results from the last run
        print("Waiting for start button on the countdown Pico ...")
        countdown_server.wait_for_start()
        print("Start button pressed -> mission {}".format(played + 1))
        make_mission().run()
        played += 1


def main():
    """Wire up hardware, audio and network, then serve missions until Ctrl+C."""
    glove = Glove(settings.BUTTON_PINS, settings.LED_PINS)
    audio = AudioPlayer(settings.AUDIO_TRACKS)
    audio.set_volume_db(settings.AUDIO_VOLUME_DB, settings.AUDIO_MIXER_CARD,
                        settings.AUDIO_MIXER_CONTROL)
    countdown_server = CountdownServer()
    try:
        serve(countdown_server, lambda: new_mission(glove, audio, countdown_server))
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        audio.stop_loop()
        glove.all_leds_off()
        glove.cleanup()
        countdown_server.close()


if __name__ == "__main__":
    main()
