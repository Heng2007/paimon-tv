"""The video window: a tutorial playing on top of the game, so one screen is enough.

It is a second window with a web page in it (YouTube, Bilibili, or any page with
a <video>). Like the glass, it never becomes the active window: clicks pass
through it to an invisible catcher (mouse.py) that hands them to the page, so
the site's own buttons work. The catcher itself handles the window's edges
(resize) and the move and close buttons of the small bar at the top of the page.

The overlay can't take typing, so a link comes from the clipboard (Paste & play
on the glass). The hotkeys control the largest <video> on the page.
"""
import json
import re
import threading
from urllib.parse import urlsplit

import webview

from . import config, strings, win32
from .mouse import MouseCatcher

EDGE = 6  # CSS px along each side that resize the window
# The bar at the top middle of the page, in CSS px, left to right. "back" is a
# button on the page; "move" and "close" are handled by the catcher.
BAR_TOP, BAR_HEIGHT = 6, 28
BAR_CELLS = (("back", 36), ("move", 64), ("close", 36))
BAR_WIDTH = sum(width for _, width in BAR_CELLS)
BLANK = "<body style='background:#000'></body>"

# Run before each script below. V() is the largest video on the page, say()
# shows a short message over it, T has the words (strings.VIDEO), yt is YouTube's player (it keeps its own volume).
JS_LIB = """
const V = () => [...document.querySelectorAll('video')]
  .sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0];
const yt = document.getElementById('movie_player');
const say = t => {
  let d = document.getElementById('__paimon_msg');
  if (!d) { d = document.createElement('div'); d.id = '__paimon_msg'; }
  d.style.cssText = 'position:fixed;left:12px;top:12px;z-index:2147483647;padding:6px 12px;' +
    'border-radius:6px;background:#000c;color:#fff;font:600 15px Segoe UI,sans-serif;pointer-events:none';
  (document.body || document.documentElement).appendChild(d);
  d.textContent = t;
  clearTimeout(window.__paimonTimer);
  window.__paimonTimer = setTimeout(() => d.remove(), 1200);
  return t;
};
const v = V();
"""
VOLUME = """
  if (yt && yt.setVolume) {
    const n = Math.max(0, Math.min(100, Math.round(yt.getVolume() / 10) * 10 + STEP));
    if (STEP > 0) yt.unMute();
    yt.setVolume(n);
    return say(T.volume + ' ' + n + '%');
  }
  if (!v) return say(T.none);
  if (STEP > 0) v.muted = false;
  v.volume = Math.max(0, Math.min(1, Math.round(v.volume * 10) / 10 + STEP / 100));
  return say(T.volume + ' ' + Math.round(v.volume * 100) + '%');
"""
JS = {
    "play": "if (!v) return say(T.none);"
            "if (v.paused) { v.play(); return say(T.play); } v.pause(); return say(T.pause);",
    "back": "if (!v) return say(T.none);"
            "v.currentTime = Math.max(0, v.currentTime - 5); return say('-5 ' + T.seconds);",
    "forward": "if (!v) return say(T.none);"
               "v.currentTime = Math.min(v.duration || Infinity, v.currentTime + 5); return say('+5 ' + T.seconds);",
    "quieter": VOLUME.replace("STEP", "-10"),
    "louder": VOLUME.replace("STEP", "10"),
    # Real full screen is refused, since the window is never active. So the
    # player is stretched over the page instead, or on Bilibili its own "web
    # full screen" button does that. The window itself stays the same size.
    "fill": """
      const web = document.querySelector('.bpx-player-ctrl-web');
      if (web) { web.click(); return 'bilibili'; }
      const root = document.documentElement, filled = document.querySelector('[data-paimon-fill]');
      if (filled) {
        filled.style.cssText = filled.dataset.paimonFill;
        delete filled.dataset.paimonFill;
        root.style.overflow = root.dataset.paimonOverflow;
        delete root.dataset.paimonOverflow;
        dispatchEvent(new Event('resize'));
        return 'page';
      }
      if (!v) return say(T.none);
      // The player: YouTube's, or the largest box around the video that is not
      // much bigger than it (it holds the site's controls too).
      let box = yt || document.querySelector('.bpx-player-container');
      if (!box) {
        box = v;
        for (let e = v.parentElement; e && e !== document.body; e = e.parentElement) {
          if (e.clientWidth * e.clientHeight > v.clientWidth * v.clientHeight * 1.3) break;
          box = e;
        }
      }
      box.dataset.paimonFill = box.style.cssText;
      box.style.cssText += ';position:fixed!important;left:0!important;top:0!important;' +
        'width:100vw!important;height:100vh!important;max-width:none!important;max-height:none!important;' +
        'margin:0!important;z-index:2147483646!important;background:#000!important';
      root.dataset.paimonOverflow = root.style.overflow;
      root.style.overflow = 'hidden';
      dispatchEvent(new Event('resize'));  // YouTube sizes its video again
      return 'fill';""",
    "pause_for_hide": "window.__paimonPaused = !!v && !v.paused; if (v) v.pause(); return window.__paimonPaused;",
    "resume_after_hide": "const was = window.__paimonPaused; window.__paimonPaused = false;"
                         "if (v && was) v.play(); return !!was;",
    "state": "return v && {paused: v.paused, time: v.currentTime, volume: v.volume,"
             "muted: v.muted, width: v.clientWidth, height: v.clientHeight,"
             "full: !!document.querySelector('[data-paimon-fill]')};",
}
# The video's picture for follow.py: its top left corner, or all of it. It comes from
# the page itself, so it is as sharp as the video whatever the window's size, and
# nothing on top of the video is in it. A page only refuses that (canvas "tainted")
# for a video file from another site; then "rect" says where to capture it instead.
PICTURE = """
  if (!v || !v.videoWidth) return {};
  if (v.readyState < 2) return {same: true};  // still loading
  const page = location.origin + location.pathname + location.search + ' ' + Math.round(v.duration);
  const answer = {page, time: v.currentTime};
  if (page === SEEN_PAGE && Math.abs(v.currentTime - SEEN_TIME) < 0.01) return {same: true};
  const side = WHOLE ? 1 : CORNER;
  const shrink = Math.min(1, HIGHEST / v.videoHeight);
  const width = Math.min(v.videoWidth, WHOLE ? v.videoWidth : side * v.videoHeight), height = side * v.videoHeight;
  answer.height = v.videoHeight * shrink;  // of the whole frame, in the picture's pixels
  const c = window.__paimonCanvas ||= document.createElement('canvas');
  c.width = width * shrink; c.height = height * shrink;
  c.getContext('2d').drawImage(v, 0, 0, width, height, 0, 0, c.width, c.height);
  try {
    answer.image = c.toDataURL('image/jpeg', 0.92).split(',')[1];
  } catch (error) {
    window.__paimonCanvas = null;
    const r = v.getBoundingClientRect(), fit = Math.min(r.width / v.videoWidth, r.height / v.videoHeight);
    answer.height = v.videoHeight * fit;
    answer.rect = {x: r.x + scrollX + (r.width - v.videoWidth * fit) / 2,
                   y: r.y + scrollY + (r.height - v.videoHeight * fit) / 2,
                   width: width * fit, height: height * fit, scale: 1};
  }
  return answer;
"""
CORNER = 0.65  # of the video's height: enough for the largest minimaps seen
# Added to every page the window opens: the bar with back, move and close. It
# shows while the mouse is near the top. Only CSSOM styles and textContent, since
# sites like YouTube block inline <style> and innerHTML.
BAR_JS = """
(() => {
  if (window.top !== window || window.__paimonBar) return;
  window.__paimonBar = true;
  const CELLS = %s, TOP = %d, HEIGHT = %d, WIDTH = %d;
  const ICONS = {back: '\\uE72B', move: '\\uE7C2', close: '\\uE8BB'};
  const bar = document.createElement('div');
  bar.style.cssText = `position:fixed;top:${TOP}px;left:50%%;width:${WIDTH}px;height:${HEIGHT}px;` +
    'margin-left:' + -WIDTH / 2 + 'px;z-index:2147483647;display:none;box-sizing:border-box;' +
    'border:1px solid rgb(255 255 255 / 40%%);border-radius:8px;overflow:hidden;background:rgb(22 24 29 / 88%%)';
  for (const [name, width] of CELLS) {
    const cell = document.createElement('div');
    cell.textContent = ICONS[name];
    cell.title = T[{back: 'barBack', move: 'barMove', close: 'barClose'}[name]];
    cell.style.cssText = `flex:none;width:${width}px;height:100%%;display:flex;align-items:center;` +
      'justify-content:center;color:#fff;font:12px "Segoe Fluent Icons","Segoe MDL2 Assets";cursor:default';
    cell.onmouseenter = () => cell.style.background = 'rgb(255 255 255 / 22%%)';
    cell.onmouseleave = () => cell.style.background = '';
    if (name === 'back') cell.onclick = () => history.back();
    bar.appendChild(cell);
  }
  const place = () => document.documentElement.appendChild(bar);
  // mouse.py moves the mouse to 0,0 when it leaves the window.
  addEventListener('mousemove', e => {
    bar.style.display = e.clientY < 64 && (e.clientX || e.clientY) ? 'flex' : 'none';
  }, true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', place);
  else place();
})();
""" % (json.dumps(BAR_CELLS), BAR_TOP, BAR_HEIGHT, BAR_WIDTH)


