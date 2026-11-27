"""Countdown master for the Raspberry Pi 3 (access point).

Broadcasts countdown commands over UDP so all Pico 2 W slaves stay in sync.
Also sends periodic 'sync' packets with the authoritative remaining time to
correct clock drift on the slaves.

Usage (interactive):
    python3 countdown_server.py
    > start 60      # start a 60 second countdown
    > pause
    > resume
    > reset
    > quit
"""
import socket
import json
import threading
import time

from config.settings import (UDP_PORT, AP_BIND_IP, AP_BIND_TIMEOUT,
                             BROADCAST_ADDR, SYNC_INTERVAL)


class CountdownServer:
    """Authoritative countdown clock that broadcasts state to the Pico slaves."""

    def __init__(self, port=UDP_PORT, bind_timeout=AP_BIND_TIMEOUT):
        """Bind the broadcast socket and start the background sync thread."""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._bind_ap(bind_timeout)
        self.port = UDP_PORT

        self.remaining_ms = 0
        self.running = False
        self._ref = None
        self._lock = threading.Lock()

        self._stop = False
        self._sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self._sync_thread.start()

    def _bind_ap(self, timeout):
        """Bind to the AP address, waiting until it exists.

        At boot the WiFi access point may come up after this program starts;
        without the bind the Picos' unicast packets (results, start button)
        would never arrive. Raises RuntimeError if the AP is still missing
        after `timeout` seconds, so systemd restarts the service.
        """
        deadline = time.time() + timeout
        waiting = False
        while True:
            try:
                self.sock.bind((AP_BIND_IP, UDP_PORT))
                print("[server] bound to {} -> {}".format(AP_BIND_IP, self.sock.getsockname()))
                return
            except OSError as e:
                if time.time() >= deadline:
                    raise RuntimeError("Access point address {} not available: {}"
                                       .format(AP_BIND_IP, e))
                if not waiting:
                    print("[server] waiting for access point {} ({})".format(AP_BIND_IP, e))
                    waiting = True
                time.sleep(1)

    def _send(self, payload):
        """Broadcast a JSON payload to all slaves on the subnet."""
        data = json.dumps(payload).encode()
        if payload.get("cmd") != "sync":  # sync is sent every second -> too noisy
            print("[server] sending to {}:{} -> {}".format(BROADCAST_ADDR, self.port, payload))
        self.sock.sendto(data, (BROADCAST_ADDR, self.port))

    def _tick_unlocked(self):
        """Update remaining_ms from the monotonic clock.

        Caller MUST already hold self._lock.
        """
        if self.running and self._ref is not None:
            now = time.monotonic()
            elapsed = int((now - self._ref) * 1000)
            self.remaining_ms = max(0, self.remaining_ms - elapsed)
            self._ref = now
            if self.remaining_ms == 0:
                self.running = False

    def start(self, seconds):
        """Start a new countdown of the given length and broadcast it."""
        with self._lock:
            self.remaining_ms = int(seconds * 1000)
            self.running = True
            self._ref = time.monotonic()
            self._send({"cmd": "start", "ms": self.remaining_ms})

    def pause(self):
        """Pause the countdown and tell the slaves to hold."""
        with self._lock:
            self._tick_unlocked()
            self.running = False
            self._send({"cmd": "pause"})

    def resume(self):
        """Resume a paused countdown if time remains."""
        with self._lock:
            if self.remaining_ms > 0:
                self.running = True
                self._ref = time.monotonic()
                self._send({"cmd": "resume"})

    def reset(self):
        """Clear the countdown back to idle on the server and slaves."""
        with self._lock:
            self.running = False
            self.remaining_ms = 0
            self._ref = None
            self._send({"cmd": "reset"})

    def _sync_loop(self):
        """Background thread: periodically broadcast the authoritative time."""
        while not self._stop:
            time.sleep(SYNC_INTERVAL)
            with self._lock:
                self._tick_unlocked()
                if self.running:
                    self._send({"cmd": "sync", "ms": self.remaining_ms})

    def close(self):
        """Stop the sync thread and close the socket."""
        self._stop = True
        self.sock.close()

    # -- minigame control ---------------------------------------------------
    def start_game(self, mode):
        """Tell the matching Pico slave to start its minigame."""
        self._send({"cmd": "game", "mode": mode})
        print("[server] sent game start:", mode)

    def _wait_for_cmd(self, cmd, timeout=None):
        """Block until a message with the given 'cmd' arrives.

        Other messages are skipped. Returns the message dict, or None on
        timeout (timeout=None waits forever).
        """
        self.sock.settimeout(0.5)
        deadline = None if timeout is None else time.time() + timeout
        try:
            while deadline is None or time.time() < deadline:
                try:
                    data, addr = self.sock.recvfrom(256)
                except (socket.timeout, OSError):
                    continue
                try:
                    msg = json.loads(data)
                except (ValueError, TypeError):
                    continue
                if isinstance(msg, dict) and msg.get("cmd") == cmd:
                    return msg
            return None
        finally:
            self.sock.setblocking(True)

    def flush(self):
        """Discard all packets already waiting in the receive buffer.

        Used before waiting for a new start so that stale results or button
        presses from the previous mission are not mistaken for new ones.
        """
        self.sock.setblocking(False)
        dropped = 0
        try:
            while True:
                try:
                    self.sock.recvfrom(256)
                    dropped += 1
                except (BlockingIOError, socket.timeout, OSError):
                    break
        finally:
            self.sock.setblocking(True)
        return dropped

    def wait_for_result(self, timeout=70):
        """Block until a {'cmd':'result','win':bool} arrives, or timeout.

        Returns True/False on a result, or None on timeout.
        """
        msg = self._wait_for_cmd("result", timeout)
        return None if msg is None else bool(msg.get("win"))

    def wait_for_start(self, timeout=None):
        """Block until a Pico sends {'cmd':'start_mission'} (start button).

        Returns True when the start was requested, False on timeout.
        """
        return self._wait_for_cmd("start_mission", timeout) is not None


def main():
    """Standalone interactive test harness (not used by the game itself)."""
    server = CountdownServer()
    print("Countdown server (manual test). Commands: start <sec> | pause | resume | reset | quit")
    try:
        while True:
            line = input("> ").strip().split()
            if not line:
                continue
            cmd = line[0].lower()
            if cmd == "start" and len(line) == 2:
                server.start(float(line[1]))
            elif cmd == "pause":
                server.pause()
            elif cmd == "resume":
                server.resume()
            elif cmd == "reset":
                server.reset()
            elif cmd in ("quit", "exit"):
                break
            else:
                print("Unknown command")
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        server.close()
        print("\nServer stopped.")


if __name__ == "__main__":
    main()