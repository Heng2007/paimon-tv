"""What the round map shows: the player and the nearest oculus not yet found."""
import base64
import threading
import time

import numpy as np

from . import win32
from .locate import Locator, minimap_area
from .worldmap import WorldMap

FULL_SEARCH_EVERY = 10  # seconds, at most, for automatic refreshes
SAME_PICTURE = 1.0  # average difference below which the minimap has not changed


class Guide:
    def __init__(self, settings):
        self.settings = settings
        self.world = WorldMap()
        self.locator = Locator(self.world)
        self.player = None  # x, y, heading, layer
        self.lock = threading.Lock()
        self.last_full_search = 0
        self.last_picture = None  # the minimap at the last position found

    def prepare(self, on_progress):
        """Returns {} or {"error": ...}."""
        try:
            self.world.prepare(on_progress)
        except Exception as error:  # shown to the user instead
            print("map download failed:", repr(error))
            return {"error": "Could not download the map. Check your internet, then press refresh."}
        return {"origin": self.world.info["origin"]}

    def map_file(self, name):
        data = self.world.file(name)
        return data and base64.b64encode(data).decode()

    def locate(self, monitor, automatic):
        """What to show, {"error": ...}, or for automatic refreshes also
        {"unchanged": True}.
        """
        area = minimap_area(monitor)
        size = area[2] - area[0]
        with self.lock:
            pixels = np.frombuffer(win32.screenshot(area), np.uint8).reshape(size, size, 4)
            picture = pixels[:, :, :3].copy()
            if automatic and self.is_same(picture):
                return {"unchanged": True}
            spot = self.locator.locate(
                picture, lambda: self.may_search_everywhere(automatic), thorough=not automatic)
            self.last_picture = picture if spot else None
        if not spot:
            return {"error": "Can't tell where you are. Move a little, then press refresh."}
        self.player = spot
        return self.view()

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

    def mark_found(self, number, is_found):
        found = self.settings["found"]
        if is_found and number not in found:
            found.append(number)
        elif not is_found and number in found:
            found.remove(number)
        return self.view()

    def view(self):
        x, y, heading = (float(n) for n in self.player[:3])
        return {"player": {"x": x, "y": y, "heading": heading},
                "layer": self.world.layers.get(self.player[3]),  # None on the surface
                "oculus": self.world.nearest_oculus(x, y, set(self.settings["found"]))}
