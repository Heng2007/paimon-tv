"""What the round map shows: the player and the nearest oculus, chest or other thing."""
import base64
import collections
import threading
import time

import cv2
import numpy as np

from . import config, win32
from .bigmap import BigMap
from .locate import Locator, minimap_area
from .markers import KINDS, OCULI, ONCE, PICKABLE, WAYPOINTS
from .worldmap import WorldMap

FULL_SEARCH_EVERY = 15  # seconds, at most, for automatic refreshes
SAME_PICTURE = 1.0  # average difference below which the minimap has not changed

# Errors are sent by name; ui/strings.js has them in words.
UNKNOWN = "unknown"  # where the player is


def from_corner(monitor, rects):
    """Rects on the screen, counted from the top left corner of that monitor."""
    left, top = monitor[:2]
    return [[x0 - left, y0 - top, x1 - left, y1 - top] for x0, y0, x1, y1 in rects]


class Guide:
    def __init__(self, settings):
        self.settings = settings
        kind = settings["showing"]
        if kind in PICKABLE and kind not in settings["only"]:  # saved before picking one was possible
            settings["showing"] = OCULI
        self.world = WorldMap()
        self.locator = Locator(self.world)
        self.big_map = BigMap(self.world, self.locator)
        self.skipped = set()  # ids passed over with "got it" that will be back next time
        self.marked = []  # ids of every "got it" on this account since the start, for undo
        self.player = None  # x, y, heading, layer
        self.lock = threading.Lock()
        self.last_full_search = 0
        self.last_picture = None  # the minimap at the last position found

    def prepare(self, on_progress):
        """Returns what the round map needs from the start, or {"error": ...}."""
        try:
            self.world.prepare(on_progress)
            self.big_map.keypoints()  # slow the first time, so not while the user waits on the big map
        except Exception as error:  # shown to the user instead
            print("map download failed:", repr(error))
            return {"error": "downloadFailed"}
        info = self.world.info
        return {"origin": info["origin"], "waypoints": info["markers"][WAYPOINTS]}

    def load_world(self, on_progress):
        """Without the slow part of prepare(). Returns None or {"error": ...}."""
        try:
            self.world.prepare(on_progress)
        except Exception as error:  # shown to the user instead
            print("map download failed:", repr(error))
            return {"error": "downloadFailed"}

    def map_file(self, name):
        data = self.world.file(name)
        return data and base64.b64encode(data).decode()

    def locate(self, monitor, covered, automatic):
        """covered: where our own windows are. Returns what to show, {"error": ...}, or
        for automatic refreshes also {"unchanged": True}.
        """
        with self.lock:
            picture = self.capture(minimap_area(monitor))
            if automatic and self.is_same(picture):
                return {"unchanged": True}
            spot = self.locator.locate(
                picture, lambda: self.may_search_everywhere(automatic), thorough=not automatic)
            if not spot:
                spot = self.big_map.locate(self.capture(monitor), from_corner(monitor, covered))
            self.last_picture = picture if spot else None
        if not spot:
            return {"error": UNKNOWN}
        self.player = spot
        return self.view()

    def sees_minimap(self, monitor):
        """Whether the player arrow is where the minimap has it. Cheap."""
        left, top, right, bottom = minimap_area(monitor)
        edge = round((right - left) * 0.4)
        arrow = self.capture([left + edge, top + edge, right - edge, bottom - edge])
        return self.locator.heading(cv2.resize(arrow, (40, 40), interpolation=cv2.INTER_AREA)) is not None

    @staticmethod
    def capture(area):
        width, height = area[2] - area[0], area[3] - area[1]
        pixels = np.frombuffer(win32.screenshot(area), np.uint8).reshape(height, width, 4)
        return pixels[:, :, :3].copy()

    def is_same(self, picture):
        last = self.last_picture
        return (last is not None and last.shape == picture.shape
                and np.abs(last.astype(np.int16) - picture).mean() < SAME_PICTURE)

    def may_search_everywhere(self, automatic):
        """It is heavy work, so automatic refreshes must not repeat it all the time."""
        if automatic and time.monotonic() - self.last_full_search < FULL_SEARCH_EVERY:
            return False
        self.last_full_search = time.monotonic()
        return True

    def switch_account(self):
        """Skipped things are skipped by the player who skipped them."""
        self.skipped.clear()
        self.marked.clear()

    def choices(self, kind, on_progress):
        """What the player can pick of a kind: {"regions", "labels", "only"} or {"error": ...}."""
        if kind not in PICKABLE:
            return {"error": "wentWrong"}
        if problem := self.load_world(on_progress):
            return problem
        labels = self.world.labels(kind)
        used = {label["region"] for label in labels}
        # Ores are found all over, so regions would only be in the way.
        regions = [] if kind == "ores" else [
            region for region in self.world.info.get("regions", []) if region["id"] in used]
        return {"regions": regions, "labels": labels, "only": self.settings["only"].get(kind)}

    def counts(self, on_progress):
        """How much of everything that is taken once the account in use has, or {"error": ...}."""
        if problem := self.load_world(on_progress):
            return problem
        done = set(config.found(self.settings))
        kinds = []
        for kind in KINDS:
            if kind not in ONCE:
                continue
            places = self.world.info["markers"][kind]
            total = collections.Counter(place[1] for place in places)
            found = collections.Counter(place[1] for place in places if place[0] in done)
            kinds.append({"kind": kind, "labels": [
                {"id": label["id"], "names": label["names"],
                 "found": found[label["id"]], "total": total[label["id"]]}
                for label in self.world.labels(kind)]})
        return {"kinds": kinds}

    def choose(self, kind, label=None):
        """What to point to from now on, see markers.py. label: which one, for PICKABLE kinds."""
        if kind not in KINDS or (kind in PICKABLE) != (label is not None):
            return
        self.settings["showing"] = kind
        if label is not None:
            self.settings["only"][kind] = label

    def chosen(self):
        """The kind, the label picked (None for kinds without picking), and the ids to leave out."""
        kind = self.settings["showing"]
        return kind, self.settings["only"].get(kind), self.skipped.union(config.found(self.settings))

    def places(self):
        """Every spot of what was picked, for when the user zooms."""
        kind, only, done = self.chosen()
        return self.world.places(kind, only, done) if kind in PICKABLE else []

    def mark_found(self, number):
        if self.settings["showing"] not in ONCE:
            self.skipped.add(number)
        elif number not in config.found(self.settings):
            config.found(self.settings).append(number)
        if number not in self.marked:
            self.marked.append(number)
        return self.view()

    def undo_found(self):
        """Take back the last "got it", also of another kind than what shows now."""
        if not self.marked:
            return self.view()
        number = self.marked.pop()
        self.skipped.discard(number)
        found = config.found(self.settings)
        if number in found:
            found.remove(number)
        return self.view() | {"undone": self.world.find(number)}

    def view(self):
        """The player at the last known position, and the nearest thing chosen."""
        if not self.player:
            return {"error": UNKNOWN}
        x, y, heading = (float(n) for n in self.player[:3])
        return {"player": {"x": x, "y": y, "heading": heading},
                "layer": self.world.layers.get(self.player[3]),  # None on the surface
                "canUndo": bool(self.marked),
                "target": self.target()}

    def target(self):
        """The nearest thing chosen, or None."""
        if not self.player:
            return None
        kind, only, done = self.chosen()
        return self.world.nearest(kind, only, *self.player[:2], done)
