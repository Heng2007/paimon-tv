"""Finds the character of the video playing in the video window, so the round map
can show where the guide is.

Tutorials show the game's minimap in the top left corner. That corner is read from
the page (VideoWindow.picture) and matched with the world map like the player's own
minimap, see locate.py. Three things differ:
- Many creators enlarge the minimap, cut it off or paste letters on it. So it is
  found by its player arrow, whose size also tells how much it was enlarged.
- A video can jump to another place at any moment. So a place is only believed once
  a second, different picture agrees, unless the match is very clear.
- When the video shows the game's big map instead, bigmap.py is used.
"""
import base64
import threading
import time
from collections import deque

import cv2
import numpy as np

from .bigmap import BigMap
from .locate import ARROW, RADIUS, SURE, ZOOMS, Locator, minimap_mask

HEIGHT = 720  # the video's frame is worked on as if it were this high
PLACE = 112, 82.7  # the minimap's middle in such a frame, when it was not enlarged
SCALE = HEIGHT / 1080  # and its size, compared with a 1920x1080 screen
VIDEO_ZOOMS = *ZOOMS, 0.8  # 0.8: indoors in Snezhnaya, seen in a video
# A match must be this good and this much better than the next best place, or it
# waits for another picture that agrees.
CLEAR, CLEAR_MARGIN = 0.7, 0.15
MOVED = 5  # units: a second picture from the same spot proves nothing new
# Seconds between searches of the whole map. Each takes 1 to 3 s of two processor
# threads, so once every zoom was tried the wait doubles each round.
SEARCH_EVERY, SEARCH_AT_LEAST_EVERY = 2, 32
BIG_MAP_EVERY = 4  # seconds, at most
JUMP = 20  # seconds the video skips before the last place is forgotten
KEPT = 9  # pictures whose measured minimap places and sizes are averaged


def arrow_shapes():
    """The arrow in every direction, as (heading, picture, middle x, middle y, area)."""
    shapes = []
    for heading in range(0, 360, 6):
        turn = np.radians(heading)
        rotation = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
        shape = np.zeros((48, 48), np.uint8)
        cv2.fillPoly(shape, [np.int32((ARROW @ rotation.T + 24) * 16)], 1, shift=4)
        ys, xs = np.nonzero(shape)
        shapes.append((heading, shape > 0, xs.mean() - 24, ys.mean() - 24, len(xs)))
    return shapes


SHAPES = arrow_shapes()


def find_arrow(corner, expected=None):
    """match_arrow(), and if there is none, again with the duller colors of a small
    arrow in a strongly compressed video.
    """
    return (match_arrow(Locator.cyan(corner), expected)
            or match_arrow(Locator.cyan(corner, 120, 150), expected))


def match_arrow(cyan, expected):
    """The best (x, y, heading, size) in the corner of the video, or None. x, y is the
    point it turns around, the middle of the minimap. Size 1 is that of the arrow on
    a 1920x1080 screen.

    expected: where that point should be, if known. A small arrow looks almost the
    same turned by a third, but then it would turn around another point.
    """
    _, labels, blobs, middles = cv2.connectedComponentsWithStats(cyan.astype(np.uint8))
    best, best_fit = None, 0
    for number, (left, top, width, height, area) in enumerate(blobs):
        if number == 0 or not (50 < area < 1800 and 8 < width < 70 and 8 < height < 70):
            continue
        size = np.sqrt(area / SHAPES[0][4])
        x, y = middles[number]
        # The minimap is in the corner, though part of it may be cut off.
        radius = RADIUS * size
        if not (0.6 * radius < x < 2.3 * radius and 0.6 * radius < y < 1.9 * radius):
            continue
        blob = (labels == number).astype(np.float32)
        for heading, shape, middle_x, middle_y, _ in SHAPES:
            place = np.float32([[1 / size, 0, 24 + middle_x - x / size], [0, 1 / size, 24 + middle_y - y / size]])
            seen = cv2.warpAffine(blob, place, (48, 48)) > 0.5
            fit = (seen & shape).sum() / (seen | shape).sum()
            if fit < 0.6:
                continue
            if expected is not None:
                off = np.hypot(x - middle_x * size - expected[0], y - middle_y * size - expected[1]) / size
                fit -= min(0.02 * off, 0.15)
            if fit > best_fit:
                best_fit = fit
                best = x - middle_x * size, y - middle_y * size, heading, size
    return best


