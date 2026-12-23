"""Shows which waypoint to teleport to, on the game's own big map (the one of M).

While the round map is open, it watches for the big map, finds with bigmap.py which
part of the world shows, and puts a ring (ring.py) around the waypoint closest to the
character of the video. The player clicks it there: the app sends nothing to the game,
and only looks at the screen. Waypoints that show as locked there (icons.py), or not at
all, are passed over from then on.

A wrong ring is worse than none. So it only shows while the map looks as it did when
the place was worked out, and goes away as soon as the map is dragged or zoomed.
"""
import math
import threading
import time
import traceback
from typing import NamedTuple

import cv2
import numpy as np

from . import icons, win32
from .bigmap import MARGINS
from .guide import from_corner
from .markers import WAYPOINTS
from .ring import Ring, Spot
from .worldmap import SURFACE

# Seconds between looks at the screen.
UNWANTED = 0.5  # the round map is closed: does not even look
PLAYING = 0.25  # the minimap shows, so the big map does not
WAITING = 0.12  # no minimap any more: the big map may be opening
OPENING = 3  # seconds that this lasts
MENU = 0.4  # after them it is rather a menu, a scene or another program
SHOWING = 0.05  # to notice at once that the map moves
MOVING = 0.03  # and that it stands still again
AGAIN = 0.5  # to see whether the waypoint is another one now
RETRY = 3  # for a picture that never stands still; the big map does, menus and scenes may not
LOOKED = 12  # seconds after which the place of the video's character is too old
LOST = 3  # seconds it may be lost: one picture without a minimap is no reason to hide

SHRINK = 4  # only every fourth pixel is compared to see whether the picture moved
BLOCK = 16  # of those, along the side of the blocks compared
FLAT = 2  # blocks that would hardly change by a move, such as open sea, tell nothing
MOVED = 0.3  # share of the other blocks that must have changed; the cursor or a panel changes fewer

OTHER_LAYER = 2, 100  # a waypoint in another cave counts as this many times further, and more units
ROOM = 34  # pixels around a waypoint that must be free of our own windows and the game's buttons


class Place(NamedTuple):
    """Where the big map on the screen is."""
    zoom: float  # map units for each real pixel
    left: float  # map position of the top left pixel of the monitor
    top: float
    small: np.ndarray  # how the screen looked, see Travel.small()
    covered: list  # by our own windows
    # id -> (x, y) of the middle of its icon, or None if it does not show. Without those
    # at the edge or under our own windows. None if the map moved meanwhile.
    seen: dict = None
    checked: bool = False  # the icons were looked at twice, as they may appear later than the map


