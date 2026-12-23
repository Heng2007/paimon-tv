"""The blur behind the glass, like the one behind the game's own menus.

Windows does the blurring, live, in an empty window right under the glass. It is
a window of its own because the glass turns into the round map, which must not
have a blurred square around it. The mouse goes through, and it never becomes active.
"""
import threading

from . import win32


class Blur:
    def __init__(self):
        self.proc = win32.WNDPROC(win32.user32.DefWindowProcW)  # kept, or Python would free it
        self.hwnd = None
        self.rounded = None
        ready = threading.Event()
        threading.Thread(target=self.run, args=(ready,), daemon=True).start()
        ready.wait()

    def run(self, ready):
        # A window gets its messages on the thread that created it.
        self.hwnd = win32.create_blur_window(self.proc, "PaimonTVBlur")
        ready.set()
        win32.message_loop()

    def place(self, rect, glass=None, rounded=True):
        """Cover rect, right under the window glass. No blur if rect is None.
        rounded: its corners, as those of the page in ui/style.css.
        """
        if rect is None:
            win32.show(self.hwnd, False)
            return
        if rounded != self.rounded:
            self.rounded = rounded
            win32.round_corners(self.hwnd, rounded)
        win32.place_under(self.hwnd, glass, rect)
        win32.show(self.hwnd, True)
