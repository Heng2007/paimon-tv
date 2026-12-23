"""Hotkeys, file locations, and the settings remembered between runs."""
import copy
import json
import os
import re
from pathlib import Path

from . import strings, win32

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "ui" / "index.html"
DATA = Path(os.environ.get("OVERLAY_DATA", Path.home() / ".video-overlay"))
SETTINGS = DATA / "settings.json"

# action: key. Every key is pressed with Alt. Names come from win32.VK.
KEYS = {
    "map": "`",         # open the map / back to the glass
    "lock": "Up",       # locked = clicks go to the game
    "hide": "\\",
    "clearer": "-",
    "darker": "=",
    # The video window (paimon/video.py). These work while the map is open too.
    "play": "Down",     # play / pause
    "back": "Left",     # 5 s back
    "forward": "Right",  # 5 s forward
    "quieter": "[",
    "louder": "]",
    "fill": "'",        # the video fills its window / back to the page
}
REPEATABLE = {"clearer", "darker", "back", "forward", "quieter", "louder"}  # keep firing while held down
VIDEO_KEYS = {"play", "back", "forward", "quieter", "louder", "fill"}

MIN_SIZE = (240, 135)
# Round map, just under the game's minimap: center x, center y, diameter.
# Measured on a 1920x1080 screen, scaled to the real screen height.
MAP_CIRCLE = (165, 390, 230)
REFRESH_CHOICES = (0.5, 1, 2, 5)  # seconds; the stops of the slider in Settings
DARKNESS_CHOICES = tuple(range(0, 101, 10))  # %; Alt+- and Alt+= take the same steps
VIDEO_SIZE = (640, 400)  # the video window's first size, before the user changes it
# tint: darkness of the glass in %, over the blur. Before the blur it was "darkness", which
# had to be nearly solid; those old values are dropped. showing: what the round map points to, see markers.py.
# only: kind -> the one label picked, such as {"specialties": 40} for Cor Lapis.
# refresh: seconds between automatic refreshes of the round map.
# accounts: one per game account, each with the ids of the oculi, chests, ... it has
# taken. account: which one is in use. Names are numbers, since the overlay can't type;
# they are saved as "Account 2" and so on, and the page shows them in its language.
# language: "en" or "zh", see strings.py. None until chosen: then it follows Windows.
# video_url and video_rect: the last video link, and where its window was.
# follow: show the video's character on the round map.
DEFAULTS = {"tint": 30, "rect": None, "refresh": 2, "showing": "oculi", "only": {},
            "accounts": [{"name": "Account 1", "found": []}], "account": 0, "language": None,
            "video_url": None, "video_rect": None, "follow": True}
MAX_ACCOUNTS = 10


def load_settings():
    try:
        saved = json.loads(SETTINGS.read_text("utf-8"))
    except (OSError, ValueError):
        saved = {}
    if "found" in saved and "accounts" not in saved:  # before accounts, one list per PC
        saved["accounts"] = [{"name": "Account 1", "found": saved["found"]}]
    settings = copy.deepcopy(DEFAULTS) | saved
    settings = {name: settings[name] for name in DEFAULTS}
    if not settings["accounts"]:
        settings["accounts"] = copy.deepcopy(DEFAULTS["accounts"])
    if not 0 <= settings["account"] < len(settings["accounts"]):
        settings["account"] = 0
    if not isinstance(settings["only"], dict):
        settings["only"] = {}
    if settings["language"] not in strings.LANGUAGES:  # first run
        settings["language"] = "zh" if win32.windows_is_chinese() else "en"
    return settings


def account_number(settings, index):
    """The number in an account's name, which the page shows in its own language."""
    digits = re.search(r"\d+", settings["accounts"][index]["name"])
    return int(digits.group()) if digits else index + 1


def found(settings):
    """The ids taken on the account in use."""
    return settings["accounts"][settings["account"]]["found"]


def save_settings(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings), "utf-8")
