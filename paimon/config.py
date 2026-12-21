"""Hotkeys, file locations, and the settings remembered between runs."""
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
DEFAULTS = {"darkness": 90, "rect": None}  # darkness of the glass in %


def load_settings():
    try:
        saved = json.loads(SETTINGS.read_text("utf-8"))
        return {name: saved.get(name, default) for name, default in DEFAULTS.items()}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings), "utf-8")
