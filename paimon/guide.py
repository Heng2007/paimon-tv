"""What the round map shows: the player and the nearest oculus not yet found."""
import base64
import threading

import numpy as np

from . import win32
from .locate import Locator, minimap_area
from .worldmap import WorldMap


class Guide:
    def __init__(self, settings):
        self.settings = settings
        self.world = WorldMap()
        self.locator = Locator(self.world)
        self.player = None  # x, y, heading
        self.lock = threading.Lock()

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

    def locate(self, monitor):
        area = minimap_area(monitor)
        size = area[2] - area[0]
        pixels = np.frombuffer(win32.screenshot(area), np.uint8).reshape(size, size, 4)
        with self.lock:
            spot = self.locator.locate(pixels[:, :, :3].copy())
        if not spot:
            return {"error": "Can't tell where you are. Move a little, then press refresh."}
        self.player = spot
        return self.view()

    def mark_found(self, number, is_found):
        found = self.settings["found"]
        if is_found and number not in found:
            found.append(number)
        elif not is_found and number in found:
            found.remove(number)
        return self.view()

    def view(self):
        x, y, heading = (float(n) for n in self.player)
        return {"player": {"x": x, "y": y, "heading": heading},
                "oculus": self.world.nearest_oculus(x, y, set(self.settings["found"]))}
