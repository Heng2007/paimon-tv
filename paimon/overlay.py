"""The overlay window: always on top, lockable, hideable, dark glass.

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
        self.restore_rect = None  # where to go back to; set only while maximized
        self.game = None  # window to give focus back to
        # Hotkey action -> what it does. The keys are in config.KEYS.
        self.actions = {
            "lock": self.toggle_lock,
            "hide": self.toggle_hidden,
            "clearer": lambda: self.change_darkness(-10),
            "darker": lambda: self.change_darkness(10),
        }
        self.window = webview.create_window(
            "Paimon TV", str(config.UI), width=760, height=480,
            min_size=config.MIN_SIZE, on_top=True, transparent=True,
            frameless=True, easy_drag=False)
        self.window.expose(  # for ui/window.js
            self.start_drag, self.drag, self.minimize, self.toggle_maximized, self.close)
        self.window.events.shown += self.on_shown
        self.window.events.loaded += self.update_page
        self.window.events.closing += self.on_closing

    def on_shown(self):
        self.hwnd = self.window.native.Handle.ToInt64()
        self.clear_background()
        if self.settings["rect"]:
            win32.set_rect(self.hwnd, self.settings["rect"])
        self.apply_style()
        hotkeys.listen(config.KEYS, config.REPEATABLE, self.on_hotkey)
        threading.Thread(target=self.stay_on_top, daemon=True).start()

    def clear_background(self):
        """Black paints as fully transparent once the window is glass."""
        from System import Action
        from System.Drawing import Color
        form = self.window.native

        def paint_black():
            form.BackColor = Color.Black
        form.Invoke(Action(paint_black))
        win32.make_glass(self.hwnd)

    def on_closing(self):
        self.settings["rect"] = (
            self.restore_rect or win32.get_rect(self.hwnd) or self.settings["rect"])
        config.save_settings(self.settings)

    def on_hotkey(self, action):
        if action == "hide" or not self.hidden:
            self.actions[action]()

    def apply_style(self):
        win32.set_click_through(self.hwnd, self.locked)
        win32.raise_to_top(self.hwnd)

    def update_page(self):
        """Tell the page how dark to be, and whether it is locked or maximized."""
        self.window.evaluate_js(f"""
            document.documentElement.style.setProperty('--darkness', '{self.settings["darkness"]}%');
            document.documentElement.classList.toggle('locked', {str(self.locked).lower()});
            document.documentElement.classList.toggle('maximized', {str(bool(self.restore_rect)).lower()});""")

    def stay_on_top(self):
        """Games can push themselves above us, so keep coming back."""
        while True:
            time.sleep(2)
            if not self.hidden:
                win32.raise_to_top(self.hwnd)

    def focus_game(self):
        if self.game and win32.get_foreground() == self.hwnd:
            win32.set_foreground(self.game)

    # -- called from the page (there is no title bar to do these) --
    def start_drag(self, edges):
        """edges: which sides to resize, e.g. "top left"; empty moves the window."""
        self.drag_start = edges.split(), win32.get_cursor(), win32.get_rect(self.hwnd)

    def drag(self):
        edges, (x0, y0), (left, top, right, bottom) = self.drag_start
        x, y = win32.get_cursor()
        dx, dy = x - x0, y - y0
        min_width, min_height = config.MIN_SIZE
        if not edges:
            left, right, top, bottom = left + dx, right + dx, top + dy, bottom + dy
        if "left" in edges:
            left = min(left + dx, right - min_width)
        if "right" in edges:
            right = max(right + dx, left + min_width)
        if "top" in edges:
            top = min(top + dy, bottom - min_height)
        if "bottom" in edges:
            bottom = max(bottom + dy, top + min_height)
        win32.set_rect(self.hwnd, [left, top, right, bottom])

    def minimize(self):
        self.focus_game()
        win32.minimize(self.hwnd)

    def toggle_maximized(self):
        if self.restore_rect:
            rect, self.restore_rect = self.restore_rect, None
        else:
            self.restore_rect = win32.get_rect(self.hwnd)
            rect = win32.get_work_area(self.hwnd)
        win32.set_rect(self.hwnd, rect)
        self.update_page()

    def close(self):
        self.window.destroy()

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
        self.update_page()

    def toggle_hidden(self):
        # Minimized counts as hidden, so the key brings it back.
        self.hidden = not (self.hidden or win32.is_minimized(self.hwnd))
        if self.hidden:
            self.focus_game()
        win32.show(self.hwnd, not self.hidden)
        if not self.hidden:
            self.apply_style()

    def change_darkness(self, step):
        self.settings["darkness"] = min(100, max(0, self.settings["darkness"] + step))
        self.update_page()
