"""Finds the player by comparing a screenshot of the minimap with the world map.

It only looks at the screen. It works for the open world, underground and underwater
layers included, with the minimap set to keep north up. Where there is little to see, such as open sea, it says so rather
than guess.
"""
import cv2
import numpy as np

from .worldmap import SURFACE, TILE, UNITS_PER_PIXEL

cv2.setNumThreads(2)  # leave the rest of the processor to the game

# The minimap on a 1920x1080 screen: center and half the width of the cut-out.
CENTER = 168, 124
RADIUS = 100
# Map units covered by one minimap pixel. The game zooms the minimap differently in
# different places; these were measured from screenshots. 5/6 is
# for some caves and indoors, such as in Snezhnaya.
ZOOMS = 5 / 3, 5 / 9, 5 / 6
OTHER_ZOOMS = 1.15, 1.4, 2.0, 2.35  # in case there are more
FINE_TUNE = 0.92, 0.96, 1.04, 1.08  # tried around each of those
# A match counts if it is this good, and this much better than the next best place.
GOOD, MARGIN = 0.6, 0.08
# The same when only the lines are compared, see lines().
GOOD_LINES, LINES_MARGIN = 0.5, 0.15
NEARBY = 400  # units around the last position to try first
WALKED = 120  # units the player may have moved without teleporting
SURE = 0.8  # below this, also look whether another layer fits better
COARSE = 3  # map level for searching everywhere
CANDIDATES = 150  # places from the coarse search to look at closely
LAYER_CANDIDATES = 60  # the same, on all layers together

# The player arrow pointing north, in minimap pixels from the center.
ARROW = np.array([(0, -12), (11, 9), (4, 7.5), (0, 11), (-4, 7.5), (-11, 9)], np.float32)


def minimap_area(monitor):
    """The part of the screen to capture, as [left, top, right, bottom]."""
    left, top, right, bottom = monitor
    scale = min((right - left) / 1920, (bottom - top) / 1080)
    x, y, r = (round(n * scale) for n in (*CENTER, RADIUS))
    return [left + x - r, top + y - r, left + x + r, top + y + r]


def minimap_mask(size):
    """1 where the minimap shows map: not the rim, the arrow or the N."""
    mask = np.zeros((2 * RADIUS, 2 * RADIUS), np.uint8)
    cv2.circle(mask, (RADIUS, RADIUS), 84, 255, -1)
    cv2.circle(mask, (RADIUS, RADIUS), 18, 0, -1)
    mask[:26, 80:120] = 0
    small = cv2.resize(mask, (size, size), interpolation=cv2.INTER_AREA) > 200
    return cv2.merge([small.astype(np.float32)] * 3)


def without_icons(minimap):
    """Adds a fourth channel: 0 under white icons and letters, which are not on the map."""
    low, high = minimap.min(axis=2), minimap.max(axis=2)
    icons = cv2.dilate(((low > 195) & (high - low < 40)).astype(np.uint8), np.ones((9, 9), np.uint8))
    shown = np.full(icons.shape, 255, np.uint8)
    if icons[minimap_mask(2 * RADIUS)[:, :, 0] > 0].mean() < 0.35:  # more than that is snow
        shown[icons > 0] = 0
    return np.dstack([minimap, shown])


def lines(image):
    """Only the lines, such as cliffs and paths, all equally strong. For places where the
    game paints the minimap in other colors than the map we have, such as the pit of
    the Chasm: nearly black on the map, soft blue on the minimap.
    """
    gray = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    change = gray - cv2.GaussianBlur(gray, (0, 0), 2)
    return change / (np.sqrt(cv2.GaussianBlur(change * change, (0, 0), 4)) + 4)


