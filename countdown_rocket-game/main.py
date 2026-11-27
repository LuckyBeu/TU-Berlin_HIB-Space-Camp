"""Entry point for the Space Camp Pico 2 W slave.

Runs two modes, switched by UDP commands from the Raspberry Pi:
  - countdown  (default): shows the SS:cc countdown
  - docking    (minigame): runs the docking game, reports the result back

While idle (welcome banner), pressing either docking button asks the Pi to
start a new mission.
"""
import time
from machine import Pin

import config
from display import Display
from netsync import start_wifi, poll_wifi, UdpListener
from countdown import Countdown
from scroller import TextScroller
from docking import DockingGame


def connect_with_message(display):
    """Scroll 'No connection!' until WiFi is up."""
    print("[connect] creating scroller")
    scroller = TextScroller(display, "NO CONNECTION!", config.RED,
                            speed_ms=60, loop=True)
    print("[connect] starting wifi")
    wlan = start_wifi()

    next_check = time.ticks_ms()
    while True:
        scroller.update()
        now = time.ticks_ms()
        if time.ticks_diff(now, next_check) >= 0:
            next_check = time.ticks_add(now, 500)
            if poll_wifi(wlan):
                break
        time.sleep_ms(2)

    print("[connect] WiFi connected:", wlan.ifconfig())
    display.clear()
    display.write()
    return wlan


class StartButtons:
    """Detects a fresh press on either docking button (active LOW)."""

    def __init__(self):
        self.pins = [Pin(config.DOCK_BTN_UP_PIN, Pin.IN, Pin.PULL_UP),
                     Pin(config.DOCK_BTN_DOWN_PIN, Pin.IN, Pin.PULL_UP)]
        self._prev = [1] * len(self.pins)
        self._last_sent = None

    def pressed(self):
        """True once per press (falling edge), respecting the cooldown."""
        edge = False
        for i, pin in enumerate(self.pins):
            v = pin.value()
            if v == 0 and self._prev[i] == 1:
                edge = True
            self._prev[i] = v
        if not edge:
            return False
        now = time.ticks_ms()
        if (self._last_sent is not None and
                time.ticks_diff(now, self._last_sent) < config.START_BTN_COOLDOWN_MS):
            return False
        self._last_sent = now
        return True


def run_countdown(display, listener, countdown, banner, start_buttons):
    """Countdown mode. Loops the welcome banner while idle and the SS:cc
    countdown while running. Returns a pending 'game' command if one arrives.

    While idle, a start-button press sends a start request to the Pi."""
    frame_ms = 1000 // config.DISPLAY_FPS
    next_frame = time.ticks_ms()

    while True:
        # always sample the buttons so edges are tracked, but only act when idle
        if start_buttons.pressed() and countdown.state == config.STATE_IDLE:
            print("[main] start button -> requesting mission start")
            listener.send_start_mission()

        cmd = listener.poll()
        if cmd:
            if cmd.get("cmd") == "game":
                if cmd.get("mode") == "docking":
                    return cmd  # our minigame -> hand control to the game router
                # game command for another Pico (e.g. kabelsalat) -> ignore it
                # and keep showing the countdown
            else:
                if cmd.get("cmd") == "start":
                    # a new mission is starting -> back to the welcome banner
                    banner.set_text("WELCOME TO SPACE-CAMP")
                print("[main] cmd received:", cmd)
                countdown.handle(cmd)

        now = time.ticks_ms()
        if countdown.state == config.STATE_IDLE:
            # idle -> keep the welcome banner scrolling
            banner.update()
        elif time.ticks_diff(now, next_frame) >= 0:
            countdown.update()
            next_frame = time.ticks_add(now, frame_ms)

        time.sleep_ms(2)


def run_game(display, listener, mode):
    """Dispatch to the requested minigame and report the result.

    Returns the win/lose result (True/False), or None for unknown modes.
    """
    print("[main] starting game:", mode)
    win = None
    if mode == "docking":
        game = DockingGame(display, listener=listener)
        win = game.run()
        print("[main] docking result:", win)
        listener.send_result(win)
    else:
        print("[main] unknown game mode:", mode)

    # clear the display before returning to countdown mode
    display.clear()
    display.write()
    return win


def main():
    """Boot the Pico: self-test, connect to WiFi, then run the router loop."""
    print("Space Camp Pico - starting")
    display = Display()

    # Quick self-test
    display.clear()
    for x in range(3):
        display.set_pixel(x, 0, config.WHITE)
    display.write()
    time.sleep(1)
    display.clear()
    display.write()

    connect_with_message(display)

    listener = UdpListener()
    countdown = Countdown(display)
    banner = TextScroller(display, "WELCOME TO SPACE-CAMP", config.WHITE,
                          speed_ms=55, loop=True)
    start_buttons = StartButtons()
    print("[main] entering main router loop")

    while True:
        # Countdown mode runs until a game command arrives
        pending = run_countdown(display, listener, countdown, banner, start_buttons)
        if pending and pending.get("cmd") == "game":
            win = run_game(display, listener, pending.get("mode"))
            # after the game, return to idle countdown
            countdown.handle({"cmd": "reset"})
            # docking is the last mission station: a win completes the mission
            if pending.get("mode") == "docking" and win:
                banner.set_text("MISSION CANCELLED")


if __name__ == "__main__":
    main()