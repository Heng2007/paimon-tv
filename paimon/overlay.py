"""The overlay window: always on top, lockable, hideable, see-through.

It is an ordinary Windows window that sits above the game. It never opens,
reads, or injects into the game process.
"""
import threading
import time

import webview

from . import config, hotkeys, win32


class Overlay:
    def __init__(self):
        self.settings = config.load_settings()
        self.locked = self.hidden = False
        self.hwnd = None
        self.game = None  # window to give focus back to
        # Hotkey action -> what it does. The keys are in config.KEYS.
        self.actions = {
            "lock": self.toggle_lock,
            "hide": self.toggle_hidden,
            "fainter": lambda: self.change_opacity(-10),
            "stronger": lambda: self.change_opacity(10),
        }
        self.window = webview.create_window(
            "Paimon TV", str(config.UI), width=760, height=480,
            min_size=(240, 135), on_top=True, background_color="#16181d")
        self.window.events.shown += self.on_shown
        self.window.events.closing += self.on_closing

    def on_shown(self):
        self.hwnd = self.window.native.Handle.ToInt64()
        if self.settings["rect"]:
            win32.set_rect(self.hwnd, self.settings["rect"])
        self.apply_style()
        hotkeys.listen(config.KEYS, config.REPEATABLE, self.on_hotkey)
        threading.Thread(target=self.stay_on_top, daemon=True).start()

    def on_closing(self):
        self.settings["rect"] = win32.get_rect(self.hwnd) or self.settings["rect"]
        config.save_settings(self.settings)

    def on_hotkey(self, action):
        if action == "hide" or not self.hidden:
            self.actions[action]()

    def apply_style(self):
        win32.set_click_through(self.hwnd, self.locked)
        win32.set_opacity(self.hwnd, self.settings["opacity"])
        win32.raise_to_top(self.hwnd)

    def stay_on_top(self):
        """Games can push themselves above us, so keep coming back."""
        while True:
            time.sleep(2)
            if not self.hidden:
                win32.raise_to_top(self.hwnd)

    def focus_game(self):
        if self.game and win32.get_foreground() == self.hwnd:
            win32.set_foreground(self.game)

    # -- hotkey actions --
    def toggle_lock(self):
        self.locked = not self.locked
        if self.locked:
            self.focus_game()
            self.apply_style()
        else:
            front = win32.get_foreground()
            if front != self.hwnd:
                self.game = front
            self.apply_style()
            win32.set_foreground(self.hwnd)  # also frees the mouse from the game

    def toggle_hidden(self):
        self.hidden = not self.hidden
        if self.hidden:
            self.focus_game()
        win32.show(self.hwnd, not self.hidden)
        if not self.hidden:
            self.apply_style()

    def change_opacity(self, step):
        self.settings["opacity"] = min(100, max(20, self.settings["opacity"] + step))
        win32.set_opacity(self.hwnd, self.settings["opacity"])
