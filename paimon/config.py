"""Hotkeys, file locations, and the settings remembered between runs."""
import copy
import json
import os
from pathlib import Path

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
}
REPEATABLE = {"clearer", "darker"}  # keep firing while held down

MIN_SIZE = (240, 135)
# Round map, just under the game's minimap: center x, center y, diameter.
# Measured on a 1920x1080 screen, scaled to the real screen height.
MAP_CIRCLE = (165, 390, 230)
REFRESH_CHOICES = (0.5, 1, 2, 5)  # seconds; the buttons are in ui/index.html
# darkness: of the glass in %. found: ids of the oculi, chests, ... already taken.
# showing: what the round map points to, see markers.py.
# refresh: seconds between automatic refreshes of the round map.
DEFAULTS = {"darkness": 90, "rect": None, "found": [], "refresh": 2, "showing": "oculi"}


def load_settings():
    try:
        saved = copy.deepcopy(DEFAULTS) | json.loads(SETTINGS.read_text("utf-8"))
        return {name: saved[name] for name in DEFAULTS}
    except (OSError, ValueError):
        return copy.deepcopy(DEFAULTS)


def save_settings(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings), "utf-8")
