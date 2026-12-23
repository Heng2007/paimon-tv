"""An invisible window over the overlay that catches the mouse.

Clicking a web page makes its window active, and the game minimizes itself when
it stops being the active window. So the overlay lets all clicks through, and
this window, which never becomes active, catches them and passes them to the page.

A window with no page of its own to move it (the video window) can give a frame:
the catcher then asks it which spots it handles itself, such as the edges.
"""
import ctypes
import json
import threading
from ctypes import wintypes

from . import win32

CURSORS = {"": 32512, "nwse-resize": 32642, "nesw-resize": 32643,
           "ew-resize": 32644, "ns-resize": 32645, "move": 32646, "pointer": 32649}
# A frame's spots (see frame.spot) -> cursor
SPOT_CURSORS = {"top": "ns-resize", "bottom": "ns-resize", "left": "ew-resize", "right": "ew-resize",
                "top left": "nwse-resize", "bottom right": "nwse-resize",
                "top right": "nesw-resize", "bottom left": "nesw-resize",
                "move": "move", "close": "pointer"}


class MouseCatcher:
    def __init__(self, webview2, dpi_scale, class_name="PaimonTVMouse", frame=None):
        """frame, if given, has spot(x, y) -> a SPOT_CURSORS name or None (for the
        page), grab(spot), drag(spot) and let_go(spot). It is called on this
        catcher's own thread, so it must not wait for anything that waits for us.
        """
        self.webview2 = webview2  # the WinForms WebView2 control
        self.dpi_scale = dpi_scale
        self.class_name = class_name
        self.frame = frame
        self.grabbed = None  # the frame's spot being dragged
        self.cursor = CURSORS[""]
        self.shape = None
        self.pressed = self.inside = False
        self.position = 0, 0
        self.last_move = None
        self.proc = win32.WNDPROC(self.on_message)  # kept, or Python would free it
        self.hwnd = None
        ready = threading.Event()
        threading.Thread(target=self.run, args=(ready,), daemon=True).start()
        ready.wait()

    def run(self, ready):
        # A window gets its messages on the thread that created it.
        self.hwnd = win32.create_catcher_window(self.proc, self.class_name)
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
        if self.frame and self.on_frame(hwnd, message, wparam, x, y):
            return 0
        if message == win32.WM_MOUSEMOVE:
            if self.pressed and not wparam & win32.MK_LBUTTON:
                self.release()  # it was let go while the game had the mouse
            self.position = x, y
            if not self.inside:
                self.inside = True
                win32.notify_on_leave(hwnd)
            self.send("mouseMoved", x, y)
        elif message == win32.WM_MOUSELEAVE:
            self.release()
            self.inside = False
            self.send("mouseMoved", 0, 0)  # the corner has nothing to hover
        elif message in (win32.WM_LBUTTONDOWN, win32.WM_LBUTTONDBLCLK):
            self.pressed = True
            self.position = x, y
            # On the glass, keep dragging outside the window. On the map, stop there:
            # letting go of Alt makes the game pull the cursor away, and it may
            # then get the button release instead of us.
            if not self.shape[2]:
                win32.user32.SetCapture(hwnd)
            self.send("mousePressed", x, y, clickCount=1)
        elif message == win32.WM_LBUTTONUP:
            self.position = x, y
            self.release()
        elif message == win32.WM_CAPTURECHANGED or message == win32.WM_SHOWWINDOW and not wparam:
            self.release()  # the second: locked or hidden during a drag
        elif message == win32.WM_MOUSEWHEEL:
            left, top = win32.get_rect(hwnd)[:2]  # the wheel reports screen positions
            self.send("mouseWheel", x - left, y - top, deltaX=0,
                      deltaY=-ctypes.c_short(wparam >> 16).value)
        else:
            return win32.user32.DefWindowProcW(hwnd, message, wparam, lparam)
        return 0

    def on_frame(self, hwnd, message, wparam, x, y):
        """True if the frame handled it, so the page must not get it."""
        if message == win32.WM_MOUSEMOVE:
            if self.grabbed and not wparam & win32.MK_LBUTTON:
                self.let_go()  # let go while the game had the mouse
            if self.grabbed:
                self.frame.drag(self.grabbed)
                return True
            spot = self.frame.spot(x, y)
            self.cursor = CURSORS[SPOT_CURSORS.get(spot, "")]
            return False  # the page still sees the mouse pass, e.g. to show its bar
        if message in (win32.WM_LBUTTONDOWN, win32.WM_LBUTTONDBLCLK):
            spot = self.frame.spot(x, y)
            if spot:
                self.grabbed = spot
                win32.user32.SetCapture(hwnd)  # keep dragging outside the window
                self.frame.grab(spot)
            return bool(spot)
        if message in (win32.WM_LBUTTONUP, win32.WM_CAPTURECHANGED) and self.grabbed:
            self.let_go()
            return True
        return False

    def let_go(self):
        spot, self.grabbed = self.grabbed, None
        win32.user32.ReleaseCapture()  # its WM_CAPTURECHANGED finds nothing grabbed
        self.frame.let_go(spot)

    def release(self):
        """End a press or drag, if there is one."""
        if self.pressed:
            self.pressed = False
            # Kept after a lost release, it would end the next press at once.
            win32.user32.ReleaseCapture()
            self.send("mouseReleased", *self.position, clickCount=1)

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
