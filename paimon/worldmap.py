"""The world map and oculus positions, downloaded once and then used offline.

They come from HoYoverse's public interactive map. A position is in that map's
own units: x to the east and y to the south, from the map's origin.
"""
import gzip
import json
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from . import config

FOLDER = config.DATA / "map"
API = "https://sg-public-api-static.hoyolab.com/common/map_user/ys_obc/v1/map"
QUERY = "?map_id=2&app_sn=ys_obc&lang=en-us"
TILES = "https://act-webstatic.hoyoverse.com/map_manage/map/2"
OCULI = {5: "Anemoculus", 6: "Geoculus", 194: "Electroculus", 403: "Dendroculus",
         508: "Hydroculus", 626: "Pyroculus", 694: "Lunoculus", 833: "Cryoculus"}
TILE = 256
# Map level: how many map units one pixel covers. Level 3 is made from level 2.
UNITS_PER_PIXEL = {1: 2, 2: 4, 3: 8}
EMPTY_TILE = 100  # the server sends a tiny file where there is no map


def fetch(url):
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as reply:
                data = reply.read()
                return gzip.decompress(data) if reply.headers.get("Content-Encoding") == "gzip" else data
        except OSError:
            if attempt == 2:
                raise
            time.sleep(1)


def fetch_api(name):
    reply = json.loads(fetch(f"{API}/{name}{QUERY}"))
    if reply["retcode"] != 0:
        raise OSError(f"The map server answered: {reply['message']}")
    return reply["data"]


class WorldMap:
    def __init__(self):
        self.info = None  # see download()
        self.checked = False
        self.lock = threading.Lock()

    def prepare(self, on_progress):
        """Make the map ready, downloading it the first time and after game updates."""
        with self.lock:
            if self.checked:
                return
            try:
                self.info = json.loads((FOLDER / "info.json").read_text("utf-8"))
            except (OSError, ValueError):
                pass
            try:
                latest = fetch_api("info")["info"]["detail_v2"]
                if not self.info or self.info["version"] != latest["map_version"]:
                    self.info = self.download(latest, on_progress)
            except (OSError, KeyError, ValueError):
                if not self.info:
                    raise
                # Offline or the server changed: the map we have still works.
            self.checked = True

    def download(self, latest, on_progress):
        version = latest["map_version"]
        folder = FOLDER / version
        folder.mkdir(parents=True, exist_ok=True)
        width, height = latest["total_size"]
        done, total = 0, 0

        def get(tile):
            level, x, y = tile
            path = folder / f"{level}_{x}_{y}.webp"
            if not path.exists():
                data = fetch(f"{TILES}/{version}/{x}_{y}_N{level}.webp")
                if len(data) < EMPTY_TILE:
                    return None
                part = path.with_suffix(".part")
                part.write_bytes(data)
                part.replace(path)
            return tile

        def get_all(pool, tiles):
            nonlocal done
            found = []
            for tile in pool.map(get, tiles):
                done += 1
                on_progress(round(100 * done / total))
                found += [tile] if tile else []
            return found

        size = TILE * UNITS_PER_PIXEL[2]
        coarse = [(2, x, y) for x in range(-(-width // size)) for y in range(-(-height // size))]
        total = len(coarse) * 2  # corrected once we know which areas have a map
        with ThreadPoolExecutor(8) as pool:
            found = get_all(pool, coarse)
            fine = [(1, x * 2 + i, y * 2 + j) for _, x, y in found for i in (0, 1) for j in (0, 1)]
            total = len(coarse) + len(fine)
            found += get_all(pool, fine)

        icons = {}
        points = fetch_api("point/list")
        for label in points["label_list"]:
            if label["id"] in OCULI:
                (folder / f"icon_{label['id']}.png").write_bytes(fetch(label["icon"]))
                icons[label["id"]] = OCULI[label["id"]]
        info = {
            "version": version,
            "origin": latest["origin"],
            "tiles": found,
            "oculi": [[p["id"], p["label_id"], round(p["x_pos"], 1), round(p["y_pos"], 1)]
                      for p in points["point_list"] if p["label_id"] in icons],
        }
        # Written last, so an interrupted download starts again.
        (FOLDER / "info.json").write_text(json.dumps(info), "utf-8")
        return info

    def file(self, name):
        """The bytes of a tile ("1_20_30.webp") or icon ("icon_5.png"), or None."""
        try:
            return (FOLDER / self.info["version"] / name).read_bytes()
        except OSError:
            return None

    def image(self, level, left, top, width, height):
        """Part of the map as an image. All numbers are pixels of that level."""
        out = np.zeros((height, width, 3), np.uint8)
        for x in range(left // TILE, (left + width - 1) // TILE + 1):
            for y in range(top // TILE, (top + height - 1) // TILE + 1):
                data = self.file(f"{level}_{x}_{y}.webp")
                if data is None:
                    continue
                tile = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
                x0, y0 = max(left, x * TILE), max(top, y * TILE)
                x1 = min(left + width, x * TILE + tile.shape[1])
                y1 = min(top + height, y * TILE + tile.shape[0])
                out[y0 - top:y1 - top, x0 - left:x1 - left] = tile[
                    y0 - y * TILE:y1 - y * TILE, x0 - x * TILE:x1 - x * TILE]
        return out

    def nearest_oculus(self, x, y, found):
        """The closest oculus whose id is not in found, or None."""
        left = [o for o in self.info["oculi"] if o[0] not in found]
        if not left:
            return None
        number, kind, ox, oy = min(left, key=lambda o: (o[2] - x) ** 2 + (o[3] - y) ** 2)
        return {"id": number, "kind": kind, "name": OCULI[kind], "x": ox, "y": oy}