def moved(before, now, covered, scale):
    """Whether the picture changed other than by a cursor, a panel or our own windows (covered)."""
    def blocks(change):
        return cv2.resize(change, (columns, rows), interpolation=cv2.INTER_AREA)
    if before.shape != now.shape:
        return True
    height, width = before.shape
    columns, rows = width // BLOCK, height // BLOCK
    step = np.zeros(before.shape, np.float32)  # how much a move of one of these pixels would change
    step[1:, 1:] = (cv2.absdiff(before[1:, 1:], before[1:, :-1]).astype(np.float32)
                    + cv2.absdiff(before[1:, 1:], before[:-1, 1:])) / 2
    step = blocks(step)
    across, down = (n * SHRINK * scale for n in (width / columns, height / rows))
    for left, top, right, bottom in covered:
        step[max(0, int(top // down)):max(0, int(bottom // down) + 1),
             max(0, int(left // across)):max(0, int(right // across) + 1)] = 0
    use = step > FLAT
    if use.sum() < 5:
        return True  # can't tell
    changed = blocks(cv2.absdiff(before, now).astype(np.float32))
    return (changed[use] > step[use] / 2).mean() > MOVED


def rank(waypoints, x, y, layer):
    """(cost, waypoint) of each, the best first. A waypoint: id, label, x, y, layer."""
    def cost(waypoint):
        away = math.hypot(waypoint[2] - x, waypoint[3] - y)
        times, more = OTHER_LAYER
        return away if waypoint[4] in (SURFACE, layer) else times * away + more
    return sorted((cost(waypoint), waypoint) for waypoint in waypoints)


class Travel:
    def __init__(self, guide, follower, view):
        """view() gives (the monitor, our own windows on it) as rects while the ring is
        wanted, else None. It is called on several threads, so it must not wait.
        """
        self.guide = guide
        self.follower = follower
        self.view = view
        self.ring = Ring()
        self.lock = threading.Lock()  # of the ring; never held while waiting for anything else
        self.wake = threading.Event()
        self.place = None  # see Place; None while the big map is not on screen
        self.before = None  # how the screen looked last time, unless the map stands still
        self.tried = None  # and when it was no big map
        self.next_try = 0  # when to try also a picture that does not stand still
        self.played = 0  # when the minimap or the big map last showed
        self.next_show = 0
        self.next_look = 0  # when to look at the icons again though the map did not move
        self.found = 0  # when the video's character was last found
        self.locked = set()  # ids of waypoints that showed as locked
        self.missing = set()  # and of those that did not show where they should be
        self.unlocked = {}  # id -> its exact x, y on the map, of those that showed as unlocked
        threading.Thread(target=self.run, daemon=True).start()

    def forget(self):
        """Another player may have unlocked others."""
        self.locked, self.missing, self.unlocked = set(), set(), {}
        self.next_look = 0

    def refresh(self):
        """Called whenever something changed, and often: hides the ring at once if it is
        not wanted any more, and else keeps it above the game.
        """
        with self.lock:
            if self.view():
                self.ring.raise_to_top()
            else:
                self.ring.show(None)
        self.wake.set()

    def run(self):
        while True:
            try:
                wait = self.look()
            except Exception:  # e.g. the screen could not be read
                traceback.print_exc()
                self.close()
                wait = RETRY
            self.wake.wait(wait)
            self.wake.clear()

    # -- where to --
    def destination(self):
        """x, y and layer of the video's character, or None if they are not known."""
        now = time.monotonic()
        spot = self.follower.spot
        if not self.follower.is_on() or not spot or now - self.follower.looked > LOOKED:
            return None  # the last if e.g. it was just switched on
        if not self.follower.lost:
            self.found = now
        elif now - self.found > LOST:
            return None
        x, y, _, layer = spot
        return x, y, layer

    def rank(self, to):
        return rank(self.guide.world.info["markers"][WAYPOINTS], *to)

    def closed(self):
        """Ids of those that can't be used, as far as the game's map has shown."""
        return self.locked | self.missing

    def best(self, to):
        """The waypoint for that destination, or None."""
        closed = self.closed()
        return next((waypoint for _, waypoint in self.rank(to) if waypoint[0] not in closed), None)

    def nearest(self):
        """The same for the round map."""
        to = self.view() and self.guide.world.info and self.destination()
        best = to and self.best(to)
        return self.guide.world.describe(best) if best else None

    # -- the big map --
    def look(self):
        """One look at the screen. Returns the seconds until the next."""
        view = self.view()
        if not view or not self.guide.big_map.known:  # not ready before the first round map is
            self.close()
            return UNWANTED
        return self.keep_up(*view) if self.place else self.find_map(*view)

    def close(self):
        self.place = self.before = self.tried = None
        self.next_try = time.monotonic() + RETRY
        with self.lock:
            self.ring.show(None)

    def small(self, monitor):
        """The screen in gray, made small. Cheap, so that it can be done often."""
        left, top, right, bottom = monitor
        side = SHRINK * self.scale(monitor)
        width, height = round((right - left) / side), round((bottom - top) / side)
        pixels = np.frombuffer(win32.small_screenshot(monitor, width, height), np.uint8)
        return cv2.cvtColor(pixels.reshape(height, width, 4), cv2.COLOR_BGRA2GRAY)

    @staticmethod
    def scale(monitor):
        left, top, right, bottom = monitor
        return min((right - left) / 1920, (bottom - top) / 1080)

    def find_map(self, monitor, windows):
        """The big map stands still, unlike the game. So only a new picture that stands
        still is worth the work of matching it.
        """
        if self.guide.sees_minimap(monitor):
            self.played = time.monotonic()
            self.close()
            return PLAYING
        wait = WAITING if time.monotonic() - self.played < OPENING else MENU
        now, covered, scale = self.small(monitor), from_corner(monitor, windows), self.scale(monitor)
        still = self.before is not None and not moved(self.before, now, covered, scale)
        new = self.tried is None or moved(self.tried, now, covered, scale)
        self.before = now
        if not new or not still and time.monotonic() < self.next_try:
            return wait
        if self.match(monitor, windows):
            return 0
        self.close()
        self.before = self.tried = now
        return wait

    def match(self, monitor, windows, again=False):
        """Find the place, and show the ring if the map stood still meanwhile. Returns
        whether it was found. again: it is known, and only the icons are looked at once more.
        """
        small = self.small(monitor)
        covered = from_corner(monitor, windows)
        hidden = covered + from_corner(monitor, self.ring.rects())
        screen, visible, scale = self.guide.big_map.prepare(self.guide.capture(monitor), covered)
        self.before = None
        matrix = self.guide.big_map.match(screen, visible)
        if matrix is None:
            return False
        self.place = Place(matrix[0, 0] / scale, matrix[0, 2], matrix[1, 2], small, covered, checked=again)
        if not moved(small, self.small(monitor), hidden, scale):
            seen = self.look_at_icons(screen, visible, scale)
            if not moved(small, self.small(monitor), hidden, scale):
                self.place = self.place._replace(seen=seen)
        self.show(monitor)
        self.next_look = time.monotonic() + (RETRY if again else AGAIN)
        self.played = time.monotonic()
        return True

    def unsure(self):
        """Whether it is not known if the best waypoint can be used, though it should show.
        Something may only have hidden it.
        """
        to = self.destination()
        best = to and next(waypoint[0] for _, waypoint in self.rank(to) if waypoint[0] not in self.locked)
        return best in self.place.seen and best not in self.unlocked

    def look_at_icons(self, screen, visible, scale):
        """Where exactly each waypoint is drawn, see Place.seen. Also learns which can be used."""
        height, width = visible.shape
        place, zoom = self.place, self.place.zoom * scale
        visible = cv2.erode(visible, np.ones((2 * ROOM + 1, 2 * ROOM + 1), np.uint8))  # all of the icon
        seen, locked = {}, set()
        for number, label, x, y, _ in self.guide.world.info["markers"][WAYPOINTS]:
            column, row = (x - place.left) / zoom, (y - place.top) / zoom
            if not (0 <= column < width and 0 <= row < height and visible[int(row), int(column)]):
                continue
            icon = icons.find(screen, label, column, row, zoom)
            if icon:
                seen[number] = icon[0] * scale, icon[1] * scale
                if icon[2]:
                    column, row = np.subtract(icon[:2], icons.MIDDLE[label])
                    self.unlocked[number] = column * zoom + place.left, row * zoom + place.top
                else:
                    locked.add(number)
            elif number in self.unlocked:
                continue  # something is over it, such as the cursor
            else:
                seen[number] = None
        self.locked = self.locked - seen.keys() | locked
        self.missing -= seen.keys()
        if any(seen.values()):  # else none may show yet, or not at this zoom
            self.missing |= {number for number, spot in seen.items() if not spot}
        return seen

    def keep_up(self, monitor, windows):
        small, covered, scale = self.small(monitor), from_corner(monitor, windows), self.scale(monitor)
        hidden = covered + self.place.covered + from_corner(monitor, self.ring.rects())
        if self.place.seen is not None and not moved(self.place.small, small, hidden, scale):
            if covered != self.place.covered:  # only our own windows were moved
                self.place = self.place._replace(small=small, covered=covered)
                self.next_show = 0
            if time.monotonic() > self.next_look:
                self.next_look = time.monotonic() + RETRY
                if self.unsure() or not self.place.checked:
                    self.match(monitor, windows, again=True)
            elif time.monotonic() > self.next_show:
                self.show(monitor)
            return SHOWING
        with self.lock:
            self.ring.show(None)
        if self.before is None:
            self.next_look = time.monotonic() + AGAIN  # by then the map may be closed
        elif not moved(self.before, small, hidden, scale) or time.monotonic() > self.next_look:
            if not self.match(monitor, windows):
                self.close()
            return 0
        self.before = small
        return MOVING

    def show(self, monitor):
        self.next_show = time.monotonic() + AGAIN
        to = self.destination()
        spot = to and self.spot(to, monitor)
        with self.lock:
            self.ring.show(spot if self.view() else None)

    def spot(self, to, monitor):
        """Where the ring belongs, or None if the waypoint is not in view or not sure."""
        place, scale = self.place, self.scale(monitor)
        best = self.best(to)
        if not best or place.seen is None or best[0] not in self.unlocked:
            return None
        number, label = best[:2]
        icon = place.seen.get(number)
        if not icon:  # something is over it, such as the cursor
            column, row = np.subtract(self.unlocked[number], (place.left, place.top)) / place.zoom
            icon = np.add((column, row), np.array(icons.MIDDLE[label]) * scale)
        x, y = icon
        width, height = monitor[2] - monitor[0], monitor[3] - monitor[1]
        left, top, right, bottom = (n * scale for n in MARGINS)
        room = ROOM * scale
        if not (left + room <= x <= width - right - room and top + room <= y <= height - bottom - room):
            return None
        if any(x0 - room < x < x1 + room and y0 - room < y < y1 + room for x0, y0, x1, y1 in place.covered):
            return None
        return Spot(round(monitor[0] + x), round(monitor[1] + y), scale)
