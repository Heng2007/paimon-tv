"""Global hotkeys through RegisterHotKey (not a keyboard hook)."""
import ctypes
import threading
import traceback
from ctypes import wintypes

from . import strings, win32


def listen(keys, repeatable, on_action, language="en"):
    """Call on_action(name) whenever Alt + that action's key is pressed."""
    threading.Thread(target=_loop, args=(keys, repeatable, on_action, language), daemon=True).start()


def _loop(keys, repeatable, on_action, language="en"):
    # Windows delivers hotkeys to the thread that registered them.
    actions = list(keys)
    taken = []
    for i, action in enumerate(actions):
        mods = win32.MOD_ALT | (0 if action in repeatable else win32.MOD_NOREPEAT)
        if not win32.user32.RegisterHotKey(None, i, mods, win32.VK[keys[action]]):
            taken.append((keys[action], action))
    if taken:
        text = strings.taken_hotkeys(language, taken)
        threading.Thread(target=win32.message_box, args=(text,), daemon=True).start()

    msg = wintypes.MSG()
    while win32.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == win32.WM_HOTKEY:
            try:
                on_action(actions[msg.wParam])
            except Exception:  # one bad key press must not kill the hotkeys
                traceback.print_exc()
