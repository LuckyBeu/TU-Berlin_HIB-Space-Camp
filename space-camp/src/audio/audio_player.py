"""Audio playback via command-line players, with background looping support.

The player is chosen by file extension:
  - .wav -> `aplay` (ALSA, preinstalled on Raspberry Pi OS)
  - .mp3 -> `mpg123` (install with `sudo apt install mpg123`)
"""
import subprocess
import os
import threading

# Player command per file extension; the file path is appended.
PLAYERS = {
    ".wav": ["aplay", "-q"],
    ".mp3": ["mpg123", "-q", "-o", "alsa"],
}


class AudioPlayer:
    """Plays named WAV/MP3 tracks, optionally looping one in the background."""

    def __init__(self, tracks):
        """tracks: dict mapping a track name to its audio file path."""
        self.tracks = tracks
        self._loop_stop = None
        self._loop_thread = None
        self._loop_proc = None

    def _resolve(self, name):
        """Return the file path for a track name, validating it exists."""
        path = self.tracks.get(name)
        if path is None:
            raise ValueError(f"Unknown audio track: {name}")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Audio file not found: {path}")
        return path

    @staticmethod
    def set_volume_db(db, card, control):
        """Set the ALSA mixer level in dB (affects all audio output).

        Returns True on success. Failure (e.g. no amixer on a dev PC) is only
        reported, the game keeps running at the current volume.
        """
        cmd = ["amixer", "-q", "-c", str(card), "sset", str(control),
               "--", "{:.2f}dB".format(db)]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError:
            print("[audio] amixer not found, volume unchanged")
            return False
        if result.returncode != 0:
            print("[audio] could not set volume: {}".format(result.stderr.strip()))
            return False
        print("[audio] volume set to {:+.1f} dB ({} / {})".format(db, card, control))
        return True

    @staticmethod
    def _command(path):
        """Build the player command line for a file, based on its extension."""
        ext = os.path.splitext(path)[1].lower()
        if ext not in PLAYERS:
            raise ValueError(f"Unsupported audio format '{ext}': {path}")
        return PLAYERS[ext] + [path]

    def play(self, name, blocking=True):
        """Play a track; blocks until done, or returns the Popen if non-blocking."""
        cmd = self._command(self._resolve(name))
        if blocking:
            subprocess.run(cmd)
        else:
            return subprocess.Popen(cmd)

    def start_loop(self, name):
        """Play a track on repeat in the background until stop_loop() is called."""
        cmd = self._command(self._resolve(name))
        self.stop_loop()

        stop = threading.Event()

        def _loop():
            while not stop.is_set():
                self._loop_proc = subprocess.Popen(cmd)
                self._loop_proc.wait()

        self._loop_stop = stop
        self._loop_thread = threading.Thread(target=_loop, daemon=True)
        self._loop_thread.start()

    def stop_loop(self):
        """Stop background loop playback started by start_loop()."""
        if self._loop_stop is not None:
            self._loop_stop.set()
        if self._loop_proc is not None and self._loop_proc.poll() is None:
            self._loop_proc.terminate()
        if self._loop_thread is not None:
            self._loop_thread.join(timeout=1)
        self._loop_stop = None
        self._loop_thread = None
        self._loop_proc = None