def find_rim(corner, x, y, size):
    """The radius of the circle around the arrow: where the picture changes the most."""
    radii = np.arange(RADIUS * size * 0.85, RADIUS * size * 1.3, 0.5)
    turns = np.radians(np.arange(0, 360, 2))
    rings = cv2.remap(cv2.GaussianBlur(corner, (0, 0), 1.2).astype(np.float32),
                      (x + np.outer(radii, np.sin(turns))).astype(np.float32),
                      (y - np.outer(radii, np.cos(turns))).astype(np.float32),
                      cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    change = np.minimum(np.abs(rings[4:] - rings[:-4]).sum(axis=2), 60).mean(axis=1)
    return radii[change.argmax() + 2]


def cut_out(corner, x, y, scale):
    """The minimap as locate.py wants it. The fourth channel is 0 where there is no
    map: outside the video, and under white icons and letters.
    """
    place = np.float32([[1 / scale, 0, RADIUS - x / scale], [0, 1 / scale, RADIUS - y / scale]])
    side = 2 * RADIUS, 2 * RADIUS
    how = cv2.INTER_AREA if scale > 1 else cv2.INTER_LINEAR
    minimap = cv2.warpAffine(corner, place, side, flags=how)
    inside = cv2.warpAffine(np.full(corner.shape[:2], 255, np.uint8), place, side)
    low, high = minimap.min(axis=2), minimap.max(axis=2)
    icons = cv2.dilate(((low > 195) & (high - low < 40)).astype(np.uint8), np.ones((9, 9), np.uint8))
    shown = minimap_mask(2 * RADIUS)[:, :, 0] > 0
    if icons[shown].mean() < 0.35:  # more than that is snow
        inside[icons > 0] = 0
    return np.dstack([minimap, inside])


def known_zoom(zoom):
    return min(VIDEO_ZOOMS, key=lambda known: abs(np.log(known / zoom)))


class Follower:
    def __init__(self, video, guide):
        """guide has the player's own Locator and BigMap: the maps are shared, the
        last place is not.
        """
        self.video = video
        self.locator = Locator(guide.world, guide.locator.coarse)
        self.big_map = BigMap(guide.world, self.locator, guide.big_map)
        self.lock = threading.Lock()
        self.scales = {}  # page -> how much its minimap is enlarged, once a match has shown it
        self.forget(None)

    def forget(self, page):
        """Start over, for another video."""
        self.page = page
        self.time = None  # of the last picture, in the video
        self.when = 0  # and on our clock
        self.spot = None  # x, y, heading, layer
        self.lost = False
        self.look_again = False  # even if it is the same picture: a search had to wait
        self.maybe = None  # x, y of a place that waits for a second picture
        self.sizes = deque(maxlen=KEPT)
        self.middles = deque(maxlen=KEPT)
        self.zoom_turn = 0
        self.wait, self.next_search, self.next_big_map = SEARCH_EVERY, 0, 0
        self.locator.last, self.locator.zoom = None, ZOOMS[0]

    def follow(self):
        """{"video": where the character is, or None}, or {"unchanged": True} while
        an earlier call is still searching.
        """
        if not self.lock.acquire(blocking=False):
            return {"unchanged": True}
        try:
            seen = self.video.picture(self.page, None if self.look_again else self.time)
            if seen is None or seen.get("same"):  # e.g. paused
                self.when = time.monotonic()  # for notice_jump: it did not play meanwhile
                return self.view()
            shown = self.spot and not self.lost
            if seen.get("page") != self.page:
                self.forget(seen.get("page"))
            if not seen:  # no video on the page
                return self.view()
            self.notice_jump(seen["time"])
            # After a jump the old place goes first, as finding the new one takes a while.
            self.look_again = bool(shown and (self.lost or not self.spot))
            if "image" in seen and not self.look_again:
                self.look(self.read(seen["image"], seen["height"]))
            return self.view()
        finally:
            self.lock.release()

    def view(self):
        if not self.spot:
            return {"video": None}
        x, y, heading, layer = self.spot
        return {"video": {"x": float(x), "y": float(y), "heading": heading, "lost": self.lost,
                          "layer": self.locator.world.layers.get(layer)}}

    @staticmethod
    def read(image, height, wanted=HEIGHT):
        """Resized so that the whole video frame would be wanted pixels high. height:
        what it is now, in this image's pixels.
        """
        pixels = cv2.imdecode(np.frombuffer(base64.b64decode(image), np.uint8), cv2.IMREAD_COLOR)
        return cv2.resize(pixels, None, fx=wanted / height, fy=wanted / height, interpolation=cv2.INTER_CUBIC)

    def notice_jump(self, video_time):
        now = time.monotonic()
        if self.time is not None:
            skipped = video_time - self.time
            if skipped < -1 or skipped > 2.5 * (now - self.when) + 1:  # faster than 2x speed plays
                self.maybe, self.lost = None, True
                self.wait, self.next_search = SEARCH_EVERY, 0
                if abs(skipped) > JUMP:
                    self.spot = self.locator.last = None
        self.time, self.when = video_time, now

    def look(self, corner):
        arrow = find_arrow(corner, self.middle())
        if arrow:
            self.middles.append(arrow[:2])
        spot = self.on_minimap(corner, arrow) if arrow else self.on_big_map()
        self.lost = not spot
        if spot:
            self.spot = spot

    # -- the minimap --
    def middle(self):
        """The minimap's middle, judging from the pictures so far, or None."""
        if not self.middles:
            return PLACE
        x, y = np.median(self.middles, axis=0)
        if np.hypot(x - PLACE[0], y - PLACE[1]) < 4:
            return PLACE
        return (x, y) if len(self.middles) > 2 else None

    def on_minimap(self, corner, arrow):
        x, y, heading, size = arrow
        scale = self.scale(corner, x, y, size)
        minimap = cut_out(corner, x, y, scale)
        last = self.locator.zoom  # tried first; may be slightly off a known one, see keep_in_mind()
        zooms = [last, *(zoom for zoom in VIDEO_ZOOMS if zoom != known_zoom(last))]
        found = self.locator.search(self.locator.search_nearby, minimap, zooms)
        if found and self.agrees(found, minimap):
            return self.believe(found, heading, scale)
        if found:
            if not self.maybe:
                self.keep_in_mind(found, scale)
            return None
        if self.maybe:  # the second picture does not agree
            self.maybe = None
            self.scales.pop(self.page, None)
            self.locator.zoom = known_zoom(self.locator.zoom)
            self.locator.last = None
            if self.spot:
                self.locator.last, self.locator.layer = self.spot[:2], self.spot[3]
        self.look_again = self.wait < SEARCH_AT_LEAST_EVERY  # also when paused, until all was tried
        if time.monotonic() < self.next_search:
            return None
        return self.search_everywhere(minimap, zooms, heading, scale)

    def search_everywhere(self, minimap, zooms, heading, scale):
        """One zoom each time, so that the work comes in small pieces."""
        zoom = zooms[self.zoom_turn % len(zooms)]
        self.zoom_turn += 1
        matches = self.locator.matches_around_zoom(minimap, zoom)
        found = self.locator.clear_winner(matches)
        if not found and self.zoom_turn % len(zooms) == 0:
            self.wait = min(2 * self.wait, SEARCH_AT_LEAST_EVERY)
            self.scales.pop(self.page, None)  # perhaps that was wrong
        self.next_search = time.monotonic() + self.wait
        if not found:
            return None
        if self.locator.clear_winner(matches, CLEAR, CLEAR_MARGIN):
            return self.believe(found, heading, scale)
        self.keep_in_mind(found, scale)
        return None

    def agrees(self, found, minimap):
        """Whether a place found near the last one can be believed."""
        x, y, zoom, layer = found
        if zoom == self.locator.zoom:
            if self.maybe:
                return np.hypot(x - self.maybe[0], y - self.maybe[1]) > MOVED
            if not self.lost:
                return True
        # The video may have cut to another place that looks a little like it.
        return max(self.locator.matches_near(minimap, zoom, layer, x, y, 8, 1))[0] > SURE

    def keep_in_mind(self, found, scale):
        """Wait for another picture, taken somewhat further on, that agrees."""
        self.maybe = self.locator.last = found[:2]
        self.locator.zoom, self.locator.layer = found[2:]
        self.scales[self.page] = scale
        self.look_again = False  # only a new picture helps now

    def believe(self, found, heading, scale):
        x, y, zoom, layer = found
        self.locator.last, self.locator.layer = (x, y), layer
        self.locator.zoom = known_zoom(zoom)
        self.scales[self.page] = scale * self.locator.zoom / zoom  # so that the zoom fits exactly
        self.maybe, self.look_again = None, False
        self.zoom_turn, self.wait = 0, SEARCH_EVERY
        return x, y, heading, layer

    def scale(self, corner, x, y, size):
        """How big the minimap is, compared with one on a 1920x1080 screen."""
        if self.page in self.scales:
            return self.scales[self.page]
        if abs(x - PLACE[0]) < 4 and abs(y - PLACE[1]) < 4:
            return SCALE
        self.sizes.append((size, find_rim(corner, x, y, size) / RADIUS))
        size, rim = np.median(self.sizes, axis=0)
        # Compression eats the edge of the arrow. The rim tells more exactly, unless
        # the creator cut the minimap out smaller than it is. So first something in
        # between, and one of them each time every zoom was tried in vain.
        size, rim = size * 1.12, rim * 1.03
        between = np.sqrt(size * rim) if abs(rim / size - 1) < 0.15 else size
        return (between, rim, size)[self.zoom_turn // len(VIDEO_ZOOMS) % 3]

    # -- the big map --
    def on_big_map(self):
        now = time.monotonic()
        self.look_again = now < self.next_big_map
        if self.look_again:
            return None
        self.next_big_map = now + BIG_MAP_EVERY
        seen = self.video.picture(self.page, None, whole=True)
        if not seen or "image" not in seen:
            return None
        spot = self.big_map.locate(self.read(seen["image"], seen["height"], 1080), [0, 0, 0, 0])
        if spot:
            self.maybe = None
        return spot
