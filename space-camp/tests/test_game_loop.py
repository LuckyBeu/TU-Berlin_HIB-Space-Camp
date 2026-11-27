"""GameLoop tests with fake glove, audio and countdown server (no hardware)."""
import pytest

from game.game_loop import GameLoop
from game.stations import Station

BUTTONS = ["button1", "button2", "button3", "button4"]


class FakeGlove:
    """Replays a scripted list of pressed-button sets, one per read."""

    def __init__(self, script=None):
        self.script = list(script or [])
        self.leds = {}
        self.cleaned_up = False

    def read_buttons(self):
        pressed = self.script.pop(0) if self.script else set()
        return {b: b in pressed for b in BUTTONS}

    def set_led(self, name, on):
        self.leds[name] = on

    def all_leds_off(self):
        for name in list(self.leds):
            self.leds[name] = False

    def cleanup(self):
        self.cleaned_up = True


class FakeAudio:
    def __init__(self):
        self.played = []
        self.loop = None

    def play(self, name):
        self.played.append(name)

    def start_loop(self, name):
        self.loop = name

    def stop_loop(self):
        self.loop = None


class FakeServer:
    def __init__(self, results=None):
        self.results = dict(results or {})
        self.calls = []
        self._mode = None

    def start(self, seconds):
        self.calls.append(("start", seconds))

    def reset(self):
        self.calls.append(("reset",))

    def start_game(self, mode):
        self._mode = mode
        self.calls.append(("game", mode))

    def wait_for_result(self, timeout):
        self.calls.append(("wait", self._mode, timeout))
        return self.results.get(self._mode)


def press(button):
    """Glove script for one clean press: detect, debounce re-read, release."""
    return [{button}, {button}, set()]


def make_loop(glove=None, server=None, stations=None, yoga_time=5):
    return GameLoop(
        glove or FakeGlove(), FakeAudio(),
        countdown_time=10, debounce_time=0,
        countdown_server=server or FakeServer(),
        stations=stations if stations is not None else [],
        finger_yoga_time=yoga_time, kabelsalat_time=60,
    )


# -- Finger Yoga ------------------------------------------------------------

def test_finger_yoga_correct_sequence_wins():
    seq = ["button1", "button3", "button2"]
    glove = FakeGlove(sum((press(b) for b in seq), []))
    server = FakeServer()
    loop = make_loop(glove, server)
    assert loop.run_finger_yoga(Station("FY", "exercise_1", sequence=seq)) is True
    assert server.calls == [("start", 5), ("reset",)]


def test_finger_yoga_wrong_button_loses():
    glove = FakeGlove(press("button2"))
    loop = make_loop(glove)
    assert loop.run_finger_yoga(Station("FY", "exercise_1", sequence=["button1"])) is False


def test_finger_yoga_timeout_loses():
    loop = make_loop(FakeGlove(), yoga_time=0.05)
    assert loop.run_finger_yoga(Station("FY", "exercise_1", sequence=["button1"])) is False


# -- Pico minigames ---------------------------------------------------------

def test_kabelsalat_hard_limit_without_grace():
    server = FakeServer({"kabelsalat": True})
    loop = make_loop(server=server)
    assert loop.run_minigame(Station("K", "exercise_2", mode="kabelsalat")) is True
    assert server.calls == [
        ("game", "kabelsalat"), ("start", 60), ("wait", "kabelsalat", 60), ("reset",)]


def test_kabelsalat_timeout_loses():
    server = FakeServer({})  # no result -> None
    loop = make_loop(server=server)
    assert loop.run_minigame(Station("K", "exercise_2", mode="kabelsalat")) is False
    assert server.calls[-1] == ("reset",)


def test_docking_keeps_grace_and_no_countdown():
    server = FakeServer({"docking": False})
    loop = make_loop(server=server)
    assert loop.run_minigame(Station("D", "exercise_3", mode="docking", duration=60)) is False
    assert server.calls == [("game", "docking"), ("wait", "docking", 70)]


# -- Full mission -----------------------------------------------------------

def mission(server_results, yoga_seq=("button1", "button2")):
    glove = FakeGlove(sum((press(b) for b in yoga_seq), []))
    stations = [
        Station("Finger Yoga", "exercise_1", mode="finger_yoga",
                sequence=list(yoga_seq), win_track="exercise_1_win"),
        Station("Kabelsalat", "exercise_2", mode="kabelsalat",
                win_track="exercise_2_win"),
        Station("Docking", "exercise_3", mode="docking", duration=60),
    ]
    loop = make_loop(glove, FakeServer(server_results), stations)
    loop.run()
    return loop, glove


def test_full_mission_win():
    loop, glove = mission({"kabelsalat": True, "docking": True})
    assert loop.audio.played == [
        "intro",
        "exercise_1", "exercise_1_win",
        "exercise_2", "exercise_2_win",
        "exercise_3", "congrats"]
    assert loop.audio.loop is None
    assert not glove.cleaned_up  # GPIO stays ready for the next mission
    assert not any(glove.leds.values())


def test_full_mission_lost_at_kabelsalat():
    loop, glove = mission({"kabelsalat": False, "docking": True})
    # task 1 won -> its win track; task 2 lost -> no win track, game over
    assert loop.audio.played == [
        "intro", "exercise_1", "exercise_1_win", "exercise_2", "game_over"]
    assert not glove.cleaned_up  # GPIO stays ready for the next mission
    assert not any(glove.leds.values())


def test_unknown_mode_raises_and_stops_audio():
    glove = FakeGlove()
    loop = make_loop(glove, stations=[Station("X", "exercise_1", mode="bogus")])
    with pytest.raises(ValueError):
        loop.run()
    assert not glove.cleaned_up  # GPIO stays ready for the next mission
    assert not any(glove.leds.values())
    assert loop.audio.loop is None


def test_pause_before_each_task_announcement():
    """Pause after the intro and after each win track, not before the finale."""
    from unittest import mock
    import game.game_loop as gl

    seq = ("button1", "button2")
    glove = FakeGlove(sum((press(b) for b in seq), []))
    stations = [
        Station("Finger Yoga", "exercise_1", sequence=list(seq), win_track="exercise_1_win"),
        Station("Kabelsalat", "exercise_2", mode="kabelsalat", win_track="exercise_2_win"),
        Station("Docking", "exercise_3", mode="docking", duration=60),
    ]
    loop = make_loop(glove, FakeServer({"kabelsalat": True, "docking": True}), stations)
    loop.task_pause = 7  # unique value to tell it apart from polling sleeps
    events = loop.audio.played  # audio and pauses recorded in one timeline
    real_sleep = gl.time.sleep

    def fake_sleep(s):
        if s == 7:
            events.append("PAUSE")
        else:
            real_sleep(0)

    with mock.patch.object(gl.time, "sleep", side_effect=fake_sleep):
        loop.run()
    assert events == [
        "intro", "PAUSE",
        "exercise_1", "exercise_1_win", "PAUSE",
        "exercise_2", "exercise_2_win", "PAUSE",
        "exercise_3", "congrats"]
