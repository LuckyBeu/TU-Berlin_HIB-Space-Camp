"""Tests for the mission loop in main.py (RPi.GPIO is stubbed out)."""
import sys
import types

# main.py imports the glove, which needs RPi.GPIO -> provide a stub module
if "RPi.GPIO" not in sys.modules:
    rpi = types.ModuleType("RPi")
    rpi.GPIO = types.ModuleType("RPi.GPIO")
    sys.modules["RPi"] = rpi
    sys.modules["RPi.GPIO"] = rpi.GPIO

import main  # noqa: E402


class FakeServer:
    def __init__(self):
        self.events = []

    def flush(self):
        self.events.append("flush")

    def wait_for_start(self):
        self.events.append("wait_for_start")
        return True


class FakeMission:
    def __init__(self, events):
        self.events = events

    def run(self):
        self.events.append("run")


def test_serve_waits_for_start_before_each_mission():
    server = FakeServer()
    main.serve(server, lambda: FakeMission(server.events), max_missions=2)
    assert server.events == ["flush", "wait_for_start", "run"] * 2


def test_each_mission_gets_a_new_finger_yoga_sequence():
    a = main.new_mission(None, None, None).stations[0].sequence
    sequences = {tuple(main.new_mission(None, None, None).stations[0].sequence)
                 for _ in range(20)}
    assert len(a) == 10
    assert len(sequences) > 1
