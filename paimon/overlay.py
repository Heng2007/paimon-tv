"""The overlay window: always on top, lockable, hideable, blurred glass.

It shows one of two views: the glass menu, or the round map. A video opened from
the glass plays in its own window, see video.py. It never becomes
the active window, because the game minimizes itself when it stops being that.
Mouse input comes through mouse.py instead.

It is an ordinary Windows window that sits above the game. It never opens,
reads, or injects into the game process.
"""
import functools
import json
import threading
import time

import webview

from . import config, hotkeys, strings, win32
from .blur import Blur
from .follow import Follower
from .guide import Guide
from .mouse import MouseCatcher
from .travel import Travel
from .video import VideoWindow, check_link


def one_at_a_time(method):
    """Hotkeys, clicks and the timer run on different threads. Without this, two
    at once could mix up the sizes of the glass and the map.
    """
    @functools.wraps(method)
    def wrapper(self, *args):
        with self.lock:
            return method(self, *args)
    return wrapper


class Overlay:
    def __init__(self):
        self.settings = config.load_settings()
        self.locked = self.hidden = self.closing = False
        self.hwnd = None
        self.lock = threading.RLock()
        self.drag_start = None
        self.restore_rect = None  # where to go back to; set only while maximized
        self.menu_rect = None  # where the glass goes back to; set only while the map is open
        self.mouse = None
        self.blur = None
        self.travel = None
        self.guide = Guide(self.settings)
        self.change_key = None  # see hotkeys.listen()
        self.key_lock = threading.Lock()  # held while a hotkey changes
        # Hotkey action -> what it does. The keys are in config.KEYS.
        self.actions = {
            "map": self.toggle_map,
            "lock": self.toggle_lock,
            "hide": self.toggle_hidden,
            "clearer": lambda: self.change_darkness(-10),
            "darker": lambda: self.change_darkness(10),
            "found": lambda: self.window.evaluate_js("void gotIt()"),
            "undo": lambda: self.window.evaluate_js("void takeBack()"),
            **{action: functools.partial(self.video_key, action) for action in config.VIDEO_KEYS},
        }
        self.window = webview.create_window(
            "Paimon TV", str(config.UI), width=760, height=480,
            min_size=(50, 50), on_top=True, transparent=True,
            frameless=True, easy_drag=False)
        # After the glass, which must be the first window.
        self.video = VideoWindow(self.settings, self.lock,
                                 lambda: win32.get_monitor(self.hwnd, with_taskbar=False))
        self.video.on_change = self.update_page
        self.follower = Follower(self.video, self.guide)
        self.video_message = ""  # under the video buttons, by its name in ui/strings.js
        self.window.expose(  # for ui/window.js
            self.start_drag, self.drag, self.minimize, self.toggle_maximized, self.close,
            self.open_map, self.close_map, self.set_cursor,
            self.prepare_map, self.map_file, self.locate, self.mark_found, self.undo_found,
            self.set_refresh, self.set_darkness, self.set_key, self.show_on_map, self.view, self.choices, self.places,
            self.switch_account, self.add_account, self.remove_account, self.rename_account,
            self.clipboard_name, self.counts, self.set_language,
            self.paste_video, self.play_last_video, self.close_video,
            self.toggle_follow, self.follow_video, self.toggle_travel, self.waypoint)
        self.window.events.shown += self.on_shown
        self.window.events.loaded += self.update_page
        self.window.events.closing += self.on_closing
        self.window.events.closed += self.video.destroy  # the app ends with its last window

    def on_shown(self):
        self.hwnd = self.window.native.Handle.ToInt64()
        self.clear_background()
        if self.settings["rect"]:
            win32.set_rect(self.hwnd, self.settings["rect"])
        win32.make_untouchable(self.hwnd)
        self.blur = Blur()
        self.mouse = MouseCatcher(self.window.native.browser.webview, win32.get_scale(self.hwnd))
        self.travel = Travel(self.guide, self.follower, self.travel_view)
        self.refresh()
        self.change_key = hotkeys.listen(config.KEYS | self.map_keys(), config.REPEATABLE,
                                         self.on_hotkey, self.settings["language"])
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
            self.restore_rect or self.menu_rect or win32.get_rect(self.hwnd) or self.settings["rect"])
        if self.video.showing:
            self.settings["video_rect"] = win32.get_rect(self.video.hwnd) or self.settings["video_rect"]
        config.save_settings(self.settings)
        self.closing = True
        if self.travel:
            self.travel.refresh()

    def on_hotkey(self, action):
        if self.hidden and action != "hide":
            return
        if action in config.MAP_KEYS and not self.menu_rect:
            return
        if self.menu_rect and action not in config.VIDEO_KEYS | {"hide", "map", *config.MAP_KEYS}:
            return  # the rest are for the glass
        self.actions[action]()

    @one_at_a_time
    def refresh(self):
        """Put the overlay on top, the mouse catcher exactly over it, the blur under it."""
        self.travel.refresh()
        if self.hidden:
            self.mouse.place(None, False)
            self.blur.place(None)
            self.video.refresh()
            return
        win32.raise_to_top(self.hwnd)
        rect = win32.get_rect(self.hwnd)  # None while minimized
        self.blur.place(None if self.menu_rect else rect, self.hwnd, rounded=not self.restore_rect)
        if self.locked and not self.menu_rect:
            rect = None
        self.mouse.place(rect, is_round=bool(self.menu_rect))
        self.video.refresh()

    def update_page(self):
        """Tell the page the settings, and whether it is locked or maximized."""
        self.window.evaluate_js(f"""
            document.documentElement.classList.toggle('locked', {str(self.locked).lower()});
            document.documentElement.classList.toggle('maximized', {str(bool(self.restore_rect)).lower()});
            showLanguage({json.dumps(self.settings["language"])});
            showRefresh({self.settings["refresh"]}, {list(config.REFRESH_CHOICES)});
            showDarkness({self.settings["tint"]}, {list(config.DARKNESS_CHOICES)});
            showAccount({json.dumps(self.account_summary())});
            showTravel({json.dumps(self.settings["travel"])});
            showKeys({json.dumps(self.map_keys())}, {json.dumps(config.KEY_CHOICES)});
            showVideo({json.dumps(self.video_summary())});""")

    def account_summary(self):
        """number: 2 for "Account 2", or what it would be without the user's own name."""
        accounts, index = self.settings["accounts"], self.settings["account"]
        name = accounts[index]["name"]
        number = config.account_number(name)
        return {"index": index, "name": name if number is None else None,
                "number": number or config.account_number(config.free_name(self.settings)),
                "longest": config.MAX_NAME, "count": len(accounts),
                "full": len(accounts) >= config.MAX_ACCOUNTS,
                "found": len(config.found(self.settings))}

    def video_summary(self):
        return {"open": self.video.showing, "last": self.settings["video_url"],
                "message": self.video_message, "follow": self.settings["follow"]}

    def stay_on_top(self):
        """Games can push themselves above us, so keep coming back."""
        while True:
            time.sleep(0.5)
            self.refresh()

    # -- called from the page (there is no title bar to do these) --
    @one_at_a_time
    def start_drag(self, edges):
        """edges: which sides to resize, e.g. "top left"; empty moves the window."""
        if self.menu_rect:
            return
        rect = win32.get_rect(self.hwnd)  # None if it was minimized just now
        self.drag_start = (edges.split(), win32.get_cursor(), rect) if rect else None

    @one_at_a_time
    def drag(self):
        if not self.drag_start:  # the map was opened during the drag, or it never started
            return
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
        self.refresh()

    @one_at_a_time
    def minimize(self):
        # Only the glass has this button. For a moment after the window turns round,
        # the page still shows the glass, and a click there could find it. Minimized
        # then, the glass came back the size of the map.
        if self.menu_rect:
            return
        win32.minimize(self.hwnd)
        self.refresh()

    @one_at_a_time
    def toggle_maximized(self):
        if self.menu_rect:
            return
        if self.restore_rect:
            rect, self.restore_rect = self.restore_rect, None
        else:
            self.restore_rect = win32.get_rect(self.hwnd)
            rect = win32.get_monitor(self.hwnd, with_taskbar=False)
        win32.set_rect(self.hwnd, rect)
        self.refresh()
        self.update_page()

    def set_cursor(self, name):
        self.mouse.set_cursor(name)

    @one_at_a_time
    def open_map(self):
        if self.menu_rect:
            return
        self.drag_start = None
        if win32.is_minimized(self.hwnd):
            win32.show(self.hwnd, True)
        left, top, right, bottom = win32.get_monitor(self.hwnd, with_taskbar=True)
        scale = (bottom - top) / 1080
        x, y, size = (round(n * scale) for n in config.MAP_CIRCLE)
        self.menu_rect = win32.get_rect(self.hwnd)
        self.blur.place(None)
        win32.set_rect(self.hwnd, [left + x - size // 2, top + y - size // 2,
                                   left + x - size // 2 + size, top + y - size // 2 + size])
        time.sleep(0.05)  # let the glass leave the screen before the minimap is captured
        self.window.evaluate_js(f"showMap({size})")
        self.mouse.set_cursor("")
        self.refresh()

    @one_at_a_time
    def close_map(self):
        """Back to the glass, unlocked."""
        rect, self.menu_rect = self.menu_rect, None
        if not rect:
            return
        self.locked = False
        self.video.set_locked(False)
        if win32.is_minimized(self.hwnd):  # it would come back the size of the map
            win32.show(self.hwnd, True)
        win32.set_rect(self.hwnd, rect)
        self.window.evaluate_js("showMenu()")
        self.refresh()
        self.update_page()

    def prepare_map(self):
        """Returns once the map is ready. The page shows the progress meanwhile."""
        return self.guide.prepare(
            lambda percent: self.window.evaluate_js(f"showProgress({percent})"))

    def map_file(self, name):
        return self.guide.map_file(name)

    def locate(self, automatic):
        if automatic and (self.hidden or not self.menu_rect):
            return {"unchanged": True}  # nobody is looking at the map
        return self.guide.locate(win32.get_monitor(self.hwnd, with_taskbar=True), self.our_windows(), automatic)

    def our_windows(self):
        """The rects of those that hide a part of the game."""
        windows = [self.hwnd]
        if self.video.showing and not self.video.hidden:
            windows.append(self.video.hwnd)
        return [rect for rect in map(win32.get_rect, windows) if rect]

    # -- the waypoint to teleport to --
    def travel_view(self):
        """For travel.py: the monitor and our windows, or None while nobody wants the ring."""
        if self.closing or self.hidden or not self.menu_rect or not self.settings["travel"]:
            return None
        return win32.get_monitor(self.hwnd, with_taskbar=True), self.our_windows()

    def waypoint(self):
        """For the round map: the one to teleport to, or None, and the ids of those that can't be used."""
        return {"nearest": self.travel.nearest(), "closed": list(self.travel.closed())}

    @one_at_a_time
    def toggle_travel(self):
        self.settings["travel"] = not self.settings["travel"]
        config.save_settings(self.settings)
        self.travel.refresh()
        self.update_page()

    @one_at_a_time
    def set_refresh(self, seconds):
        if seconds in config.REFRESH_CHOICES:
            self.settings["refresh"] = seconds
            config.save_settings(self.settings)
            self.update_page()

    @one_at_a_time
    def set_darkness(self, percent):
        if percent in config.DARKNESS_CHOICES:
            self.settings["tint"] = percent
            config.save_settings(self.settings)
            self.update_page()

    def map_keys(self):
        """The hotkeys that the user can change: action -> key."""
        return {action: self.settings[f"{action}_key"] for action in config.MAP_KEYS}

    def set_key(self, action, key):
        """Returns False if that key can't be had, such as when another app uses it."""
        if action not in config.MAP_KEYS or key not in list(config.KEY_CHOICES):
            return False
        # Not with the overlay's lock: the hotkeys' own thread may be waiting for that.
        with self.key_lock:
            keys = self.map_keys()
            if key != keys[action] and (key in keys.values() or not self.change_key(action, key)):
                return False
            with self.lock:
                self.settings[f"{action}_key"] = key
                config.save_settings(self.settings)
        self.update_page()
        return True

    @one_at_a_time
    def set_language(self, language):
        """Changes the page at once, also with the map open."""
        if language in strings.LANGUAGES:
            self.settings["language"] = language
            config.save_settings(self.settings)
            self.update_page()

    @one_at_a_time
    def show_on_map(self, kind, label=None):
        """label: which one, for kinds where one is picked, such as Cor Lapis."""
        self.guide.choose(kind, label)
        config.save_settings(self.settings)
        self.open_map()

    def choices(self, kind):
        """May take long the first time, like prepare_map()."""
        return self.guide.choices(
            kind, lambda percent: self.window.evaluate_js(f"showProgress({percent})"))

    def view(self):
        return self.guide.view()

    def places(self):
        return self.guide.places()

    @one_at_a_time
    def mark_found(self, number):
        result = self.guide.mark_found(number)
        config.save_settings(self.settings)
        return result

    @one_at_a_time
    def undo_found(self):
        result = self.guide.undo_found()
        config.save_settings(self.settings)
        return result

    # -- accounts: each game account has its own "got it" list --
    @one_at_a_time
    def switch_account(self, step):
        count = len(self.settings["accounts"])
        self.use_account((self.settings["account"] + step) % count)

    @one_at_a_time
    def add_account(self):
        if len(self.settings["accounts"]) >= config.MAX_ACCOUNTS:
            return
        self.settings["accounts"].append({"name": config.free_name(self.settings), "found": []})
        self.use_account(len(self.settings["accounts"]) - 1)

    @one_at_a_time
    def remove_account(self, index):
        """The page asks twice. The last account stays, so there is always one."""
        accounts = self.settings["accounts"]
        if len(accounts) > 1 and index == self.settings["account"]:
            del accounts[index]
            self.use_account(min(index, len(accounts) - 1))

    @one_at_a_time
    def rename_account(self, index, name):
        """An empty name gives the account a number again."""
        if index != self.settings["account"]:
            return
        account = self.settings["accounts"][index]
        name = config.clean_name(name)
        if name or config.account_number(account["name"]) is None:
            account["name"] = name or config.free_name(self.settings)
        config.save_settings(self.settings)
        self.update_page()

    @one_at_a_time
    def clipboard_name(self):
        """For names that the drawn keys can't write, such as Chinese ones."""
        return config.clean_name(win32.get_clipboard_text())

    def counts(self):
        """May take long the first time, like prepare_map()."""
        return self.guide.counts(
            lambda percent: self.window.evaluate_js(f"showProgress({percent})"))

    def use_account(self, index):
        self.settings["account"] = index
        self.guide.switch_account()
        self.travel.forget()
        config.save_settings(self.settings)
        self.update_page()

    # -- the video window --
    @one_at_a_time
    def paste_video(self):
        """Open the link on the clipboard. The overlay can't take typing."""
        url, problem = check_link(win32.get_clipboard_text())
        self.open_video(url, problem)

    @one_at_a_time
    def play_last_video(self):
        self.open_video(self.settings["video_url"], None if self.settings["video_url"] else "noLastVideo")

    def open_video(self, url, problem):
        if url:
            try:
                self.follower.looked = 0  # what it knows is of the video before
                self.video.open(url)
                problem = ""
            except Exception as error:  # e.g. WebView2 could not make the window
                print("video window:", repr(error))
                problem = "videoFailed"
        self.video_message = problem
        self.update_page()

    @one_at_a_time
    def close_video(self):
        self.video.close()
        self.video_message = ""
        self.update_page()

    @one_at_a_time
    def toggle_follow(self):
        self.settings["follow"] = not self.settings["follow"]
        config.save_settings(self.settings)
        self.update_page()

    def follow_video(self):
        """For the round map: where the video's character is, see follow.py. It can
        take seconds, so it must not hold the lock.
        """
        if self.hidden or not self.menu_rect:
            return {"unchanged": True}  # nobody is looking at the map
        if not self.follower.is_on():
            return {"video": None}
        return self.follower.follow()

    @one_at_a_time
    def video_key(self, action):
        self.video.do(action)

    def close(self):
        if not self.menu_rect:  # see minimize()
            self.window.destroy()

    # -- hotkey actions --
    @one_at_a_time
    def toggle_map(self):
        if self.menu_rect:
            self.close_map()
        else:
            self.open_map()

    @one_at_a_time
    def toggle_lock(self):
        self.locked = not self.locked
        self.video.set_locked(self.locked)
        self.refresh()
        self.update_page()

    @one_at_a_time
    def toggle_hidden(self):
        # Minimized counts as hidden, so the key brings it back.
        self.hidden = not (self.hidden or win32.is_minimized(self.hwnd))
        win32.show(self.hwnd, not self.hidden)
        self.video.set_hidden(self.hidden)
        self.refresh()

    @one_at_a_time
    def change_darkness(self, step):
        self.settings["tint"] = min(100, max(0, self.settings["tint"] + step))
        self.update_page()