def compare(area, minimap, size, only_lines=False):
    """How well the minimap, shrunk to size, fits at each spot of area (-1 to 1).
    It may have a fourth channel, 0 where it shows no map.
    """
    small = cv2.resize(minimap, (size, size), interpolation=cv2.INTER_AREA)
    mask = minimap_mask(size)
    if small.shape[2] == 4:
        mask *= small[:, :, 3:] > 200
    if only_lines:
        area, small, mask, least = lines(area), lines(small), mask[:, :, 0].copy(), 0.25
        gray = area
    else:
        area, small, least = area.astype(np.float32), small[:, :, :3].astype(np.float32), 4
        gray = area.mean(axis=2)
    fit = cv2.matchTemplate(area, small, cv2.TM_CCOEFF_NORMED, mask=mask)
    # Flat spots give meaningless scores.
    box = dict(ddepth=-1, ksize=(size, size), anchor=(0, 0))
    variance = cv2.boxFilter(gray * gray, **box) - cv2.boxFilter(gray, **box) ** 2
    flat = variance[:fit.shape[0], :fit.shape[1]] < least
    fit[flat | ~np.isfinite(fit) | (fit > 1.001)] = -1
    return fit


def peaks(fit, count, apart):
    """The best spots as (score, x, y), at least this many pixels apart."""
    fit, found = fit.copy(), []
    for _ in range(count):
        _, score, _, (x, y) = cv2.minMaxLoc(fit)
        if score <= 0:
            break
        found.append((score, x, y))
        cv2.circle(fit, (x, y), apart, -1, -1)
    return found


