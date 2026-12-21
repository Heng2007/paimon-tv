"""Paimon TV: always-on-top video overlay, controlled by global hotkeys.

It is an ordinary Windows window that sits above the game. It never opens,
reads, or injects into the game process, and it uses RegisterHotKey rather
than a keyboard hook.
"""
import ctypes
import json
import os
import threading
import time
from ctypes import wintypes
from pathlib import Path

import webview

DATA = Path(os.environ.get("OVERLAY_DATA", Path.home() / ".video-overlay"))
SETTINGS = DATA / "settings.json"

# ---- Hotkeys: change the key names here. Every one is pressed with Alt. ----
KEYS = {
    "lock": "Up",
    "play": "Down",
    "back": "Left",
    "forward": "Right",
    "hide": "\\",
    "fill": "'",
    "fainter": "-",
    "stronger": "=",
    "quieter": "[",
    "louder": "]",
    "home": "Home",
}
LABELS = {
    "lock": "Lock / unlock (locked = clicks go to the game)",
    "play": "Play / pause",
    "back": "Back 5 seconds",
    "forward": "Forward 5 seconds",
    "hide": "Hide / show (pauses while hidden)",
    "fill": "Video fills the overlay / back to page",
    "fainter": "More see-through",
    "stronger": "More solid",
    "quieter": "Video quieter",
    "louder": "Video louder",
    "home": "Back to this page",
}
REPEATABLE = {"back", "forward", "fainter", "stronger", "quieter", "louder"}
VK = {
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28, "Home": 0x24,
    "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
    **{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
}

# ---- Win32 ----
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
LONG_PTR = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
user32.SetLayeredWindowAttributes.argtypes = [
    wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.IsWindow.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.MonitorFromRect.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD]
user32.MonitorFromRect.restype = wintypes.HANDLE
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE

GWL_STYLE, GWL_EXSTYLE = -16, -20
FRAME = 0x00C00000 | 0x00040000  # WS_CAPTION | WS_THICKFRAME
EX_LAYERED, EX_TRANSPARENT, EX_NOACTIVATE = 0x80000, 0x20, 0x08000000
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE, SWP_FRAMECHANGED = 1, 2, 4, 0x10, 0x20
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
MOD_ALT, MOD_NOREPEAT, WM_HOTKEY = 1, 0x4000, 0x0312

# ---- Page scripts ----
# V() is the largest video on the page; say() shows a brief message over it.
JS_LIB = """
const V = () => [...document.querySelectorAll('video')]
  .sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
const say = t => {
  let d = document.getElementById('__overlay_msg');
  if (!d) { d = document.createElement('div'); d.id = '__overlay_msg'; }
  d.style.cssText = 'position:fixed;left:12px;top:12px;z-index:2147483647;padding:6px 12px;' +
    'border-radius:6px;background:#000c;color:#fff;font:600 15px Segoe UI,sans-serif;pointer-events:none';
  (document.fullscreenElement || document.body).appendChild(d);
  d.textContent = t;
  clearTimeout(window.__overlayTimer);
  window.__overlayTimer = setTimeout(() => d.remove(), 1200);
};
"""
JS = {
    "play": "const v=V(); if(v){ if(v.paused){v.play();say('Play')} else {v.pause();say('Pause')} }",
    "back": "const v=V(); if(v){ v.currentTime=Math.max(0,v.currentTime-5); say('-5 s') }",
    "forward": "const v=V(); if(v){ v.currentTime+=5; say('+5 s') }",
    "quieter": "const v=V(); if(v){ v.volume=Math.max(0,v.volume-0.1); say('Volume '+Math.round(v.volume*100)+'%') }",
    "louder": "const v=V(); if(v){ v.muted=false; v.volume=Math.min(1,v.volume+0.1); say('Volume '+Math.round(v.volume*100)+'%') }",
    # Prefer the site's own full-screen button so its controls still work.
    "fill": """
      if (document.fullscreenElement) { document.exitFullscreen(); }
      else {
        const b = document.querySelector('.ytp-fullscreen-button, .bpx-player-ctrl-full');
        const v = V();
        if (b) b.click(); else if (v) v.requestFullscreen(); else say('No video on this page');
      }""",
    "pause_for_hide": "const v=V(); window.__overlayPaused=!!v&&!v.paused; if(v) v.pause();",
    "resume_after_hide": "const v=V(); if(v&&window.__overlayPaused) v.play(); window.__overlayPaused=false;",
}


def home_html(failed):
    rows = "".join(
        f"<tr><td><kbd>Alt</kbd> <kbd>{KEYS[a]}</kbd></td><td>{LABELS[a]}"
        + (" <b>(taken by another app)</b>" if a in failed else "") + "</td></tr>"
        for a in KEYS)
    return f"""<!doctype html><meta charset=utf-8><style>
body{{background:#16181d;color:#e8e8ea;font:14px Segoe UI,sans-serif;margin:20px}}
form{{display:flex;gap:8px}} input{{flex:1;min-width:0;font:inherit;padding:9px;border-radius:6px;border:1px solid #555;background:#22252c;color:inherit}}
button{{font:inherit;padding:9px 14px;border:0;border-radius:6px;background:#e3c27a;color:#222;font-weight:600}}
table{{margin-top:14px}} td{{padding:3px 12px 3px 0}} b{{color:#ff9b8a}}
kbd{{background:#333842;border-radius:4px;padding:1px 7px;font:inherit}} a{{color:#e3c27a}}</style>
<form id=f><input id=q autofocus placeholder="Paste a video link, or type to search YouTube"><button>Go</button></form>
<p><a href="https://www.youtube.com">YouTube</a> &nbsp; <a href="https://www.bilibili.com">Bilibili</a></p>
<table>{rows}</table>
<script>
f.onsubmit = e => {{
  e.preventDefault();
  const t = q.value.trim();
  if (!t) return;
  if (/^https?:\\/\\//i.test(t)) location.href = t;
  else if (/^[\\w-]+(\\.[\\w-]+)+(\\/\\S*)?$/.test(t)) location.href = 'https://' + t;
  else location.href = 'https://www.youtube.com/results?search_query=' + encodeURIComponent(t);
}};
</script>"""


class Overlay:
    def __init__(self):
        self.settings = {"opacity": 90, "rect": None}
        try:
            self.settings.update(json.loads(SETTINGS.read_text("utf-8")))
        except (OSError, ValueError):
            pass
        self.locked = self.hidden = False
        self.hwnd = None
        self.game = None  # window to give focus back to
        self.failed = set()
        self.ready = threading.Event()
        self.window = webview.create_window(
            "Paimon TV", html=home_html(()), width=760, height=480,
            min_size=(240, 135), on_top=True, background_color="#16181d")
        self.window.events.shown += self.on_shown
        self.window.events.closing += self.save

    # -- window --
    def on_shown(self):
        self.hwnd = self.window.native.Handle.ToInt64()
        rect = self.settings["rect"]
        if rect and user32.MonitorFromRect(ctypes.byref(wintypes.RECT(*rect)), 0):
            left, top, right, bottom = rect
            user32.SetWindowPos(self.hwnd, None, left, top, right - left, bottom - top,
                                SWP_NOZORDER | SWP_NOACTIVATE)
        self.apply_style()
        threading.Thread(target=self.hotkey_loop, daemon=True).start()
        threading.Thread(target=self.stay_on_top, daemon=True).start()

    def apply_style(self):
        style = user32.GetWindowLongPtrW(self.hwnd, GWL_STYLE)
        ex = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE) | EX_LAYERED
        if self.locked:
            style &= ~FRAME
            ex |= EX_TRANSPARENT | EX_NOACTIVATE
        else:
            style |= FRAME
            ex &= ~(EX_TRANSPARENT | EX_NOACTIVATE)
        user32.SetWindowLongPtrW(self.hwnd, GWL_STYLE, style)
        user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE, ex)
        user32.SetLayeredWindowAttributes(
            self.hwnd, 0, round(self.settings["opacity"] * 2.55), 2)
        user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)

    def stay_on_top(self):
        while True:
            time.sleep(2)
            if not self.hidden:
                user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def remember_game(self):
        front = user32.GetForegroundWindow()
        if front and front != self.hwnd:
            self.game = front

    def focus_game(self):
        if self.game and user32.IsWindow(self.game) and user32.GetForegroundWindow() == self.hwnd:
            user32.SetForegroundWindow(self.game)

    def save(self):
        rect = wintypes.RECT()
        if not user32.IsIconic(self.hwnd) and user32.GetWindowRect(self.hwnd, ctypes.byref(rect)):
            self.settings["rect"] = [rect.left, rect.top, rect.right, rect.bottom]
        DATA.mkdir(parents=True, exist_ok=True)
        SETTINGS.write_text(json.dumps(self.settings), "utf-8")

    # -- page --
    def run_js(self, script):
        """Run in the page as if the user had clicked, so play/full screen are allowed."""
        from System import Action
        params = json.dumps({"expression": "{" + JS_LIB + script + "}", "userGesture": True})
        view = self.window.native.browser.webview

        def call():
            if view.CoreWebView2:
                view.CoreWebView2.CallDevToolsProtocolMethodAsync("Runtime.evaluate", params)
        view.BeginInvoke(Action(call))

    def say(self, text):
        self.run_js(f"say({json.dumps(text)})")

    # -- hotkeys --
    def hotkey_loop(self):
        actions = list(KEYS)
        for i, action in enumerate(actions):
            mods = MOD_ALT | (0 if action in REPEATABLE else MOD_NOREPEAT)
            if not user32.RegisterHotKey(None, i, mods, VK[KEYS[action]]):
                self.failed.add(action)
        if self.failed:
            self.window.load_html(home_html(self.failed))
        self.ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                try:
                    self.do(actions[msg.wParam])
                except Exception as error:  # one bad key press must not kill the hotkeys
                    print("hotkey failed:", error)

    def do(self, action):
        if action == "hide":
            self.toggle_hidden()
        elif self.hidden:
            return
        elif action == "lock":
            self.toggle_lock()
        elif action in ("fainter", "stronger"):
            step = 10 if action == "stronger" else -10
            self.settings["opacity"] = min(100, max(20, self.settings["opacity"] + step))
            self.apply_style()
            self.say(f"Solid {self.settings['opacity']}%")
        elif action == "home":
            self.window.load_html(home_html(self.failed))
        else:
            self.run_js(JS[action])

    def toggle_lock(self):
        if not self.locked:
            self.locked = True
            self.focus_game()
            self.apply_style()
            self.say("Locked")
        else:
            self.remember_game()
            self.locked = False
            self.apply_style()
            user32.SetForegroundWindow(self.hwnd)  # also frees the mouse from the game
            self.say("Unlocked")

    def toggle_hidden(self):
        self.hidden = not self.hidden
        if self.hidden:
            self.run_js(JS["pause_for_hide"])
            self.focus_game()
            user32.ShowWindow(self.hwnd, SW_HIDE)
        else:
            user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
            self.apply_style()
            self.run_js(JS["resume_after_hide"])


def main(test=None):
    mutex = kernel32.CreateMutexW(None, False, "VideoOverlaySingleInstance")
    if ctypes.get_last_error() == 183:  # already running
        user32.MessageBoxW(None, f"Paimon TV is already running.\nPress Alt+{KEYS['hide']} if it is hidden.",
                           "Paimon TV", 0x40)
        return
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    overlay = Overlay()
    webview.start(test, overlay if test else None, private_mode=False,
                  storage_path=str(DATA / "browser"))
    kernel32.CloseHandle(wintypes.HANDLE(mutex))


if __name__ == "__main__":
    main()
