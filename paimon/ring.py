"""The ring drawn on the game's own map, around the waypoint to teleport to.

It is a window of its own, no larger than the ring, and only a picture: the mouse
goes through, so a click reaches the game, and it never becomes active.
"""
import functools
import threading
from typing import NamedTuple

import cv2
import numpy as np

from . import win32

HALF = 50  # of its picture's side, in pixels of a 1920x1080 screen like all sizes here
FINER = 4  # it is drawn this much larger first, for smooth edges
YELLOW, DARK = (0, 216, 255), (34, 28, 22)  # blue, green, red


class Spot(NamedTuple):
    x: int  # the middle of the ring on the screen
    y: int
    scale: float  # 1 on a 1920x1080 screen


@functools.lru_cache(maxsize=4)
def picture(scale):
    """Open in the middle, so that the waypoint stays visible."""
    unit, side = scale * FINER, 2 * round(HALF * scale)
    pixels = np.zeros((side * FINER, side * FINER, 4), np.float32)

    def place(points):  # from the middle, to what OpenCV counts in 1/16 of a pixel
        return np.int32(np.round((np.float64(points) * unit + side * FINER / 2 - 0.5) * 16))

    def paint(draw, color, alpha=1.0):
        nonlocal pixels
        shape = np.zeros(pixels.shape[:2], np.uint8)
        draw(shape)
        part = (shape[:, :, None] / 255 * alpha).astype(np.float32)
        pixels = pixels * (1 - part) + np.float32([*color, 255]) * part

    middle = tuple(int(n) for n in place([(0, 0)])[0])
    for width, color, alpha in ((13, DARK, 0.25), (8, DARK, 1), (4.5, YELLOW, 1)):
        paint(lambda shape: cv2.circle(shape, middle, round(31 * unit * 16), 255,
                                       round(width * unit), cv2.LINE_AA, 4), color, alpha)
    for turns in range(4):  # a small triangle on each, pointing at it
        tip = place(np.array([(0, -35), (6, -45), (-6, -45)]) @ np.linalg.matrix_power([[0, 1], [-1, 0]], turns))
        paint(lambda shape: (cv2.fillPoly(shape, [tip], 255, cv2.LINE_AA, 4),
                             cv2.polylines(shape, [tip], True, 255, round(4 * unit), cv2.LINE_AA, 4)), DARK)
        paint(lambda shape: cv2.fillPoly(shape, [tip], 255, cv2.LINE_AA, 4), YELLOW)
    return cv2.resize(pixels, (side, side), interpolation=cv2.INTER_AREA).round().astype(np.uint8)


class Ring:
    def __init__(self):
        self.proc = win32.WNDPROC(win32.user32.DefWindowProcW)  # kept, or Python would free it
        self.hwnd = None
        self.shown = None  # the Spot where it is
        ready = threading.Event()
        threading.Thread(target=self.run, args=(ready,), daemon=True).start()
        ready.wait()

    def run(self, ready):
        # A window gets its messages on the thread that created it.
        self.hwnd = win32.create_mark_window(self.proc, "PaimonTVMark")
        ready.set()
        win32.message_loop()

    def show(self, spot):
        """None hides it. Not from two threads at once."""
        before, self.shown = self.shown, spot
        if spot == before:
            return
        if spot:
            pixels = picture(spot.scale)
            side = len(pixels)
            win32.draw_mark(self.hwnd, spot.x - side // 2, spot.y - side // 2, side, side, pixels.tobytes())
        if not spot or not before:
            win32.show(self.hwnd, bool(spot))
        self.raise_to_top()

    def raise_to_top(self):
        if self.shown:
            win32.raise_to_top(self.hwnd)

    def rects(self):
        """[left, top, right, bottom] of the ring on the screen, in a list; empty while hidden."""
        if not self.shown:
            return []
        x, y, scale = self.shown
        half = len(picture(scale)) // 2
        return [[x - half, y - half, x + half, y + half]]
