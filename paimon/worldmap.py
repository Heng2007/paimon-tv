"""The world map, its underground and underwater layers, and where things are.
Downloaded once and then used offline.

They come from HoYoverse's public interactive map. A position is in that map's
own units: x to the east and y to the south, from the map's origin.
"""
import collections
import functools
import gzip
import itertools
import json
import shutil
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from . import config, markers

FOLDER = config.DATA / "map"
API = "https://sg-public-api-static.hoyolab.com/common/map_user/ys_obc"
QUERY = "?map_id=2&app_sn=ys_obc&lang="
TILES = "https://act-webstatic.hoyoverse.com/map_manage/map/2"
TILE = 256
# Map level: how many map units one pixel covers. Level 3 is made from level 2.
UNITS_PER_PIXEL = {1: 2, 2: 4, 3: 8}
EMPTY_TILE = 100  # the server sends a tiny file where there is no map
FORMAT = 5  # of info.json; raise it when download() saves something new
SURFACE = 0  # layer id
DARK = 0.25  # on another layer, the game shows the surface this dark around it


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


def fetch_api(name, language="en-us"):
    reply = json.loads(fetch(f"{API}/{name}{QUERY}{language}"))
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
                latest = fetch_api("v1/map/info")["info"]["detail_v2"]
                if (not self.info or self.info["version"] != latest["map_version"]
                        or self.info.get("format") != FORMAT):
                    self.info = self.download(latest, on_progress)
            except (OSError, KeyError, ValueError):
                if not self.info or "markers" not in self.info:  # nothing, or too old
                    raise
                # Offline or the server changed: the map we have still works.
            self.checked = True

    def download(self, latest, on_progress):
        version = latest["map_version"]
        folder = FOLDER / version
        folder.mkdir(parents=True, exist_ok=True)
        width, height = latest["total_size"]
        done, total = 0, 0

        def save(path, data):
            part = path.with_suffix(".part")
            part.write_bytes(data)
            part.replace(path)

        def get_layer(layer):
            path = folder / f"layer_{layer['id']}.png"
            if not path.exists():
                save(path, fetch(layer.pop("url")))
            layer.pop("url", None)
            return layer

        def get_tile(tile):
            level, x, y = tile
            path = folder / f"{level}_{x}_{y}.webp"
            if not path.exists():
                data = fetch(f"{TILES}/{version}/{x}_{y}_N{level}.webp")
                if len(data) < EMPTY_TILE:
                    return None
                save(path, data)
            return tile

        def get_all(pool, get, things):
            nonlocal done
            found = []
            for thing in pool.map(get, things):
                done += 1
                on_progress(round(100 * done / total))
                found += [thing] if thing else []
            return found

        layers, layer_of = [], {}  # layer_of: point id -> layer id
        for group in fetch_api("v2/map/point_group")["list"]:
            for floor in group["floors"]:
                image = floor["overlay"]
                if image["url"]:
                    layers.append({"id": floor["id"], "name": floor["floor_name"], "url": image["url"],
                                   "rect": [image["l_x"], image["l_y"], image["r_x"], image["r_y"]]})
                    layer_of.update(dict.fromkeys(floor["point_ids"], floor["id"]))

        same_map = self.info and self.info["version"] == version and "tiles" in self.info
        size = TILE * UNITS_PER_PIXEL[2]
        # Only a newer format of info.json: the tiles are here already.
        coarse = [tuple(t) for t in self.info["tiles"] if t[0] == 2] if same_map else [
            (2, x, y) for x in range(-(-width // size)) for y in range(-(-height // size))]
        total = len(coarse) * 2 + len(layers)  # corrected once we know which areas have a map
        with ThreadPoolExecutor(8) as pool:
            found = get_all(pool, get_tile, coarse)
            fine = [(1, x * 2 + i, y * 2 + j) for _, x, y in found for i in (0, 1) for j in (0, 1)]
            total = len(coarse) + len(fine) + len(layers)
            found += get_all(pool, get_tile, fine)
            layers = get_all(pool, get_layer, layers)

        info = {
            "format": FORMAT,
            "version": version,
            "origin": latest["origin"],
            "tiles": found,
            "layers": layers,
            **self.download_markers(folder, layer_of),
        }
        # Written last, so an interrupted download starts again.
        (FOLDER / "info.json").write_text(json.dumps(info), "utf-8")
        for old in FOLDER.iterdir():
            if old.is_dir() and old != folder:
                shutil.rmtree(old, ignore_errors=True)
        return info

    def download_markers(self, folder, layer_of):
        """{"markers": kind -> [id, label, x, y, layer], "names": label -> name,
        "names_zh": label -> name in Chinese,
        "regions": [{"id", "names"}], "region_of": label -> id of the region with most of it}"""
        kinds = {label: kind for kind, labels in markers.LABELS.items() for label in labels}
        for category in fetch_api("v1/map/label/tree")["tree"]:
            for kind, number in markers.CATEGORIES.items():
                if category["id"] == number:
                    kinds.update({label["id"]: kind for label in category["children"]})
        points = fetch_api("v1/map/point/list")
        labels = [label for label in points["label_list"] if label["id"] in kinds]

        def get_icon(label):
            path = folder / f"icon_{label['id']}.png"
            if not path.exists():
                path.write_bytes(fetch(label["icon"]))
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(get_icon, labels))
        places = {kind: [] for kind in markers.KINDS}
        names = {str(label["id"]): label["name"] for label in labels}
        # Only the names again, in Chinese: the label tree has them all.
        chinese = {}
        tree = fetch_api("v1/map/label/tree", "zh-cn")["tree"]
        while tree:
            label = tree.pop()
            chinese[str(label["id"])] = label["name"]
            tree += label.get("children") or []
        names_zh = {number: chinese.get(number) or name for number, name in names.items()}
        areas = collections.defaultdict(collections.Counter)
        for p in points["point_list"]:
            if str(p["label_id"]) in names:
                areas[str(p["label_id"])][p.get("area_id")] += 1
                places[kinds[p["label_id"]]].append(
                    [p["id"], p["label_id"], round(p["x_pos"], 1), round(p["y_pos"], 1),
                     layer_of.get(p["id"], SURFACE)])
        return {"markers": places, "names": names, "names_zh": names_zh,
                "regions": self.download_regions(),
                "region_of": {label: count.most_common(1)[0][0] for label, count in areas.items()}}

    @staticmethod
    def download_regions():
        """Mondstadt, Liyue and so on, in the order the game added them."""
        english, chinese = (fetch_api("v1/map/get_area_pageLabel", language)["list"]
                            for language in ("en-us", "zh-cn"))
        chinese = {region["id"]: region["name"] for region in chinese}
        return [{"id": region["id"],
                 "names": {"en": region["name"], "zh": chinese.get(region["id"], region["name"])}}
                for region in sorted(english, key=lambda region: region["id"])]

    def path(self, name):
        return FOLDER / self.info["version"] / name

    def file(self, name):
        """The bytes of a tile ("1_20_30.webp"), "icon_5.png" or "layer_78.png", or None."""
        try:
            return self.path(name).read_bytes()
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

    @property
    def layers(self):
        """Layer id -> {"id", "name", "rect": left, top, right, bottom in units}."""
        return {layer["id"]: layer for layer in self.info.get("layers", [])}

    @functools.lru_cache(maxsize=24)
    def layer_pixels(self, layer, level):
        """The layer's own image at a map level, with transparency."""
        left, top, right, bottom = self.layers[layer]["rect"]
        units = UNITS_PER_PIXEL[level]
        data = np.frombuffer(self.file(f"layer_{layer}.png"), np.uint8)
        size = max(1, round((right - left) / units)), max(1, round((bottom - top) / units))
        return cv2.resize(cv2.imdecode(data, cv2.IMREAD_UNCHANGED), size, interpolation=cv2.INTER_AREA)

    def layer_image(self, layer, level, left, top, width, height):
        """Like image(), but as the game shows it when the player is on that layer."""
        source = 2 if level == 3 else level
        times = UNITS_PER_PIXEL[level] // UNITS_PER_PIXEL[source]
        base = self.image(source, left * times, top * times, width * times, height * times)
        if times > 1:
            base = cv2.resize(base, (width, height), interpolation=cv2.INTER_AREA)
        if layer == SURFACE:
            return base
        out = base.astype(np.float32) * DARK
        pixels = self.layer_pixels(layer, level)
        ox, oy = self.info["origin"]
        x = round((self.layers[layer]["rect"][0] + ox) / UNITS_PER_PIXEL[level]) - left
        y = round((self.layers[layer]["rect"][1] + oy) / UNITS_PER_PIXEL[level]) - top
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(width, x + pixels.shape[1]), min(height, y + pixels.shape[0])
        if x0 < x1 and y0 < y1:
            part = pixels[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
            alpha = part[:, :, 3:] / 255
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - alpha) + part[:, :, :3] * alpha
        return out.astype(np.uint8)

    def names(self, label):
        """The name of a label in each language."""
        name = self.info["names"][str(label)]
        return {"en": name, "zh": self.info.get("names_zh", {}).get(str(label), name)}

    def labels(self, kind):
        """What there is of a kind, such as all specialties, with region ids."""
        regions = self.info.get("region_of", {})
        return [{"id": label, "names": self.names(label), "region": regions.get(str(label))}
                for label in sorted({place[1] for place in self.info["markers"][kind]})]

    def places(self, kind, only, done):
        """[id, label, x, y, layer] of each thing whose id is not in done. only: one label, or None
        for the kinds where nothing is picked."""
        return [place for place in self.info["markers"][kind]
                if place[0] not in done and only in (None, place[1])]

    def nearest(self, kind, only, x, y, done):
        """The closest of places(), or None."""
        left = self.places(kind, only, done)
        if not left:
            return None
        return self.describe(min(left, key=lambda p: (p[2] - x) ** 2 + (p[3] - y) ** 2))

    def find(self, number):
        """The place with that id, or None."""
        everything = itertools.chain.from_iterable(self.info["markers"].values())
        return next((self.describe(place) for place in everything if place[0] == number), None)

    def describe(self, place):
        """One of places(), in the way that the page wants it."""
        number, label, x, y, layer = place
        names = self.names(label)
        return {"id": number, "label": label, "name": names["en"], "names": names,
                "x": x, "y": y, "layer": self.layers.get(layer)}
