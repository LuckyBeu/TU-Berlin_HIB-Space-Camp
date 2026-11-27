"""Docking minigame for the Pico 2 W (last mission station).

Two phases:
  1. Flight:  the rocket sits on the left (cols 1-3) and moves up/down with the
              buttons, while obstacles fly in from the right and scroll past.
  2. Docking: after DOCK_STATION_APPEAR_MS no new obstacles spawn, the space
              station (config.DOCK_STATION_SPRITE) slides in from the right and
              the rocket drives toward it. The port lights show green while the
              rocket is on a docking row, red otherwise. Flying into the port
              until the nose touches the back wall docks; touching the hull,
              a solar panel or a position light is a crash.

Crash  -> the impact point blinks red.   Docked -> the whole station blinks green.
Runs fully local on the Pico (no network in the loop).
Use run() -> returns True (docked) or False (crash/timeout).
"""
import time
import random
from machine import Pin

import config

SOLID = "WBR"  # sprite chars the rocket must not touch


class Obstacle:
    """A moving block the rocket must avoid; drifts vertically as it scrolls."""

    def __init__(self, x, row, size):
        """Create an obstacle at (x, row) with a random vertical direction."""
        self.x = x          # left column
        self.row = row      # top row
        self.size = size    # 1 (single pixel) or 2 (2x2 block)
        self.v_dir = 1 if random.getrandbits(1) else -1

    def cells(self):
        """Return the list of (x, y) cells this obstacle currently occupies."""
        out = []
        for dx in range(self.size):
            for dy in range(self.size):
                out.append((self.x + dx, self.row + dy))
        return out


class Station:
    """The space station sprite: parsing, position and per-pixel lookup."""

    def __init__(self, sprite, field_w, field_h):
        if len(sprite) != field_h or len(set(len(r) for r in sprite)) != 1:
            raise ValueError("DOCK_STATION_SPRITE must be {} equal-width rows"
                             .format(field_h))
        self.sprite = sprite
        self.w = len(sprite[0])
        self.final_x = field_w - self.w      # left edge once fully slid in
        self.x = field_w                     # start just off the right edge
        # rows that contain a port light are the valid docking rows
        self.dock_rows = [y for y, row in enumerate(sprite) if "G" in row]

    def cells(self):
        """Yield (x, y, char) for every non-empty sprite pixel."""
        for y, row in enumerate(self.sprite):
            for dx, ch in enumerate(row):
                if ch != ".":
                    yield self.x + dx, y, ch

    def solid_at(self, x, y):
        """True if (x, y) is a solid station pixel (hull, panel, nav light)."""
        dx = x - self.x
        if 0 <= dx < self.w and 0 <= y < len(self.sprite):
            return self.sprite[y][dx] in SOLID
        return False

    def arrived(self):
        return self.x <= self.final_x


