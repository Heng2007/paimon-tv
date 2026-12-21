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
    "lock": "Up",       # locked = no border, clicks go to the game
    "hide": "\\",
    "fainter": "-",
    "stronger": "=",
}
REPEATABLE = {"fainter", "stronger"}  # keep firing while held down

DEFAULTS = {"opacity": 90, "rect": None}


def load_settings():
    try:
        return DEFAULTS | json.loads(SETTINGS.read_text("utf-8"))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(settings):
    DATA.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(settings), "utf-8")
