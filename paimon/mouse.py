"""An invisible window over the overlay that catches the mouse.

Clicking a web page makes its window active, and the game minimizes itself when
it stops being the active window. So the overlay lets all clicks through, and
this window, which never becomes active, catches them and passes them to the page.
"""
import ctypes
import json
import threading
from ctypes import wintypes

from . import win32

CURSORS = {"": 32512, "nwse-resize": 32642, "nesw-resize": 32643,
           "ew-resize": 32644, "ns-resize": 32645}


class MouseCatcher:
    def __init__(self, webview2, dpi_scale):
        self.webview2 = webview2  # the WinForms WebView2 control
        self.dpi_scale = dpi_scale
        self.cursor = CURSORS[""]
        self.shape = None
        self.pressed = self.inside = False
        self.last_move = None
        self.proc = win32.WNDPROC(self.on_message)  # kept, or Python would free it
        self.hwnd = None
        ready = threading.Event()
        threading.Thread(target=self.run, args=(ready,), daemon=True).start()
        ready.wait()

    def run(self, ready):
        # A window gets its messages on the thread that created it.
        self.hwnd = win32.create_catcher_window(self.proc)
        ready.set()
        win32.message_loop()

    def place(self, rect, is_round):
        """Cover rect, or catch nothing if rect is None."""
        if rect is None:
            win32.show(self.hwnd, False)
            return
        shape = rect[2] - rect[0], rect[3] - rect[1], is_round
        if shape != self.shape:
            self.shape = shape
            win32.set_shape(self.hwnd, *shape)
        win32.set_rect(self.hwnd, rect)
        win32.show(self.hwnd, True)
        win32.raise_to_top(self.hwnd)

    def set_cursor(self, name):
        self.cursor = CURSORS.get(name, CURSORS[""])

    def on_message(self, hwnd, message, wparam, lparam):
        x, y = ctypes.c_short(lparam).value, ctypes.c_short(lparam >> 16).value
        if message == win32.WM_MOUSEACTIVATE:
            return win32.MA_NOACTIVATE
        if message == win32.WM_SETCURSOR:
            win32.set_cursor(self.cursor)
            return 1
        if message == win32.WM_MOUSEMOVE:
            if not self.inside:
                self.set_inside(True)
                win32.notify_on_leave(hwnd)
            self.send("mouseMoved", x, y)
        elif message == win32.WM_MOUSELEAVE:
            self.set_inside(False)
            self.send("mouseMoved", 0, 0)  # the corner has nothing to hover
        elif message in (win32.WM_LBUTTONDOWN, win32.WM_LBUTTONDBLCLK):
            self.pressed = True
            win32.user32.SetCapture(hwnd)  # keep getting moves outside the window
            self.send("mousePressed", x, y, clickCount=1)
        elif message == win32.WM_LBUTTONUP:
            self.pressed = False
            win32.user32.ReleaseCapture()
            self.send("mouseReleased", x, y, clickCount=1)
        elif message == win32.WM_MOUSEWHEEL:
            left, top = win32.get_rect(hwnd)[:2]  # the wheel reports screen positions
            self.send("mouseWheel", x - left, y - top, deltaX=0,
                      deltaY=-ctypes.c_short(wparam >> 16).value)
        else:
            return win32.user32.DefWindowProcW(hwnd, message, wparam, lparam)
        return 0

    def set_inside(self, inside):
        """Mark the page with a class. Its own :hover misses moves that go straight
        to the embedded map, which runs in another process.
        """
        from System import Action
        self.inside = inside
        script = f"document.documentElement.classList.toggle('mouse-inside', {str(inside).lower()})"
        try:
            self.webview2.BeginInvoke(Action(lambda: self.webview2.ExecuteScriptAsync(script)))
        except Exception:  # the overlay is closing
            pass

    def send(self, kind, x, y, **extra):
        """Give the page a mouse event, without the page's window being touched."""
        from System import Action
        event = {"type": kind, "x": x / self.dpi_scale, "y": y / self.dpi_scale,
                 "button": "left" if self.pressed or kind == "mouseReleased" else "none",
                 "buttons": int(self.pressed), **extra}

        def call():
            core = self.webview2.CoreWebView2
            moving = kind == "mouseMoved" and self.inside
            if not core or (moving and self.last_move and not self.last_move.IsCompleted):
                return  # the page is behind; a newer position will follow
            task = core.CallDevToolsProtocolMethodAsync(
                "Input.dispatchMouseEvent", json.dumps(event))
            if moving:
                self.last_move = task
        try:
            self.webview2.BeginInvoke(Action(call))
        except Exception:  # the overlay is closing
            pass
