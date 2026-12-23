"""Finds the player on the game's big map, the one that opens with M.

It shows far more than the minimap, so it works where the minimap has too little
to go on. Matching uses SIFT keypoints: small distinctive details that can be
recognized at any zoom.
"""
import threading

import cv2
import numpy as np

from .worldmap import SURFACE, UNITS_PER_PIXEL

LEVEL = 2  # map level the keypoints come from
AREA = 70, 90, 1780, 1000  # of a 1920x1080 screen: the map without the buttons around it
ARROW_SIZE = 1.67  # the player arrow, compared with the one on the minimap
ENOUGH = 25  # keypoints that must agree on the place
AROUND = 130  # pixels around the arrow used to tell which layer it is


class BigMap:
    def __init__(self, world, locator, like=None):
        """like: another BigMap, to share its keypoints."""
        self.world = world
        self.locator = locator
        self.sift = cv2.SIFT_create(contrastThreshold=0.01)
        self.known = like.known if like else {}  # version -> (matcher, positions in units)
        self.matching = like.matching if like else threading.Lock()  # they share the matcher

    def locate(self, screen, covered):
        """Like Locator.locate(), from a picture of the whole screen.

        covered: [left, top, right, bottom] of our own window on it.
        """
        height, width = screen.shape[:2]
        scale = 1 / min(width / 1920, height / 1080)
        if abs(scale - 1) > 0.01:
            screen = cv2.resize(screen, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        visible = np.zeros(screen.shape[:2], np.uint8)
        left, top, right, bottom = AREA
        visible[top:bottom, left:right] = 255
        left, top, right, bottom = (max(0, round(n * scale)) for n in covered)
        visible[top:bottom, left:right] = 0

        arrow = self.find_arrow(screen, visible)
        if not arrow:
            return None
        x, y, heading = arrow
        place = self.match(screen, visible)
        if place is None:
            return None
        units = place[0, 0]
        spot = place @ [x, y, 1]
        layer, spot = self.find_layer(screen, x, y, units, *spot)
        self.locator.last, self.locator.layer = spot, layer
        self.locator.from_big_map = True
        return *spot, heading, layer

    def find_arrow(self, screen, visible):
        """(x, y, heading) of the player arrow, or None if this is not the big map."""
        cyan = self.locator.cyan(screen) & (visible > 0)
        _, _, blobs, middles = cv2.connectedComponentsWithStats(cyan.astype(np.uint8))
        half = round(20 * ARROW_SIZE)
        for (left, top, width, height, area), (x, y) in zip(blobs[1:], middles[1:]):
            if not (350 < area < 1200 and 22 < width < 52 and 22 < height < 52):
                continue
            column, row = round(x), round(y)
            patch = screen[max(0, row - half):row + half, max(0, column - half):column + half]
            if patch.shape[:2] != (2 * half, 2 * half):
                continue
            heading = self.locator.heading(cv2.resize(patch, (40, 40), interpolation=cv2.INTER_AREA))
            if heading is not None:
                # The arrow turns around a point a little ahead of its middle.
                turn = np.radians(heading)
                return x + 3.4 * np.sin(turn), y - 3.4 * np.cos(turn), heading
        return None

    def match(self, screen, visible):
        """The matrix from screen pixels to map units, or None if unsure."""
        points, details = self.sift.detectAndCompute(cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY), visible)
        if details is None or len(points) < ENOUGH:
            return None
        matcher, positions = self.keypoints()
        with self.matching:
            nearest = matcher.knnMatch(details, k=2)
        pairs = [pair[0] for pair in nearest
                 if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance]
        if len(pairs) < ENOUGH:
            return None
        place, agree = cv2.estimateAffinePartial2D(
            np.float32([points[pair.queryIdx].pt for pair in pairs]),
            np.float32([positions[pair.trainIdx] for pair in pairs]),
            ransacReprojThreshold=12, maxIters=5000)
        if place is None or agree.sum() < ENOUGH:
            return None
        # The big map is never turned.
        turned = abs(np.degrees(np.arctan2(place[1, 0], place[0, 0])))
        return place if turned < 2 else None

    def keypoints(self):
        """Those of the surface and all layers, worked out once per map version."""
        info = self.world.info
        if info["version"] not in self.known:
            path = self.world.path("keypoints.npz")
            try:
                with np.load(path) as saved:
                    details, positions = saved["details"], saved["positions"]
            except (OSError, ValueError, KeyError):
                details, positions = self.compute_keypoints()
                np.savez(path, details=details, positions=positions)
            matcher = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=64))
            matcher.add([details.astype(np.float32)])
            matcher.train()
            self.known.clear()
            self.known[info["version"]] = matcher, positions
        return self.known[info["version"]]

    def compute_keypoints(self):
        units = UNITS_PER_PIXEL[LEVEL]
        ox, oy = self.world.info["origin"]
        details, positions = [], []

        def add(image, left, top, inside=None):
            points, found = self.sift.detectAndCompute(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), inside)
            if points:  # a tiny layer may have none
                details.append(found.astype(np.uint8))
                positions.append((np.float32([p.pt for p in points]) + [left, top]) * units - [ox, oy])

        add(*self.locator.surface())
        for number, layer in self.world.layers.items():
            pixels = self.world.layer_pixels(number, LEVEL)
            height, width = pixels.shape[:2]
            left = round((layer["rect"][0] + ox) / units)
            top = round((layer["rect"][1] + oy) / units)
            image = self.world.layer_image(number, LEVEL, left, top, width, height)
            add(image, left, top, (pixels[:, :, 3] > 128).astype(np.uint8) * 255)
        return np.concatenate(details), np.concatenate(positions).astype(np.float32)

    def find_layer(self, screen, x, y, units, map_x, map_y):
        """(layer, (x, y)): the layer that looks most like the map around the arrow."""
        column, row = round(x), round(y)
        around = screen[max(0, row - AROUND):row + AROUND, max(0, column - AROUND):column + AROUND]
        matches = []
        if around.shape[:2] == (2 * AROUND, 2 * AROUND):
            around = cv2.resize(around, (200, 200), interpolation=cv2.INTER_AREA)
            zoom = 2 * AROUND * units / 200
            for layer in self.locator.layers_near(map_x, map_y, 0):
                matches += self.locator.matches_near(around, zoom, layer, map_x, map_y, 12, 1)
        layer = max(matches)[4] if matches else SURFACE
        return layer, (float(map_x), float(map_y))
