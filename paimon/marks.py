"""Small marks drawn on the game's own map, such as a ring around a waypoint.

Each is a window of its own, no larger than the mark, and only a picture: the mouse
goes through, so a click reaches the game, and it never becomes active.
"""
import functools
import threading
from typing import NamedTuple

import cv2
import numpy as np

from . import win32

COUNT = 5  # windows; no more marks than that show at once
FINER = 4  # the pictures are drawn this much larger first, for smooth edges
STEP = 3  # degrees between the pictures of something that can turn
YELLOW, CREAM, DARK = (0, 216, 255), (216, 229, 236), (34, 28, 22)  # blue, green, red
# The same arrow as on the round map (ui/map.js): its parts from below to above.
ARROW = (((0, 176, 255), 1.0, [(0, -12), (11, 9), (4, 7.5), (0, 3), (-4, 7.5), (-11, 9)]),
         ((77, 233, 255), 1.0, [(0, -4), (5.5, 6), (0, 2), (-5.5, 6)]),
         ((160, 243, 255), 1.0, [(0, 2), (4.5, 7), (0, 11.5), (-4.5, 7)]))


class Mark(NamedTuple):
    name: str  # one of PICTURES
    x: int  # its middle on the screen
    y: int
    scale: float  # 1 on a 1920x1080 screen
    color: tuple = YELLOW
    turn: int = 0  # degrees clockwise
    count: int = 1  # of the chevrons


class Canvas:
    """Draws on nothing: what is left out stays fully transparent."""

    def __init__(self, half, scale, turn=0):
        self.unit = scale * FINER
        self.side = 2 * round(half * scale)
        self.pixels = np.zeros((self.side * FINER, self.side * FINER, 4), np.float32)
        turn = np.radians(turn)
        self.rotation = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])

    def points(self, points):
        """From the middle, in pixels of a 1920x1080 screen, to those OpenCV counts in 1/16."""
        placed = np.float64(points) @ self.rotation.T * self.unit + self.side * FINER / 2 - 0.5
        return np.int32(np.round(placed * 16))

    def paint(self, draw, color, alpha=1.0):
        shape = np.zeros(self.pixels.shape[:2], np.uint8)
        draw(shape)
        part = (shape[:, :, None] / 255 * alpha).astype(np.float32)
        self.pixels = self.pixels * (1 - part) + np.float32([*color, 255]) * part

    def circle(self, radius, width, color, alpha=1.0):
        middle = tuple(int(n) for n in self.points([(0, 0)])[0])
        self.paint(lambda shape: cv2.circle(shape, middle, round(radius * self.unit * 16), 255,
                                            round(width * self.unit), cv2.LINE_AA, 4), color, alpha)

    def shape(self, points, color, alpha=1.0, edge=0):
        """edge: how much wider than the points on each side."""
        def draw(shape):
            cv2.fillPoly(shape, [self.points(points)], 255, cv2.LINE_AA, 4)
            if edge:
                cv2.polylines(shape, [self.points(points)], True, 255, round(2 * edge * self.unit), cv2.LINE_AA, 4)
        self.paint(draw, color, alpha)

    def line(self, points, width, color, alpha=1.0):
        self.paint(lambda shape: cv2.polylines(shape, [self.points(points)], False, 255,
                                               round(width * self.unit), cv2.LINE_AA, 4), color, alpha)

    def finish(self):
        return cv2.resize(self.pixels, (self.side, self.side), interpolation=cv2.INTER_AREA).round().astype(np.uint8)


def draw_ring(scale, color, turn, count):
    """Around the waypoint to click, open in the middle so that it stays visible."""
    canvas = Canvas(50, scale)
    canvas.circle(31, 13, DARK, 0.25)
    canvas.circle(31, 8, DARK)
    canvas.circle(31, 4.5, color)
    for side in range(0, 360, 90):
        turn = np.radians(side)
        tip = [(x * np.cos(turn) - y * np.sin(turn), x * np.sin(turn) + y * np.cos(turn))
               for x, y in ((0, -35), (6, -45), (-6, -45))]
        canvas.shape(tip, DARK, edge=2)
        canvas.shape(tip, color)
    return canvas.finish()


def draw_faint(scale, color, turn, count):
    """The same for the next best ones."""
    canvas = Canvas(34, scale)
    canvas.circle(28, 5, DARK, 0.55)
    canvas.circle(28, 2.5, color, 0.8)
    return canvas.finish()


def draw_pointer(scale, color, turn, count):
    """Chevrons that point the way, as at the edge of the round map: more for further."""
    canvas = Canvas(36, scale, turn)
    lines = [[(-11, y + 6), (0, y - 6), (11, y + 6)] for y in (-10 + 11 * n for n in range(count))]
    for width, paint in ((11, DARK), (6, color)):
        for line in lines:
            canvas.line(line, width, paint)
    return canvas.finish()


def draw_arrow(scale, color, turn, count):
    """The character of the video, as on the round map."""
    canvas = Canvas(20, scale, turn)
    canvas.shape(ARROW[0][2], DARK, 0.9, edge=1.6)
    for part_color, alpha, points in ARROW:
        canvas.shape(points, part_color, alpha)
    return canvas.finish()


PICTURES = {"ring": draw_ring, "faint": draw_faint, "pointer": draw_pointer, "arrow": draw_arrow}


@functools.lru_cache(maxsize=64)
def picture(name, scale, color, turn, count):
    return PICTURES[name](scale, color, turn, count)


class Marks:
    def __init__(self):
        self.proc = win32.WNDPROC(win32.user32.DefWindowProcW)  # kept, or Python would free it
        self.windows = []
        self.shown = [None] * COUNT  # the Mark in each window
        ready = threading.Event()
        threading.Thread(target=self.run, args=(ready,), daemon=True).start()
        ready.wait()

    def run(self, ready):
        # A window gets its messages on the thread that created it.
        self.windows = [win32.create_mark_window(self.proc, "PaimonTVMark") for _ in range(COUNT)]
        ready.set()
        win32.message_loop()

    def show(self, marks):
        """Show exactly these. Not from two threads at once."""
        marks = [mark._replace(turn=round(mark.turn / STEP) * STEP % 360) for mark in marks[:COUNT]]
        for number, hwnd in enumerate(self.windows):
            mark = marks[number] if number < len(marks) else None
            before, self.shown[number] = self.shown[number], mark
            if mark == before:
                continue
            if mark:
                pixels = picture(mark.name, mark.scale, mark.color, mark.turn, mark.count)
                side = len(pixels)
                win32.draw_mark(hwnd, mark.x - side // 2, mark.y - side // 2, side, side, pixels.tobytes())
            if bool(mark) != bool(before):
                win32.show(hwnd, bool(mark))
                if mark:
                    win32.raise_to_top(hwnd)

    def raise_to_top(self):
        for hwnd, mark in zip(self.windows, self.shown):
            if mark:
                win32.raise_to_top(hwnd)

    def rects(self, names=tuple(PICTURES)):
        """[left, top, right, bottom] of each mark with one of these names on the screen."""
        rects = []
        for mark in self.shown:
            if mark and mark.name in names:
                half = len(picture(mark.name, mark.scale, mark.color, mark.turn, mark.count)) // 2
                rects.append([mark.x - half, mark.y - half, mark.x + half, mark.y + half])
        return rects
