"""What the round map shows: the player and the nearest oculus, chest or other thing."""
import base64
import threading
import time

import numpy as np

from . import config, win32
from .bigmap import BigMap
from .locate import Locator, minimap_area
from .markers import KINDS, ONCE, PICKABLE
from .worldmap import WorldMap

FULL_SEARCH_EVERY = 10  # seconds, at most, for automatic refreshes
SAME_PICTURE = 1.0  # average difference below which the minimap has not changed

# Errors are sent by name; ui/strings.js has them in words.
UNKNOWN = "unknown"  # where the player is


class Guide:
    def __init__(self, settings):
        self.settings = settings
        self.world = WorldMap()
        self.locator = Locator(self.world)
        self.big_map = BigMap(self.world, self.locator)
        self.skipped = set()  # ids passed over with "got it" that will be back next time
        self.player = None  # x, y, heading, layer
        self.lock = threading.Lock()
        self.last_full_search = 0
        self.last_picture = None  # the minimap at the last position found

    def prepare(self, on_progress):
        """Returns {} or {"error": ...}."""
        try:
            self.world.prepare(on_progress)
            self.big_map.keypoints()  # slow the first time, so not while the user waits on the big map
        except Exception as error:  # shown to the user instead
            print("map download failed:", repr(error))
            return {"error": "downloadFailed"}
        return {"origin": self.world.info["origin"]}

    def map_file(self, name):
        data = self.world.file(name)
        return data and base64.b64encode(data).decode()

    def locate(self, monitor, covered, automatic):
        """covered: where our own window is. Returns what to show, {"error": ...}, or
        for automatic refreshes also {"unchanged": True}.
        """
        with self.lock:
            picture = self.capture(minimap_area(monitor))
            if automatic and self.is_same(picture):
                return {"unchanged": True}
            spot = self.locator.locate(
                picture, lambda: self.may_search_everywhere(automatic), thorough=not automatic)
            if not spot:
                left, top = monitor[:2]
                covered = [covered[0] - left, covered[1] - top, covered[2] - left, covered[3] - top]
                spot = self.big_map.locate(self.capture(monitor), covered)
            self.last_picture = picture if spot else None
        if not spot:
            return {"error": UNKNOWN}
        self.player = spot
        return self.view()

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

    def choices(self, kind, on_progress):
        """What the player can pick of a kind: {"regions", "labels", "only"} or {"error": ...}."""
        if kind not in PICKABLE:
            return {"error": "wentWrong"}
        try:
            self.world.prepare(on_progress)
        except Exception as error:  # shown to the user instead
            print("map download failed:", repr(error))
            return {"error": "downloadFailed"}
        labels = self.world.labels(kind)
        used = {label["region"] for label in labels}
        # Ores are found all over, so regions would only be in the way.
        regions = [] if kind == "ores" else [
            region for region in self.world.info.get("regions", []) if region["id"] in used]
        return {"regions": regions, "labels": labels, "only": self.settings["only"].get(kind)}

    def choose(self, kind, label=None):
        """What to point to from now on, see markers.py. label: only this one, or None for any."""
        if kind not in KINDS:
            return
        self.settings["showing"] = kind
        if kind in PICKABLE:
            self.settings["only"].pop(kind, None)
            if label is not None:
                self.settings["only"][kind] = label

    def chosen(self):
        """The kind, the label picked or None, and the ids to leave out."""
        kind = self.settings["showing"]
        only = self.settings["only"].get(kind)
        if only is not None and not any(place[1] == only for place in self.world.info["markers"][kind]):
            only = None  # the map no longer has it
        return kind, only, self.skipped.union(config.found(self.settings))

    def places(self):
        """Every spot of what was picked, for when the user zooms."""
        kind, only, done = self.chosen()
        return self.world.places(kind, only, done) if kind in PICKABLE else []

    def mark_found(self, number, is_found):
        if self.settings["showing"] in ONCE:
            found = config.found(self.settings)
            if is_found and number not in found:
                found.append(number)
            elif not is_found and number in found:
                found.remove(number)
        elif is_found:
            self.skipped.add(number)
        else:
            self.skipped.discard(number)
        return self.view()

    def view(self):
        """The player at the last known position, and the nearest thing chosen."""
        if not self.player:
            return {"error": UNKNOWN}
        x, y, heading = (float(n) for n in self.player[:3])
        kind, only, done = self.chosen()
        return {"player": {"x": x, "y": y, "heading": heading},
                "layer": self.world.layers.get(self.player[3]),  # None on the surface
                "target": self.world.nearest(kind, only, x, y, done)}
