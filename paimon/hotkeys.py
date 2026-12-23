"""Global hotkeys through RegisterHotKey (not a keyboard hook)."""
import ctypes
import queue
import threading
import traceback
from ctypes import wintypes

from . import strings, win32


def listen(keys, repeatable, on_action, language="en"):
    """Call on_action(name) whenever Alt + that action's key is pressed.

    Returns change(action, key), which gives an action another key, or returns False if
    another app has that one. It waits for an on_action() that is still running.
    """
    changes = queue.Queue()
    thread = threading.Thread(target=_loop, args=(keys, repeatable, on_action, language, changes), daemon=True)
    thread.start()

    def change(action, key):
        reply = queue.Queue()
        changes.put((action, key, reply))
        win32.user32.PostThreadMessageW(thread.native_id, win32.WM_APP, 0, 0)
        return reply.get()
    return change


def _loop(keys, repeatable, on_action, language, changes):
    # Windows delivers hotkeys to the thread that registered them, and only it can change them.
    keys = dict(keys)
    actions = list(keys)

    def register(action, key):
        mods = win32.MOD_ALT | (0 if action in repeatable else win32.MOD_NOREPEAT)
        return win32.user32.RegisterHotKey(None, actions.index(action), mods, win32.VK[key])

    def change(action, key):
        win32.user32.UnregisterHotKey(None, actions.index(action))
        if register(action, key):
            keys[action] = key
            return True
        register(action, keys[action])
        return False

    taken = [(key, action) for action, key in keys.items() if not register(action, key)]
    if taken:
        text = strings.taken_hotkeys(language, taken)
        threading.Thread(target=win32.message_box, args=(text,), daemon=True).start()

    msg = wintypes.MSG()
    while win32.user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == win32.WM_APP:
            action, key, reply = changes.get()
            reply.put(change(action, key))
        elif msg.message == win32.WM_HOTKEY:
            try:
                on_action(actions[msg.wParam])
            except Exception:  # one bad key press must not kill the hotkeys
                traceback.print_exc()
