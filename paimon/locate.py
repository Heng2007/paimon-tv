"""Finds the player by comparing a screenshot of the minimap with the world map.

It only looks at the screen. It works for the open world with the minimap set to
keep north up. Where there is little to see, such as open sea, it says so rather
than guess.
"""
import cv2
import numpy as np

from .worldmap import UNITS_PER_PIXEL

cv2.setNumThreads(2)  # leave the rest of the processor to the game

# The minimap on a 1920x1080 screen: center and half the width of the cut-out.
CENTER = 168, 124
RADIUS = 100
# One minimap pixel covers this many map units.
UNITS = 0.56
# A match counts if it is this good, and this much better than the next best place.
GOOD, MARGIN = 0.6, 0.08
NEARBY = 400  # units around the last position to try first
WALKED = 120  # units the player may have moved without teleporting
COARSE, FINE = 2, 1  # map levels
CANDIDATES = 30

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
        self.last = None

    def locate(self, screenshot, may_search_everywhere):
        """(x, y, heading in degrees clockwise from north), or None if unsure.

        may_search_everywhere() is asked before the slow search of the whole map.
        """
        minimap = cv2.resize(screenshot, (2 * RADIUS, 2 * RADIUS), interpolation=cv2.INTER_AREA)
        heading = self.heading(minimap)
        if heading is None:  # no arrow, so the minimap is not on screen
            return None
        spot = self.search_nearby(minimap)
        if not spot and may_search_everywhere():
            spot = self.search_everywhere(minimap)
        if not spot:
            return None
        self.last = spot
        return *spot, heading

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

    def fine_matches(self, minimap, x, y, reach, count):
        """Matches as (score, x, y) in units, within reach of a position."""
        units = UNITS_PER_PIXEL[FINE]
        size = round(2 * RADIUS * UNITS / units)
        ox, oy = self.world.info["origin"]
        left = round((x + ox - reach) / units - size / 2)
        top = round((y + oy - reach) / units - size / 2)
        side = size + round(2 * reach / units)
        fit = compare(self.world.image(FINE, left, top, side, side), minimap, size)
        return [(score, (left + px + size / 2) * units - ox, (top + py + size / 2) * units - oy)
                for score, px, py in peaks(fit, count, 12)]

    @staticmethod
    def clear_winner(matches):
        matches = sorted(matches, reverse=True)
        if not matches or matches[0][0] < GOOD:
            return None
        score, x, y = matches[0]
        rivals = [m[0] for m in matches if abs(m[1] - x) + abs(m[2] - y) > 40]
        return (x, y) if score - max(rivals, default=0) >= MARGIN else None

    def search_nearby(self, minimap):
        if not self.last:
            return None
        matches = self.fine_matches(minimap, *self.last, NEARBY, 5)
        spot = self.clear_winner(matches)
        if not spot:
            return None
        # Further away it must be a very good match, as after a teleport the
        # right place is not here at all.
        walked = np.hypot(spot[0] - self.last[0], spot[1] - self.last[1]) < WALKED
        return spot if walked or max(matches)[0] > 0.8 else None

    def search_everywhere(self, minimap):
        units = UNITS_PER_PIXEL[COARSE]
        size = round(2 * RADIUS * UNITS / units)
        ox, oy = self.world.info["origin"]
        image, left, top = self.coarse_map()
        fit = compare(image, minimap, size)
        matches = []
        for _, px, py in peaks(fit, CANDIDATES, 6):
            matches += self.fine_matches(minimap, (left + px + size / 2) * units - ox,
                                         (top + py + size / 2) * units - oy, 16, 1)
        return self.clear_winner(matches)

    def coarse_map(self):
        """The whole map in one image, without the empty space around it."""
        version = self.world.info["version"]
        if not self.coarse or self.coarse[0] != version:
            tiles = [(x, y) for level, x, y in self.world.info["tiles"] if level == COARSE]
            xs, ys = zip(*tiles)
            left, top = min(xs) * 256, min(ys) * 256
            image = self.world.image(COARSE, left, top, (max(xs) + 1) * 256 - left, (max(ys) + 1) * 256 - top)
            ys, xs = np.nonzero(image[::8, ::8].max(axis=2) > 40)  # brighter than the border
            x0, y0, x1, y1 = xs.min() * 8, ys.min() * 8, xs.max() * 8 + 8, ys.max() * 8 + 8
            self.coarse = version, image[y0:y1, x0:x1].copy(), left + x0, top + y0
        return self.coarse[1:]
