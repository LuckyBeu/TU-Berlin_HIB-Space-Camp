"""Game-level countdown.

Thin, non-blocking wrapper around the network CountdownServer. The server
holds the authoritative time and broadcasts it to the Pico displays.
"""
from network.countdown_server import CountdownServer


class Countdown:
    """Game-level handle to start/stop the networked countdown."""

    def __init__(self, duration, server=None):
        """duration: countdown length in seconds; server: optional CountdownServer."""
        self.duration = duration
        self.server = server or CountdownServer()

    def start(self):
        """Start the countdown (non-blocking). Picos update automatically."""
        self.server.start(self.duration)

    def stop(self):
        """Reset the countdown back to idle."""
        self.server.reset()

    def pause(self):
        """Pause the running countdown."""
        self.server.pause()

    def resume(self):
        """Resume a paused countdown."""
        self.server.resume()

    def get_remaining_time(self):
        """Remaining time in whole seconds."""
        return self.server.get_remaining_ms() // 1000

    def is_running(self):
        """True while the countdown is actively counting down."""
        return self.server.is_running()