class DockingGame:
    """Two-phase docking minigame rendered on the 32x8 matrix."""

    def __init__(self, display, listener=None):
        """display: your Display instance. listener: optional UdpListener
        so the game can keep draining packets (ignored during play)."""
        self.d = display
        self.listener = listener
        self.btn_up = Pin(config.DOCK_BTN_UP_PIN, Pin.IN, Pin.PULL_UP)
        self.btn_down = Pin(config.DOCK_BTN_DOWN_PIN, Pin.IN, Pin.PULL_UP)

        self.W = config.DOCK_FIELD_WIDTH
        self.H = config.DOCK_FIELD_HEIGHT
        self.rw = config.DOCK_ROCKET_WIDTH

    # -- lifecycle ----------------------------------------------------------
    def _reset(self):
        """Reset rocket, obstacles, station, phase and all timers."""
        self.rocket_x = config.DOCK_ROCKET_X
        self.rocket_row = config.DOCK_START_ROW
        self.obstacles = []
        self.station = None
        self.phase = 1
        self.start_ms = time.ticks_ms()

        self._last_frame = 0
        self._last_scroll = 0
        self._last_gravity = 0
        self._last_spawn = 0
        self._last_obs_v = 0
        self._last_approach = 0
        self._last_slide = 0

        self._up_prev = 1
        self._down_prev = 1

    # -- input --------------------------------------------------------------
    def _read_buttons(self):
        """Return (up_edge, down_edge): True only on a fresh press transition."""
        up = self.btn_up.value()
        down = self.btn_down.value()
        up_edge = (up == 0 and self._up_prev == 1)
        down_edge = (down == 0 and self._down_prev == 1)
        self._up_prev = up
        self._down_prev = down
        return up_edge, down_edge

    # -- physics ------------------------------------------------------------
    def _apply_gravity(self, now):
        """Pull the rocket down one row per interval when gravity is enabled."""
        if not config.DOCK_GRAVITY_ENABLED:
            return
        if time.ticks_diff(now, self._last_gravity) >= config.DOCK_GRAVITY_INTERVAL_MS:
            self._last_gravity = now
            self.rocket_row = min(self.H - 1, self.rocket_row + 1)

    def _apply_input(self, up_edge, down_edge):
        """Move the rocket up or down one row per button edge."""
        if up_edge:
            self.rocket_row = max(0, self.rocket_row - 1)
        if down_edge:
            self.rocket_row = min(self.H - 1, self.rocket_row + 1)

    def _scroll_world(self, now):
        """Shift all obstacles one column left and drop those off-screen."""
        if time.ticks_diff(now, self._last_scroll) >= config.DOCK_SCROLL_INTERVAL_MS:
            self._last_scroll = now
            for o in self.obstacles:
                o.x -= 1
            self.obstacles = [o for o in self.obstacles if o.x + o.size > 0]

    def _move_obstacles_v(self, now):
        """Step each obstacle vertically, bouncing off the top/bottom edges."""
        if time.ticks_diff(now, self._last_obs_v) >= config.DOCK_OBSTACLE_V_INTERVAL_MS:
            self._last_obs_v = now
            for o in self.obstacles:
                o.row += o.v_dir
                if o.row <= 0:
                    o.row = 0
                    o.v_dir = 1
                elif o.row + o.size >= self.H:
                    o.row = self.H - o.size
                    o.v_dir = -1

    def _spawn_obstacle(self, now):
        """Spawn obstacles that FLY IN from the right edge."""
        if time.ticks_diff(now, self._last_spawn) >= config.DOCK_OBSTACLE_SPAWN_MS:
            self._last_spawn = now
            size = 2 if random.getrandbits(1) else 1
            row = random.randint(0, self.H - size)
            # enter from the right edge of the field, then scroll left
            self.obstacles.append(Obstacle(self.W - 1, row, size))

    def _slide_station(self, now):
        """Move the station one column left per interval until it has arrived."""
        if (not self.station.arrived() and
                time.ticks_diff(now, self._last_slide) >= config.DOCK_STATION_SLIDE_MS):
            self._last_slide = now
            self.station.x -= 1

    # -- collision ----------------------------------------------------------
    def _rocket_cells(self, x=None):
        """Return the (x, y) cells covered by the rocket (optionally at x)."""
        x = self.rocket_x if x is None else x
        return [(x + i, self.rocket_row) for i in range(self.rw)]

    def _obstacle_hits(self):
        """Cells where the rocket overlaps an obstacle (empty = no collision)."""
        rocket = set(self._rocket_cells())
        return [c for o in self.obstacles for c in o.cells() if c in rocket]

    def _station_hits(self, x=None):
        """Rocket cells (optionally at x) that overlap a solid station pixel."""
        if self.station is None:
            return []
        return [c for c in self._rocket_cells(x) if self.station.solid_at(*c)]

    # -- rendering ----------------------------------------------------------
    def _station_color(self, ch, now):
        """Color of one station pixel (None = dark this frame)."""
        if ch == "W":
            return config.DOCK_COLOR_HULL
        if ch == "B":
            return config.DOCK_COLOR_PANEL
        if ch == "R":
            blink_on = (time.ticks_diff(now, self.start_ms)
                        // config.DOCK_NAV_BLINK_MS) % 2 == 0
            return config.DOCK_COLOR_NAV if blink_on else None
        if ch == "G":
            # live feedback: green while the rocket is lined up with the port
            on_row = self.rocket_row in self.station.dock_rows
            return config.DOCK_COLOR_PORT_OK if on_row else config.DOCK_COLOR_PORT_BAD
        return None

    def _draw(self, now, station_override=None, highlight=None):
        """Render obstacles, station and rocket.

        station_override: draw every station pixel in this color.
        highlight: (cells, color) drawn on top of everything (crash point).
        """
        d = self.d
        d.clear()
        for o in self.obstacles:
            for (x, y) in o.cells():
                d.set_pixel(x, y, config.DOCK_COLOR_OBSTACLE)
        if self.station is not None:
            for x, y, ch in self.station.cells():
                color = station_override or self._station_color(ch, now)
                if color is not None:
                    d.set_pixel(x, y, color)
        for (x, y) in self._rocket_cells():
            d.set_pixel(x, y, config.DOCK_COLOR_ROCKET)
        if highlight is not None:
            cells, color = highlight
            for (x, y) in cells:
                d.set_pixel(x, y, color)
        d.write()

    def _blink(self, times=4, on_ms=180, off_ms=140, **draw_kwargs):
        """Alternate between a highlighted frame and the normal scene."""
        for _ in range(times):
            self._draw(time.ticks_ms(), **draw_kwargs)
            time.sleep_ms(on_ms)
            self._draw(time.ticks_ms())
            time.sleep_ms(off_ms)

    def _crash(self, impact_cells):
        """Crash feedback: the impact point (and rocket) blink red."""
        cells = set(impact_cells) | set(self._rocket_cells())
        self._blink(highlight=(cells, config.DOCK_COLOR_CRASH))

    def _docked(self):
        """Success feedback: the whole station blinks green, rocket in port."""
        self._blink(station_override=config.DOCK_COLOR_DOCKED)

    def _flash(self, color, times=3):
        """Full-screen flash (used for the timeout)."""
        for _ in range(times):
            self.d.clear()
            for x in range(self.W):
                for y in range(self.H):
                    self.d.set_pixel(x, y, color)
            self.d.write()
            time.sleep_ms(120)
            self.d.clear()
            self.d.write()
            time.sleep_ms(120)

    # -- main loop ----------------------------------------------------------
    def run(self):
        """Run the docking minigame.

        Returns True if the rocket successfully docks, False on crash
        or timeout.
        """
        self._reset()

        while True:
            now = time.ticks_ms()
            elapsed = time.ticks_diff(now, self.start_ms)

            # global safety timeout
            if elapsed >= config.DOCK_GAME_DURATION_MS:
                self._flash(config.RED)
                return False

            # keep draining network packets so the socket buffer stays clear
            if self.listener is not None:
                self.listener.poll()

            # frame pacing
            if time.ticks_diff(now, self._last_frame) < config.DOCK_FRAME_INTERVAL_MS:
                time.sleep_ms(2)
                continue
            self._last_frame = now

            up_edge, down_edge = self._read_buttons()
            self._apply_input(up_edge, down_edge)
            self._apply_gravity(now)

            # ---------------- Phase 1: flight ----------------
            if self.phase == 1:
                self._spawn_obstacle(now)
                self._scroll_world(now)
                self._move_obstacles_v(now)

                hits = self._obstacle_hits()
                if hits:
                    self._crash(hits)
                    return False

                # transition to docking phase: the station starts sliding in
                if elapsed >= config.DOCK_STATION_APPEAR_MS:
                    self.phase = 2
                    self.station = Station(config.DOCK_STATION_SPRITE, self.W, self.H)
                    self._last_approach = now
                    self._last_slide = now

            # ---------------- Phase 2: docking ----------------
            else:
                # existing obstacles scroll out, no new spawns
                self._scroll_world(now)
                self._move_obstacles_v(now)
                self._slide_station(now)

                # obstacle hit, steering into the hull, or station sliding
                # into the rocket -> crash
                hits = self._obstacle_hits() or self._station_hits()
                if hits:
                    self._crash(hits)
                    return False

                # drive the rocket toward the station
                if time.ticks_diff(now, self._last_approach) >= config.DOCK_APPROACH_INTERVAL_MS:
                    self._last_approach = now
                    ahead = self._station_hits(self.rocket_x + 1)
                    if not ahead:
                        self.rocket_x += 1
                    elif self.rocket_row in self.station.dock_rows:
                        # nose touches the back wall of the port -> docked
                        self._docked()
                        return True
                    else:
                        # flew into the hull / a panel
                        self._crash(ahead)
                        return False

            self._draw(now)
            time.sleep_ms(2)
