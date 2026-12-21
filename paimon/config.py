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
    "lock": "Up",       # locked = clicks go to the game
    "hide": "\\",
    "clearer": "-",     # less white tint in the glass
    "whiter": "=",
}
REPEATABLE = {"clearer", "whiter"}  # keep firing while held down

MIN_SIZE = (240, 135)
DEFAULTS = {"tint": 10, "rect": None}  # tint: % white in the glass


def load_settings():
    try:
        saved = json.loads(SETTINGS.read_text("utf-8"))
        return {name: saved.get(name, default) for name, default in DEFAULTS.items()}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings), "utf-8")