class Locator:
    def __init__(self, world, coarse=None):
        """coarse: that of another Locator, to share its large images."""
        self.world = world
        self.coarse = {} if coarse is None else coarse  # see coarse_map() and coarse_layer_maps()
        self.last = None  # x, y
        self.from_big_map = False  # whether that was read from the big map
        self.zoom = ZOOMS[0]
        self.layer = SURFACE
        self.only_lines = False  # how to compare, see lines()

    def locate(self, screenshot, may_search_everywhere, thorough=False):
        """(x, y, heading in degrees clockwise from north, layer), or None if unsure.

        may_search_everywhere() is asked before the slow search of the whole map.
        thorough also tries zooms not seen before, which takes several times longer.
        """
        minimap = cv2.resize(screenshot, (2 * RADIUS, 2 * RADIUS), interpolation=cv2.INTER_AREA)
        heading = self.heading(minimap[RADIUS - 20:RADIUS + 20, RADIUS - 20:RADIUS + 20])
        if heading is None:  # no arrow, so the minimap is not on screen
            return None
        minimap = without_icons(minimap)
        zooms = [self.zoom, *(zoom for zoom in ZOOMS if zoom != self.zoom)]  # the last one first
        spot = self.look_near(minimap, zooms) or self.by_lines(self.look_near, minimap, zooms)
        if not spot and may_search_everywhere():
            spot = (self.search(self.search_everywhere, minimap, zooms)
                    or self.by_lines(self.search, self.search_everywhere, minimap, zooms))
            if not spot and thorough:
                rest = [zoom for zoom in OTHER_ZOOMS if zoom not in zooms]
                spot = self.search(self.search_around_zoom, minimap, rest)
        if not spot:
            return None
        x, y, self.zoom, self.layer = spot
        self.last = x, y
        self.from_big_map = False
        return x, y, heading, self.layer

    def look_near(self, minimap, zooms):
        """Around the last place, with the last zoom first in zooms."""
        if self.from_big_map:  # surely near here, but the zoom may be another one
            return self.search(self.search_nearby, minimap, zooms)
        # After a teleport, the old place at another zoom can look a bit like the new one.
        return (self.search_nearby(minimap, zooms[0])
                or self.search(self.search_nearby, minimap, zooms[1:], SURE))

    def by_lines(self, method, *args):
        """The same search, comparing only the lines. Wrong places fit much worse then
        (0.42 at most in tests, right ones mostly above 0.6).
        """
        self.only_lines = True
        try:
            return method(*args)
        finally:
            self.only_lines = False

    def search(self, method, minimap, zooms, least=0):
        """The (x, y, zoom, layer) that method finds, or None. A place can look a bit like
        another one at the wrong zoom, so unless it fits very well, the best one counts.
        It must fit better than least.
        """
        best, best_fit = None, least
        for zoom in zooms:
            spot = method(minimap, zoom)
            if spot:
                x, y, _, layer = spot
                fit = max(self.matches_near(minimap, spot[2], layer, x, y, 8, 1))[0]
                if fit > SURE:
                    return spot
                if fit > best_fit:
                    best, best_fit = spot, fit
        return best

    @staticmethod
    def cyan(image, least_saturation=170, least_value=190):
        """True where a pixel has the color of the player arrow."""
        hue, saturation, value = cv2.split(cv2.cvtColor(image, cv2.COLOR_BGR2HSV))
        return (hue > 84) & (hue < 100) & (saturation > least_saturation) & (value > least_value)

    def heading(self, middle):
        """Where the arrow in this 40x40 picture points, or None if there is none."""
        cyan = self.cyan(middle)

        def overlap(degrees):
            turn = np.radians(degrees)
            rotation = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
            shape = np.zeros((40, 40), np.uint8)
            cv2.fillPoly(shape, [np.int32((ARROW @ rotation.T + 20) * 16)], 1, shift=4)
            return (cyan & (shape > 0)).sum() / max(1, (cyan | (shape > 0)).sum())
        best = max(range(0, 360, 3), key=overlap)
        return best if overlap(best) > 0.45 else None

    def matches_near(self, minimap, zoom, layer, x, y, reach, count):
        """Matches as (score, x, y, zoom, layer) in units, within reach of a position."""
        level = 1 if zoom < 1 else 2
        units = UNITS_PER_PIXEL[level]
        size = round(2 * RADIUS * zoom / units)
        ox, oy = self.world.info["origin"]
        left = round((x + ox - reach) / units - size / 2)
        top = round((y + oy - reach) / units - size / 2)
        side = size + round(2 * reach / units)
        fit = compare(self.world.layer_image(layer, level, left, top, side, side), minimap, size, self.only_lines)
        return [(score, (left + px + size / 2) * units - ox, (top + py + size / 2) * units - oy, zoom, layer)
                for score, px, py in peaks(fit, count, 12)]

    def clear_winner(self, matches, good=None, margin=None):
        if good is None:
            good, margin = (GOOD_LINES, LINES_MARGIN) if self.only_lines else (GOOD, MARGIN)
        matches = sorted(matches, reverse=True)
        if not matches or matches[0][0] < good:
            return None
        score, x, y, zoom, layer = matches[0]
        # The same place found twice, or on two layers, is not a rival.
        rivals = [m[0] for m in matches if abs(m[1] - x) + abs(m[2] - y) > 70 * zoom]
        return (x, y, zoom, layer) if score - max(rivals, default=0) >= margin else None

    def search_nearby(self, minimap, zoom):
        if not self.last:
            return None
        matches = self.matches_near(minimap, zoom, self.layer, *self.last, NEARBY, 5)
        if not matches or max(matches)[0] < SURE:
            for layer in self.layers_near(*self.last, WALKED):
                if layer != self.layer:
                    matches += self.matches_near(minimap, zoom, layer, *self.last, WALKED, 3)
        spot = self.clear_winner(matches)
        if not spot:
            return None
        # Further away it must be a very good match, as after a teleport the
        # right place is not here at all.
        walked = np.hypot(spot[0] - self.last[0], spot[1] - self.last[1]) < WALKED
        return spot if walked or max(matches)[0] > SURE else None

    def layers_near(self, x, y, reach):
        return [SURFACE] + [
            number for number, layer in self.world.layers.items()
            if layer["rect"][0] - reach < x < layer["rect"][2] + reach
            and layer["rect"][1] - reach < y < layer["rect"][3] + reach]

    def search_everywhere(self, minimap, zoom):
        return self.clear_winner(self.matches_everywhere(minimap, zoom))

    def search_around_zoom(self, minimap, zoom):
        return self.clear_winner(self.matches_around_zoom(minimap, zoom))

    def matches_around_zoom(self, minimap, zoom):
        matches = self.matches_everywhere(minimap, zoom)
        for _, x, y, _, layer in sorted(matches, reverse=True)[:8]:
            for factor in FINE_TUNE:
                matches += self.matches_near(minimap, zoom * factor, layer, x, y, 24, 1)
        return matches

    def matches_everywhere(self, minimap, zoom):
        ox, oy = self.world.info["origin"]
        matches = []

        def look_closer(level, found):
            """found: (score, layer, x, y) of the middle, in pixels of the full map."""
            units = UNITS_PER_PIXEL[level]
            for _, layer, x, y in found:
                matches.extend(self.matches_near(
                    minimap, zoom, layer, x * units - ox, y * units - oy, 2 * units, 1))

        size = round(2 * RADIUS * zoom / UNITS_PER_PIXEL[COARSE])
        image, left, top = self.coarse_map()
        look_closer(COARSE, [(score, SURFACE, left + px + size / 2, top + py + size / 2)
                             for score, px, py in peaks(compare(image, minimap, size, self.only_lines), CANDIDATES, 3)])

        if matches and max(matches)[0] > SURE and self.clear_winner(matches):
            return matches  # surely on the surface, so skip the layers

        level = 2 if zoom < 1 else COARSE  # layers are small, so more detail is affordable
        size = round(2 * RADIUS * zoom / UNITS_PER_PIXEL[level])
        found = []
        for layer, image, left, top in self.coarse_layer_maps(level):
            if min(image.shape[:2]) > size:
                found += [(score, layer, left + px + size / 2, top + py + size / 2)
                          for score, px, py in peaks(compare(image, minimap, size, self.only_lines), 5, 3)]
        look_closer(level, sorted(found, reverse=True)[:LAYER_CANDIDATES])
        return matches

    def coarse_map(self):
        """The whole surface in one image, without the empty space around it, and
        where its top left corner is on the full map, in pixels of the same level.
        """
        version = self.world.info["version"]
        if self.coarse.get("surface", [None])[0] != version:
            image, left, top = self.surface()
            small = cv2.resize(image, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            self.coarse["surface"] = version, small, left // 2, top // 2
        return self.coarse["surface"][1:]

    def surface(self):
        """The same at map level 2. Large, so it is not kept."""
        tiles = [(x, y) for level, x, y in self.world.info["tiles"] if level == 2]
        xs, ys = zip(*tiles)
        left, top = min(xs) * TILE, min(ys) * TILE
        image = self.world.image(2, left, top, (max(xs) + 1) * TILE - left, (max(ys) + 1) * TILE - top)
        ys, xs = np.nonzero(image[::8, ::8].max(axis=2) > 40)  # brighter than the border
        x0, y0, x1, y1 = xs.min() * 8, ys.min() * 8, xs.max() * 8 + 8, ys.max() * 8 + 8
        return image[y0:y1, x0:x1].copy(), int(left + x0), int(top + y0)

    def coarse_layer_maps(self, level):
        """Every layer as (layer, image, left, top), in pixels of that level."""
        version = self.world.info["version"]
        if self.coarse.get(level, [None])[0] != version:
            units = UNITS_PER_PIXEL[level]
            ox, oy = self.world.info["origin"]
            # Room for the player to stand at the very edge of the layer.
            room = round(RADIUS * (max(OTHER_ZOOMS) if level == COARSE else 1) / units)
            maps = []
            for number, layer in self.world.layers.items():
                x0, y0, x1, y1 = layer["rect"]
                left, top = round((x0 + ox) / units) - room, round((y0 + oy) / units) - room
                width, height = round((x1 - x0) / units) + 2 * room, round((y1 - y0) / units) + 2 * room
                maps.append((number, self.world.layer_image(number, level, left, top, width, height), left, top))
            self.coarse[level] = version, maps
        return self.coarse[level][1]
