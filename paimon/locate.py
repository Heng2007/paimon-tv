"""Finds the player by comparing a screenshot of the minimap with the world map.

It only looks at the screen. It works for the open world with the minimap set to
keep north up. Where there is little to see, such as open sea, it says so rather
than guess.
"""
import cv2
import numpy as np

from .worldmap import TILE, UNITS_PER_PIXEL

cv2.setNumThreads(2)  # leave the rest of the processor to the game

# The minimap on a 1920x1080 screen: center and half the width of the cut-out.
CENTER = 168, 124
RADIUS = 100
# Map units covered by one minimap pixel. The game zooms the minimap differently in
# different places; both of these were measured from screenshots.
ZOOMS = 1.67, 0.56
OTHER_ZOOMS = 1.15, 1.4, 2.0, 2.35, 0.8  # in case there are more
FINE_TUNE = 0.92, 0.96, 1.04, 1.08  # tried around each of those
# A match counts if it is this good, and this much better than the next best place.
GOOD, MARGIN = 0.6, 0.08
NEARBY = 400  # units around the last position to try first
WALKED = 120  # units the player may have moved without teleporting
COARSE = 3  # map level for searching everywhere
CANDIDATES = 150  # places from the coarse search to look at closely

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


def compare(area, minimap, size):
    """How well the minimap, shrunk to size, fits at each spot of area (-1 to 1)."""
    area = area.astype(np.float32)
    small = cv2.resize(minimap, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)
    fit = cv2.matchTemplate(area, small, cv2.TM_CCOEFF_NORMED, mask=minimap_mask(size))
    # Flat spots give meaningless scores.
    gray = area.mean(axis=2)
    box = dict(ddepth=-1, ksize=(size, size), anchor=(0, 0))
    variance = cv2.boxFilter(gray * gray, **box) - cv2.boxFilter(gray, **box) ** 2
    flat = variance[:fit.shape[0], :fit.shape[1]] < 4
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
    def __init__(self, world):
        self.world = world
        self.coarse = None  # version, image, left, top
        self.last = None  # x, y
        self.zoom = ZOOMS[0]

    def locate(self, screenshot, may_search_everywhere, thorough=False):
        """(x, y, heading in degrees clockwise from north), or None if unsure.

        may_search_everywhere() is asked before the slow search of the whole map.
        thorough also tries zooms not seen before, which takes several times longer.
        """
        minimap = cv2.resize(screenshot, (2 * RADIUS, 2 * RADIUS), interpolation=cv2.INTER_AREA)
        heading = self.heading(minimap)
        if heading is None:  # no arrow, so the minimap is not on screen
            return None
        zooms = [self.zoom, *(zoom for zoom in ZOOMS if zoom != self.zoom)]  # the last one first
        spot = self.search(self.search_nearby, minimap, zooms)
        if not spot and may_search_everywhere():
            spot = self.search(self.search_everywhere, minimap, zooms)
            if not spot and thorough:
                rest = [zoom for zoom in OTHER_ZOOMS if zoom not in zooms]
                spot = self.search(self.search_around_zoom, minimap, rest)
        if not spot:
            return None
        x, y, self.zoom = spot
        self.last = x, y
        return x, y, heading

    @staticmethod
    def search(method, minimap, zooms):
        """The first (x, y, zoom) that method finds, or None."""
        return next(filter(None, (method(minimap, zoom) for zoom in zooms)), None)

    def heading(self, minimap):
        middle = minimap[RADIUS - 20:RADIUS + 20, RADIUS - 20:RADIUS + 20]
        hue, saturation, value = cv2.split(cv2.cvtColor(middle, cv2.COLOR_BGR2HSV))
        cyan = (hue > 84) & (hue < 100) & (saturation > 170) & (value > 190)

        def overlap(degrees):
            turn = np.radians(degrees)
            rotation = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
            shape = np.zeros((40, 40), np.uint8)
            cv2.fillPoly(shape, [np.int32((ARROW @ rotation.T + 20) * 16)], 1, shift=4)
            return (cyan & (shape > 0)).sum() / max(1, (cyan | (shape > 0)).sum())
        best = max(range(0, 360, 3), key=overlap)
        return best if overlap(best) > 0.45 else None

    def matches_near(self, minimap, zoom, x, y, reach, count):
        """Matches as (score, x, y, zoom) in units, within reach of a position."""
        level = 1 if zoom < 1 else 2
        units = UNITS_PER_PIXEL[level]
        size = round(2 * RADIUS * zoom / units)
        ox, oy = self.world.info["origin"]
        left = round((x + ox - reach) / units - size / 2)
        top = round((y + oy - reach) / units - size / 2)
        side = size + round(2 * reach / units)
        fit = compare(self.world.image(level, left, top, side, side), minimap, size)
        return [(score, (left + px + size / 2) * units - ox, (top + py + size / 2) * units - oy, zoom)
                for score, px, py in peaks(fit, count, 12)]

    @staticmethod
    def clear_winner(matches):
        matches = sorted(matches, reverse=True)
        if not matches or matches[0][0] < GOOD:
            return None
        score, x, y, zoom = matches[0]
        # The same place found twice is not a rival.
        rivals = [m[0] for m in matches if abs(m[1] - x) + abs(m[2] - y) > 70 * zoom]
        return (x, y, zoom) if score - max(rivals, default=0) >= MARGIN else None

    def search_nearby(self, minimap, zoom):
        if not self.last:
            return None
        matches = self.matches_near(minimap, zoom, *self.last, NEARBY, 5)
        spot = self.clear_winner(matches)
        if not spot:
            return None
        # Further away it must be a very good match, as after a teleport the
        # right place is not here at all.
        walked = np.hypot(spot[0] - self.last[0], spot[1] - self.last[1]) < WALKED
        return spot if walked or max(matches)[0] > 0.8 else None

    def search_everywhere(self, minimap, zoom):
        return self.clear_winner(self.matches_everywhere(minimap, zoom))

    def search_around_zoom(self, minimap, zoom):
        matches = self.matches_everywhere(minimap, zoom)
        for _, x, y, _ in sorted(matches, reverse=True)[:8]:
            for factor in FINE_TUNE:
                matches += self.matches_near(minimap, zoom * factor, x, y, 24, 1)
        return self.clear_winner(matches)

    def matches_everywhere(self, minimap, zoom):
        units = UNITS_PER_PIXEL[COARSE]
        size = round(2 * RADIUS * zoom / units)
        ox, oy = self.world.info["origin"]
        image, left, top = self.coarse_map()
        matches = []
        for _, px, py in peaks(compare(image, minimap, size), CANDIDATES, 3):
            matches += self.matches_near(minimap, zoom, left + (px + size / 2) * units - ox,
                                         top + (py + size / 2) * units - oy, 2 * units, 1)
        return matches

    def coarse_map(self):
        """The whole map in one small image, without the empty space around it, and
        where its top left corner is, in units from the corner of the full map.
        """
        version = self.world.info["version"]
        if not self.coarse or self.coarse[0] != version:
            tiles = [(x, y) for level, x, y in self.world.info["tiles"] if level == 2]
            xs, ys = zip(*tiles)
            left, top = min(xs) * TILE, min(ys) * TILE
            image = self.world.image(2, left, top, (max(xs) + 1) * TILE - left, (max(ys) + 1) * TILE - top)
            ys, xs = np.nonzero(image[::8, ::8].max(axis=2) > 40)  # brighter than the border
            x0, y0, x1, y1 = xs.min() * 8, ys.min() * 8, xs.max() * 8 + 8, ys.max() * 8 + 8
            small = cv2.resize(image[y0:y1, x0:x1], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            units = UNITS_PER_PIXEL[2]
            self.coarse = version, small, int(left + x0) * units, int(top + y0) * units
        return self.coarse[1:]