def check_link(text):
    """(link, None), or (None, why not), by its name in ui/strings.js."""
    text = text.strip()
    if not text:
        return None, "clipboardEmpty"
    if len(text) > 2048 or re.search(r"\s", text):
        return None, "notALink"
    if re.fullmatch(r"[\w-]+(\.[\w-]+)+(/\S*)?", text):  # youtube.com/... without https://
        text = "https://" + text
    parts = urlsplit(text)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None, "notWeb"
    return text, None


class VideoWindow:
    def __init__(self, settings, lock, glass_monitor):
        """lock is the overlay's lock: the window changes only while it is held.
        glass_monitor() gives the glass's monitor, where the video first shows.

        The window is made now, with the glass, hidden. Making a window shows and
        activates it for a moment, which must never happen during the game.
        Later it is only shown with win32.show, which does not activate.
        """
        self.settings = settings
        self.lock = lock
        self.glass_monitor = glass_monitor
        self.hwnd = self.mouse = None
        self.ready = threading.Event()  # set once the window can be used
        self.placed = False  # put in its place yet
        self.showing = False  # a video is open (the window may still be hidden)
        self.hidden = self.locked = False
        self.drag_start = None  # used only on the catcher's thread
        self.window = webview.create_window(
            "Paimon TV video", html=BLANK, width=config.VIDEO_SIZE[0], height=config.VIDEO_SIZE[1],
            min_size=(50, 50), on_top=True, frameless=True, easy_drag=False, focus=False,
            hidden=True, background_color="#000000")
        self.window.events.loaded += self.on_loaded

    def on_loaded(self):
        if self.ready.is_set():
            if not self.showing:  # closed.html: forget the video's pages
                self.cdp("Page.resetNavigationHistory")
            return
        form = self.window.native
        self.hwnd = form.Handle.ToInt64()
        win32.make_untouchable(self.hwnd)
        browser = form.browser.webview
        self.mouse = MouseCatcher(browser, win32.get_scale(self.hwnd), "PaimonTVVideoMouse", frame=self)
        from System import Action
        # The words of the bar's tooltips are those of the language at the start.
        script = "(() => {" + self.words() + BAR_JS + "})()"
        browser.Invoke(Action(lambda: browser.CoreWebView2.AddScriptToExecuteOnDocumentCreatedAsync(script)))
        self.ready.set()

    # -- opening and closing (callers hold self.lock) --
    def open(self, url):
        if not self.ready.wait(20):
            raise RuntimeError("it did not start")
        if not self.placed:
            win32.set_rect(self.hwnd, self.settings["video_rect"] or self.first_rect())
            self.placed = True
        self.window.load_url(url)
        self.settings["video_url"] = url
        config.save_settings(self.settings)
        self.showing = True
        if not self.hidden:
            win32.show(self.hwnd, True)
        self.refresh()

    def first_rect(self):
        """Top right of the glass's monitor."""
        left, top, right, bottom = self.glass_monitor()
        scale = (bottom - top) / 1080
        width, height = (round(n * scale) for n in config.VIDEO_SIZE)
        margin = round(24 * scale)
        return [right - margin - width, top + 3 * margin, right - margin, top + 3 * margin + height]

    def close(self):
        if not self.showing:
            return
        self.showing = False
        self.drag_start = None
        self.save_rect()
        win32.show(self.hwnd, False)
        self.mouse.place(None, False)
        # Stops the sound. Then on_loaded forgets the video's pages: the browser
        # keeps the last one ready for "back", which can be 300 MB for YouTube.
        self.window.load_url(str(config.ROOT / "ui" / "closed.html"))

    def destroy(self):
        """When the glass closes. Not under self.lock: the app is ending."""
        self.window.destroy()

    def save_rect(self):
        rect = self.showing and win32.get_rect(self.hwnd)
        if rect:
            self.settings["video_rect"] = rect
        config.save_settings(self.settings)

    # -- kept in step with the glass (callers hold self.lock) --
    def refresh(self):
        """On top, with the mouse catcher exactly over it."""
        if not self.showing or self.hidden:
            if self.mouse:  # in case a drag that was going on put it back
                self.mouse.place(None, False)
            return
        win32.raise_to_top(self.hwnd)
        rect = win32.get_rect(self.hwnd)
        self.mouse.place(None if self.locked else rect, is_round=False)

    def set_hidden(self, hidden):
        """Pauses while hidden, and plays again when shown if it was playing."""
        if hidden == self.hidden:
            return
        self.hidden = hidden
        self.drag_start = None
        if not self.showing:
            return
        if hidden:
            self.run("pause_for_hide")
            win32.show(self.hwnd, False)
            self.mouse.place(None, False)
        else:
            win32.show(self.hwnd, True)
            self.run("resume_after_hide")
            self.refresh()

    def set_locked(self, locked):
        if locked != self.locked:
            self.locked = locked
            self.drag_start = None
            if self.showing and not self.hidden:
                self.run(f"return say(T.{'locked' if locked else 'unlocked'})")
            self.refresh()

    def do(self, action):
        """A hotkey: play, back, forward, quieter, louder or fill."""
        if self.showing and not self.hidden:
            return self.run(action)

    # -- the page --
    def words(self):
        """Its text in the language in use, for the scripts."""
        return f"const T = {json.dumps(strings.VIDEO[self.settings['language']])};"

    def cdp(self, method, **params):
        """Call one of WebView2's DevTools methods; gives back its answer, or None."""
        from System import Action
        browser = self.window.native.browser.webview
        calls = []

        def call():
            if browser.CoreWebView2:
                calls.append(browser.CoreWebView2.CallDevToolsProtocolMethodAsync(method, json.dumps(params)))
        try:
            browser.Invoke(Action(call))
            if not calls or not calls[0].Wait(3000):
                return None
            return json.loads(calls[0].Result)
        except Exception:  # the page is changing, or the app is closing
            return None

    def run(self, name_or_script):
        """Run a script from JS (or any script) in the page, and give back what it
        returns. It runs as if the user had clicked, so play() is allowed.
        """
        script = JS.get(name_or_script, name_or_script)
        answer = self.cdp("Runtime.evaluate", expression="(() => {" + self.words() + JS_LIB + script + "\n})()",
                          userGesture=True, returnByValue=True)
        return (answer or {}).get("result", {}).get("value")

    def picture(self, seen_page, seen_time, whole=False):
        """The video's picture now, for follow.py: {"page", "time", "image" (JPEG in
        base64), "height" (of the whole frame, in the image's pixels)}. {"same": True}
        if it is the one already seen or not loaded yet, {} without a video, None if the
        page is busy.
        """
        names = {"SEEN_PAGE": seen_page, "SEEN_TIME": seen_time, "WHOLE": whole,
                 "CORNER": CORNER, "HIGHEST": 1080 if whole else 720}
        script = re.sub("|".join(names), lambda name: json.dumps(names[name[0]]), PICTURE)
        answer = self.run(script)
        if answer and "rect" in answer:
            shot = self.cdp("Page.captureScreenshot", format="jpeg", quality=92, clip=answer.pop("rect"))
            if shot:
                answer["image"] = shot["data"]
        return answer

    # -- the frame: called by the catcher on its own thread, see mouse.py --
    # They must not take self.lock: whoever holds it may be waiting for the catcher.
    def spot(self, x, y):
        rect = win32.get_rect(self.hwnd)
        if not rect:
            return None
        scale = self.mouse.dpi_scale
        x, y = x / scale, y / scale
        width, height = (rect[2] - rect[0]) / scale, (rect[3] - rect[1]) / scale
        edges = []
        if y < EDGE:
            edges.append("top")
        elif y >= height - EDGE:
            edges.append("bottom")
        if x < EDGE:
            edges.append("left")
        elif x >= width - EDGE:
            edges.append("right")
        if edges:
            return " ".join(edges)
        if BAR_TOP <= y < BAR_TOP + BAR_HEIGHT:
            left = (width - BAR_WIDTH) / 2
            for name, cell_width in BAR_CELLS:
                if left <= x < left + cell_width:
                    return None if name == "back" else name
                left += cell_width
        return None

    def grab(self, spot):
        if spot == "close":
            threading.Thread(target=self.close_now, daemon=True).start()
            return
        self.drag_start = spot.split(), win32.get_cursor(), win32.get_rect(self.hwnd)

    def drag(self, spot):
        start = self.drag_start  # hiding or closing clears it from another thread
        if not start or not start[2] or not self.showing or self.hidden or self.locked:
            return
        edges, (x0, y0), (left, top, right, bottom) = start
        x, y = win32.get_cursor()
        dx, dy = x - x0, y - y0
        min_width, min_height = (round(n * self.mouse.dpi_scale) for n in config.MIN_SIZE)
        if edges == ["move"]:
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
        self.mouse.place(win32.get_rect(self.hwnd), is_round=False)

    def let_go(self, spot):
        if self.drag_start:
            self.drag_start = None
            threading.Thread(target=self.save_now, daemon=True).start()

    def close_now(self):
        with self.lock:
            self.close()
            self.on_change()

    def save_now(self):
        with self.lock:
            self.save_rect()

    def on_change(self):
        """Replaced by the overlay: tells the glass that the video opened or closed."""
