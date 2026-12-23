"""Finds a waypoint's icon on the game's big map, and tells whether it is unlocked.

HoYoverse's coordinates are up to 10 units off, which is half an icon when the map is
zoomed in. Some waypoints are not drawn at all, such as domains of an old quest or
those of another cave. And a locked waypoint is gray. All of that shows on the screen.

The icons are only recognized by the simple shapes below, drawn for this app.
"""
import cv2
import numpy as np

SIZE = 48  # of the drawings, in pixels of a 1920x1080 screen
PLACE = 24, 28  # where in them the waypoint's coordinates are
OFF = 10, 4  # an icon may be this many map units, and pixels, away from its coordinates
FITS = {3: 0.6, 2: 0.5, 154: 0.55}  # label -> how well it must fit; other places had 0.45 at most
MIDDLE = {3: (0, -5), 2: (0, -12), 154: (0, -4)}  # its middle, seen from its coordinates
UNLOCKED = 55  # saturation there: gray had 34 at most, the blue of unlocked ones 78 or more
PLAIN = 20  # brightness varies less than this where there is no icon at all


def draw(label):
    """(picture in gray, 1 where it counts)"""
    finer = 8
    picture = np.zeros((SIZE * finer, SIZE * finer), np.uint8)
    counts = picture.copy()

    def shape(points, gray, counted=255):
        points = np.int32((np.array(points) + PLACE) * finer)
        cv2.fillPoly(picture, [points], gray)
        cv2.fillPoly(counts, [points], counted)

    def disc(x, y, radius, gray, counted=255):
        turns = np.radians(np.arange(0, 360, 5))
        shape(np.stack([x + radius * np.cos(turns), y + radius * np.sin(turns)], axis=1), gray, counted)

    if label == 3:  # Teleport Waypoint: a leaf with an arch and a diamond in it
        leaf = np.array([(0, -24.5), (5, -21.5), (9.5, -17), (12.5, -10), (13, -6), (11.5, -1), (0, 15),
                         (-11.5, -1), (-13, -6), (-12.5, -10), (-9.5, -17), (-5, -21.5)])
        shape((leaf + [0, 5]) * 1.13 - [0, 5], 60)
        shape(leaf, 240)
        shape([(0, -21), (5.5, -17.5), (9.5, -10), (10, -5.5), (6.5, -5.5), (0, -14),
               (-6.5, -5.5), (-10, -5.5), (-9.5, -10), (-5.5, -17.5)], 95)
        shape([(0, -14), (6.4, -5.4), (0, 3.5), (-6.4, -5.4)], 135)
    elif label == 2:  # Statue of The Seven: a globe over an arrowhead
        for radius, gray in ((18, 70), (17, 250), (15, 125), (13, 205)):
            disc(0, -10, radius, gray)
        shape([(-13, 3), (-9, 3), (-5, 6), (5, 6), (9, 3), (13, 3), (0, 19)], 250)
        shape([(0, 4.5), (4.5, 11), (0, 17.5), (-4.5, 11)], 55)
    else:  # Domain: a dark diamond; what is in its middle differs
        for half, gray in ((24, 70), (21.5, 215), (17.5, 55)):
            shape([(0, -4 - half), (half, -4), (0, -4 + half), (-half, -4)], gray)
        disc(0, -4, 9.5, 0, counted=0)
    picture, counts = (cv2.resize(image, (SIZE, SIZE), interpolation=cv2.INTER_AREA) for image in (picture, counts))
    return picture.astype(np.float32), (counts > 127).astype(np.float32)


DRAWINGS = {label: draw(label) for label in FITS}


def find(screen, label, x, y, zoom):
    """(x, y, whether it is unlocked) of the middle of the icon, or None if it is not there.

    screen: at the size of a 1920x1080 one. x, y: where its coordinates are on it.
    zoom: map units covered by one pixel.
    """
    drawing, counts = DRAWINGS[label]
    reach = round(OFF[0] / zoom + OFF[1])
    side = SIZE + 2 * reach
    left, top = round(x) - PLACE[0] - reach, round(y) - PLACE[1] - reach
    around = screen[max(0, top):top + side, max(0, left):left + side]
    if around.shape[:2] != (side, side):  # at the edge of the screen
        return None
    gray = cv2.cvtColor(around, cv2.COLOR_BGR2GRAY).astype(np.float32)
    fit = cv2.matchTemplate(gray, drawing, cv2.TM_CCOEFF_NORMED, mask=counts)
    # A plain spot gives meaningless scores.
    mean, square = (cv2.matchTemplate(image, counts, cv2.TM_CCORR) / counts.sum() for image in (gray, gray * gray))
    fit[(square - mean ** 2 < PLAIN ** 2) | ~np.isfinite(fit) | (fit > 1.001)] = -1
    down, right = np.mgrid[-reach:reach + 1, -reach:reach + 1]
    fit -= 0.004 * np.hypot(down, right)  # the closer of two
    _, best, _, (column, row) = cv2.minMaxLoc(fit)
    if best < FITS[label]:
        return None
    column, row = column + PLACE[0] + MIDDLE[label][0], row + PLACE[1] + MIDDLE[label][1]
    middle = cv2.cvtColor(around[row - 3:row + 4, column - 3:column + 4], cv2.COLOR_BGR2HSV)
    return left + column, top + row, bool(np.median(middle[:, :, 1]) > UNLOCKED)
