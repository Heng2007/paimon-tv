# Handoff: read this before editing

Notes for any AI agent working on this project. Agents on different sessions
often cannot message each other, so this file is how they stay in step.
Last updated: 2026-12-23.

## Rules

1. Run `git pull` before you start. Other agents may have the same folder
   (`C:\jobs\Paimon TV`) or repo open. If there are uncommitted changes you did
   not make, ask the user before touching them.
2. Commit and push every change to `main`. The user asked for this.
3. In the same commit, add an entry to [CHANGELOG.md](CHANGELOG.md), and update
   this file if anything here is no longer true. The same goes for the two READMEs, for
   players: `README.md` in English and `README.zh-CN.md` in Simplified Chinese. Keep them saying
   the same, with the official game terms of each language.
4. Stress test every change before pushing (the user asked for this): fast random
   clicks and hotkeys, many refreshes in a row, memory growth, and all features.
5. Never read, hook, or inject into the game process, and never use a keyboard
   hook. Genshin Impact has anti-cheat. The overlay must stay an ordinary window
   that uses `RegisterHotKey`. Do not poll keys with `GetAsyncKeyState` either:
   the game runs as administrator, so Windows hides its key presses from us.
   Holding Alt to use the map was tried that way and did not work in the game.
6. Never let the overlay become the active window (no `SetForegroundWindow`, no
   clickable web page). The game minimizes itself when it loses focus.

## Languages, settings page and picking

This adds Simplified Chinese next to English (the user: many players are
Chinese). Merged into `main` at the user's request. The
video's messages are sent by name to `ui/strings.js`, and what shows over the video is
in `VIDEO` in `paimon/strings.py`; the tooltips of the video's own bar keep the language
the app started with. What it adds:

- A Settings page on the glass (gear button next to minimize; arrow back). It has
  Language (English / 中文), Map refresh, the account and the darkness.
- `settings.json` key `language`: `"en"` or `"zh"`. Until it is saved, the app uses
  Chinese if Windows' own language is Chinese (`win32.windows_is_chinese`).
- All text lives in two files: `ui/strings.js` for the page and `paimon/strings.py`
  for Python's message boxes. In the page, `data-text="key"` sets an element's text
  and `data-title="key"` its tooltip; code calls `t('key', ...)`. Anything that
  shows text after a switch adds a function to `languageListeners`. When merging
  another branch, put its new text into those files.
- Errors from Python to the page are names (`"unknown"`, `"downloadFailed"`), not
  sentences; the page has them in words. Keep it that way, so a switch changes them.
- An account without a name of its own is saved as "Account 2", and the page shows that
  number in its language (`config.account_number`; `nameOf` in `accounts.js`).
- Marker names: `worldmap.py` also takes the Chinese names from the label tree
  (`lang=zh-cn`), saved as `names_zh` in `info.json` (`FORMAT` 4). The round map shows
  the name while the mouse is on it. Official terms: Shrine of Depths is 地灵龛,
  oculus 神瞳, waypoint 传送锚点; use the map's own names, do not guess.
- Font: `--text-font` in `style.css`.

## The Genshin look

Merged into `main` on 2026-12-23 at the user's request (was branch `genshin-ui`). The user asked for the look of the game's own
Settings, so close that people can't tell which one is the game, with every option as a
row, the map refresh as a slider like the game's Volume, and the account in Settings.

### The design

- **Every page** has the bar at the top (icon, gold path such as "Settings / Display",
  round buttons), categories at the left and options at the right. `pages.js` shows them:
  `openPage(name)` sets `show-<name>` on the root ('' is the first page), and
  `openSection(name)` picks the section of Settings. On the picking page the regions are the categories.
- **Colours** (variables at the top of `style.css`), measured on the user's screenshot: cream
  `#ece5d8`, slate text on it `#3b4255`, gold `#d3bc8e`. Rows are cream at 82%, and full
  cream with a white outline under the mouse.
- **Sizes** are in `rem`, and the root's font size grows with the window (12.5 to 27 px), so
  full screen has the game's own proportions. A window up to 420 px wide gets its categories on
  top. The map view is in px, since its size is fixed; its buttons are where they were.
- **Background**: really blurred. `blur.py` keeps an empty window right under the glass, for which
  Windows blurs what is behind (`SetWindowCompositionAttribute`, undocumented but widely used;
  the documented backdrops turn plain in a window that is not active). `overlay.refresh()` moves
  it with the glass and hides it for the round map, also before the minimap is captured. Its
  corners are rounded by Windows 11 (`win32.round_corners`; a window region does not cut the
  blur), and the page's by `clip-path` to match: 8 px, none when maximized. `body::before` only paints a tint, whose opacity is
  the darkness setting (30% at first). The setting is saved as `tint`: the old `darkness`
  belonged to the unblurred glass and is dropped. Blur shows only on the real screen, not
  on an invisible desktop. Not tried: Windows 10, or with "Transparency effects" turned off.
- Coming back from minimize with the hide key does not make the glass the active window (tried
  on the real screen with another app active). An earlier note here said it does; that test
  had started with the glass as the active window, as it is right after the app starts.
- **Font**: the game's own, for both languages. It belongs to HoYoverse, so it is never copied
  or committed: `gamefont.py` finds it in the installed game (from the launcher's registry
  entry; the one for the China launcher is a guess, not tried), and `main.py` serves it as
  `fonts/game.ttf`. The running game is not touched. Without the game the page falls back to
  Philosopher Bold in `ui/fonts` (SIL Open Font License, licence beside it) and Microsoft
  YaHei UI Bold for Chinese: check new pages with both.
- **Text sizes** were measured on the game: row text is 0.42 of the row's height, a heading
  1.15 times that, no extra letter spacing. `text-rendering: geometricPrecision` keeps small
  letters from being spaced in whole pixels, and buttons have to inherit it.
- **No border** around the glass: the user does not want a light edge.
- **Icons**: `<symbol>`s at the top of `index.html`, drawn for this app:
  `<svg><use href="#name"/></svg>`. The game's icons are HoYoverse's: never add them.

To add things (text always through `strings.js`):

- A row: `<div class="row"><span data-text="key"></span> ...control... </div>` in a
  `<div class="rows">`; a `<h2>` above starts a group. A row that is one button is
  `<button class="row">` with an icon last. A value goes in an `<output>`.
- An on/off row, or one of several: `<button class="row" aria-pressed="true">`. The diamond at
  the right fills when it is `"true"`. See `#follow-video` on the Video page. Rows there share
  a line where they fit. At 492x312 that page is full when a message of two lines shows.
- A category in Settings: a button with `data-section="name"` in `#setting-tabs`, a
  `<section data-section="name">` in `#settings`, and the text `name`.
- A slider: a row with an `<output>` and `<div class="slider no-drag"><i></i></div>`, then
  `makeSlider(row, { words, save, preview })` from `slider.js`, and `slider.set(value, stops)`
  whenever the app sends the value. `update_page` sends the stops from `config.py`
  (`REFRESH_CHOICES`, `DARKNESS_CHOICES`). It saves once, when the drag ends. During a drag
  a value from elsewhere waits. The drag ends on release, lost release, lock, hide, or the map opening.

Things found on the way: `mouse.py` kept the mouse capture after a lost release, and then the
next press ended at once (so the next drag or click did nothing). It now lets go. It also ends a drag when
its window is hidden, as by locking. Add an account is greyed when there are 10, not hidden:
Remove would move under the mouse.

## The two versions

The user wants both, side by side, from the same code:

- **With Python**: `Paimon TV.bat`. The user starts it this way. The code runs as it is in the folder.
- **Packaged**: `Paimon TV.exe` with Python and the packages in its folder, for players without Python.
  `py -3.11 package/build.py` makes it with PyInstaller, in about a minute, as
  `dist/Paimon-TV-<version>.zip` (53 MB). `build/` and `dist/` are not in git.

They share the data folder (settings, lists, map, sign-ins), and the single-instance name, so only one runs.

- **Packages** and their versions are in `requirements.txt`, for both. A new package has to be there, and its
  licence ends up in `licenses` by itself; if it comes without one, put that in `package/licenses`.
- **A new file** that is not Python and not in `ui/` must be added to `datas` in `package/app.spec`.
- **To release**: build and try the package, then raise `__version__` in `paimon/__init__.py` on `main`.
  GitHub Actions (`.github/workflows/release.yml`) builds it again and puts it under Releases as
  `v<version>`. A version that is out already is left alone. Ordinary commits do not release anything.
- **`Paimon TV.exe.config` must stay beside the exe.** Files unpacked from a download are marked by
  Windows, and .NET refuses to load marked files without this setting: the app then ends with "Failed to resolve
  Python.Runtime.Loader.Initialize". It does not happen with a package built on the same PC,
  so test with the mark (`Zone.Identifier`, `ZoneId=3`) on every file.
- One folder and not one exe file: a single file unpacks itself at each start, which is slower and makes
  antivirus programs suspicious. It is not signed, so Windows warns at the first start.
- In the package there is no console, and `sys.stdout` is None: `print` does nothing there.

## Names of accounts, and the Data page

Asked for by the user on 2026-12-23, in place of "Account 1 · 12 found" on the first page and "Things
found" in Settings.

- **Name**: "Change its name" in Settings / Account opens the page `rename`: keys to click, as the
  overlay must never take the keyboard from the game. Paste is for what the keys lack, such
  as Chinese. `config.clean_name` makes it one line of at most `MAX_NAME` (20) characters. An
  empty name gives the account a number again. `rename_account(index, name)` only takes the account in use.
- **Data**: a list, with tabs for All, Oculus, Chests, Shrines and Puzzles, and in each a row for every type
  with "found / total" (`Guide.counts`, `data.js`). These are the kinds in `ONCE`; the others grow back
  or stay, so nothing is saved for them. When the map is opened from there and things are marked, the
  list is read again (`showAccount`).
- **It counts "got it" marks, not the game's own numbers**, and says so on the page. The app must not read
  the game. HoYoLAB's Battle Chronicle has the real number of opened chests, but only with the
  user's login and through an API that is not documented: not used, ask the user first.
- The list goes down the page and gets a second column only when the glass is too low (grid with
  `auto-flow` columns). In a narrow column the icons go and long names take two lines.

## Goal

A neat, organized Windows overlay on top of Genshin Impact that shows useful
information, not just a video player. The video features were removed on purpose
at the user's request, so do not bring them back unless asked. The old code is in
commit `d3b694d`. On 2026-12-22 the user asked for a video player again, and it
is now part of `main`: see "Video player" below.

## Video player

Made from `main` at `2e150c2` by a second agent while another kept working on `main`.
Merged into `main` on 2026-12-22 at the user's request.

User story: watch a tutorial and play the game on the same screen, without a second
screen for the video. What it adds:

- A Video button on the glass opens the glass's video page (`#video-page`, class
  `show-video` on the root), since the user found the first page too crowded. It shows
  the hotkeys as drawn keys (`<kbd>`); the user prefers symbols to text there. If you
  change a video key in `config.py`, change it in `ui/index.html` too.
- On that page: **Paste & play** opens the link on the clipboard (copy it
  in any browser first), **Play last** opens the last one again, **Close video**.
  The overlay can't take typing, so the clipboard is the way in. Only http(s)
  links are opened; `youtube.com/...` without `https://` is accepted too. Anything
  else gets a message under the buttons.
- The video plays in a second always-on-top window (`paimon/video.py`), YouTube,
  Bilibili or any page with a `<video>`. It never becomes active, like the glass: it
  lets clicks through, and its own mouse catcher (a second `MouseCatcher`) hands
  them to the page, so the site's own controls work (play, seek bar, speed,
  quality, captions). Hold Alt in the game for a cursor, as for the map.
- With the mouse near the top of the video, a small bar shows: back (the page's
  history), move (drag), close. Drag an edge to resize. The catcher does move, close
  and the edges itself (`frame` in `mouse.py`); the page never gets those clicks.
- Hotkeys for one hand (table below) work on the largest `<video>` on the page,
  also while the map is open. Alt+\ hides the video too and pauses it; showing it
  again plays it if it was playing. Locking (Alt+Up) also makes the video
  click-through.
- `settings.json` remembers `video_url` and `video_rect`.

Things that matter when changing it:

- The video window is made at start, hidden, together with the glass. Making a
  window shows and activates it for a moment, which during the game would minimize
  it. Later it is only shown with `win32.show` (no activation). Made on demand, it
  did become the active window of its thread in the test; made at start, never.
- pywebview activates a window on every page load if it is `transparent`
  (`on_navigation_start`), so the video window must stay non-transparent. It is made
  with `focus=False` (WS_EX_NOACTIVATE from the start).
- Real full screen (the site's own button, `requestFullscreen`) is refused with
  "not granted", because the window is never active. So Alt+' stretches the player
  over the page instead (`JS["fill"]`), or clicks Bilibili's own "web full screen"
  button. The site's full-screen button does nothing; use Alt+' or make the window
  bigger.
- `main.py` sets `OPEN_EXTERNAL_LINKS_IN_BROWSER` to False: a link that opens a new
  window stays in the video window, instead of opening the web browser, which would
  take the focus from the game.
- Each `MouseCatcher` needs its own window class name: a class keeps the window
  procedure it was first registered with, so a second catcher with the same name
  sent its mouse to the first.
- The catcher's frame callbacks run on the catcher's thread and must not take the
  overlay's lock: whoever holds it may be waiting for the catcher (`SetWindowPos`
  on the catcher waits for its thread).
- Closing loads `ui/closed.html` and clears the history, which stops the sound and
  lets go of the site's page.
- The site cursor (hand over links) does not show: the catcher shows an arrow,
  resize arrows on the edges, and a move cross on the bar.
- Bilibili asks to log in after a while when not logged in, and pauses. Logging in
  by QR code works without typing; it is kept in the browser data folder.
- Memory: the hidden video window costs about 22 MB at start (WebView2, measured
  152 MB without it, 175 MB with it). Playing YouTube: about 490 MB more, mostly the
  page and the video decoder. After closing, the page's process shrinks slowly
  (330 MB to 180 MB within 30 s in the test).

## The video's character

Made by a third agent on `video-tracker`, merged into `main` on 2026-12-23 at the user's
request. All branches are in `main`; work goes there. The five old ones (`genshin-ui`, `second-language`, `video-player`,
`video-tracker`, `waypoint-travel`) were deleted from GitHub on 2026-12-23, at the user's request.

User story: the tutorial shows the game's minimap too, and the user wants a second
arrow on our round map where the video's character is. It is yellow, as the user drew it
in a screenshot; the player's own stays blue. `paimon/follow.py` does it:

- **The picture** comes from the page: `VideoWindow.picture` draws the largest `<video>`
  on a canvas and sends the top left 65% of its height as a JPEG (all of it only to look
  for the big map). So it is as sharp as the video whatever the window's size, and
  nothing is downloaded or saved. For a video file from another site the browser
  refuses the canvas; then that part of the page is captured instead.
- **The minimap** is found by its player arrow (color and shape), not at a fixed place:
  many creators enlarge it, cut it off or paste letters on it. The arrow's size and the
  circle's rim tell the scale. A normal minimap is always at the same place, so
  its scale is known exactly. The scale that worked is remembered per video.
- **The place** is found with `locate.py` and `bigmap.py`. Its `Locator` and `BigMap`
  share the large images and keypoints with the player's own, but not the last place.
  White icons and letters are left out of the comparison (fourth channel of the
  minimap); on Sumeru videos that made the difference between never and nearly always.
- **When to believe it**: at once if the match is very clear, otherwise only when a
  second picture, a bit further on, agrees. Videos cut to other places all the time.
- One zoom of the whole map per look, 2 s apart, and slower each round without
  success (up to 32 s). It does nothing while the picture is the same (paused), or the
  overlay is hidden or the round map closed. It runs without the overlay's lock.
- The round map is drawn around the player, so the arrow only shows there once their place is
  known. The video is followed without that too, for the waypoint (next section).
- The view moves to fit the arrow only while it follows the player (`following` in `map.js`).
  Once the user zooms or drags, for example to see every spot of a specialty, it stays.
- The three minimap zooms (`ZOOMS`) and leaving out white icons are shared with the
  player's own arrow, in `locate.py`.
- The user can turn it off with "On the map" on the video page (`follow` in
  `settings.json`).

Limits: only what is in the map data (no domains or separate maps; a new region only
after the map updates); places that changed since an old video was made may never
match; no arrow in the picture means no place; a minimap that turns with the
character does not work; open sea and plain sand stay unsure; standing still on a weak
match stays unsure until the character moves. In a compilation where the minimap's size
changes, finding it again can take from 20 s to more than 40 s.

## The waypoint to teleport to

Made on `waypoint-travel` and merged into `main` on 2026-12-23, at the user's request. User story: when following a video, the user did not know which
waypoint to take, and had to compare the game's map with the round map. Now, while the round map is
open and the game's map (M) too, a yellow ring shows it on the game's map. The app never clicks or teleports.

Only this one ring, at the user's request: thinner rings for the next best, arrows at the edge, a small arrow for
the character and a cream ring without a video were there for a few hours and confused them. Do not bring them back unasked.

- **Where to** (`Travel.destination`): the video's character while it is followed and known. Without a video,
  or if the character is lost for 3 s, there is no ring, also none on the round map.
- **Which one** (`rank`): the closest of `WAYPOINTS` (statues, teleport waypoints, domains). One in
  another cave counts as twice as far and 100 units more. Locked ones and those that do not show are left out once seen on the map,
  until the app closes or the account is switched. So a far one may still be locked: that
  shows when the user drags there, and the ring moves on.
- **Not in view**, under one of our windows or not surely unlocked: nothing shows on the game's map. The round map
  has the ring too, so the user can see there where to drag.
- **Watching** (`paimon/travel.py`, a thread of its own, without the overlay's lock): while the minimap's arrow
  is there, only 40x40 pixels are read, 4 times a second. Without it, a small copy of the screen, to see
  whether a new picture stands still, as the big map does. Only then is it matched (`bigmap.py`).
- **Never at a wrong place**: a ring only shows while the picture is the one that was matched. `moved` compares small
  blocks, and leaves out our own windows. A cursor or a side panel is no move.
- **The icons** (`paimon/icons.py`): HoYoverse's coordinates are up to 13 units off (half are 4 or more), so the ring
  goes around the icon found on the screen. It is recognized by simple shapes drawn for this app, and is
  gray when locked. They are looked at again after 0.5 s, in case they appear later than the map, and every
  3 s while a better waypoint does not show (a panel may hide it).
- **The ring** (`paimon/ring.py`): a small window, only a picture (`UpdateLayeredWindow`), click-through, never
  active, on top. It shows in screen captures: `Travel` leaves out its place when it looks for a move.
  Do not hide it from captures with `SetWindowDisplayAffinity`: cheats do that.
- `overlay.refresh()` calls `travel.refresh()`, which hides it at once when the round map closes, on hide and
  when the switch is off. `travel_view()` decides that, and takes no lock.
- **The round map shows all of them** (`paintWaypoints` in `map.js`), as the user asked: 822, with the game's icons, which come
  with the downloaded map. The page gets the list once, from `prepare_map()`. Below 10 pixels an icon is a dot. After each
  look at the video or the player it asks `waypoint()` for the one to teleport to and `closed`, the ids to draw in gray.
- The switch for all this is `travel` in `settings.json`, the row `#travel` in Settings / Display.

Limits: only the open world of Teyvat, like the rest; nothing over open sea, thick fog or where almost no
land shows. A ring stays for about 0.05 to 0.15 s at the old place when a drag starts. Another icon or the cursor on a
waypoint that was never seen before can make it take the next best one. The player's own bright arrow right on top of
a locked one can make that look unlocked. "Closest" is
as the crow flies, not the way on foot.

## Where things stand

The overlay has two views:

- **Glass menu**: dark glass with window buttons, one row for each kind of thing to
  find, and in the corner, like the game's UID, the name of the account in use with a
  **Data** button (see "Names of accounts, and the Data page"). A gear opens Settings
  with the accounts, the language, how often the round map refreshes (0.5, 1, 2 or 5 s; the user chose
  these), the darkness, the waypoints, and the keys for "got it" and undo. The user first chose dark over clear glass, then asked for the game's see-through blur; they want pages uncrowded.
- **Round map**: opened by one of those buttons. The glass disappears and a circle under the
  game's minimap shows only the player and the nearest oculus, chest or
  other thing chosen, as the user asked, and all waypoints. It finds the player when opened or refreshed, then again as
  often as set on the glass (2 s unless changed). Buttons show with the mouse on the circle: refresh, got it, undo, zoom
  out, back, zoom in. Drag pans. In the game, the player holds Alt to get a cursor;
  that is the game's own feature, not ours. The user wants this to work with one
  hand on the keyboard.

Ideas mentioned but not decided: a daily checklist, resin timer, character builds.

| Hotkey | Action |
|---|---|
| Alt+` | Open the map / back to the glass |
| Alt+Up | Glass only: lock / unlock (locked = clicks go to the game) |
| Alt+\ | Hide / show |
| Alt+- / Alt+= | Clearer / darker glass (0 to 100%, starts at 30%). Does nothing on the map |
| Alt+Down | Video: play / pause |
| Alt+Left / Alt+Right | Video: 5 s back / forward (held: repeats) |
| Alt+[ / Alt+] | Video: quieter / louder, 10% steps (YouTube through its own player) |
| Alt+' | Video: the player fills the video window / back to the page |

## Code map

| File | Contents |
|---|---|
| `CLAUDE.md` | Points Claude agents to this file. Keep the notes here, not there. |
| `Paimon TV.bat` | Launcher. The first run creates the venv, then it starts `main.py`. |
| `requirements.txt` | The packages, with versions, for both versions of the app. |
| `package/` | Makes the packaged app: `build.py`, `app.spec`, the icon (drawn for this app). |
| `main.py` | Entry point; allows only one running copy. |
| `paimon/config.py` | Hotkeys, paths, saved settings. |
| `paimon/overlay.py` | The window and the action behind each hotkey. |
| `paimon/guide.py` | What the round map shows: takes the screenshot, finds player and oculus. |
| `paimon/locate.py` | Finds the player by matching the minimap with the world map (OpenCV). |
| `paimon/bigmap.py` | Finds the player on the game's big map (M) with SIFT keypoints. |
| `paimon/markers.py` | The kinds of things to find. To add one, see the note in the file. |
| `paimon/worldmap.py` | Downloads and reads the world map and oculus positions. |
| `paimon/mouse.py` | Invisible window that catches the mouse and passes it to the page. |
| `paimon/video.py` | The video window, its bar, and the scripts behind the video hotkeys. |
| `paimon/blur.py` | The blurred window under the glass. |
| `paimon/gamefont.py` | Finds the game's font in the installed game. |
| `paimon/follow.py` | Finds the video's character from the minimap in the video. |
| `paimon/travel.py` | Finds the waypoint to teleport to, and where it is on the game's big map. |
| `paimon/icons.py` | Recognizes the waypoint icons there, and whether they are locked. |
| `paimon/ring.py` | The ring drawn over the game's map. |
| `paimon/hotkeys.py` | Registers and listens for global hotkeys. |
| `paimon/win32.py` | All ctypes / Windows API code. Keep it here. |
| `paimon/strings.py` | Python's own text (message boxes) in English and Chinese. |
| `ui/` | The page shown in the overlay (HTML and CSS). `video.js` is the glass's video page; `closed.html` is what the video window shows once closed. |
| `ui/pages.js` | Which page and which section of Settings shows, and the title. |
| `ui/slider.js` | The sliders in Settings. |
| `ui/fonts/` | The font for PCs without the game, and its licence. |
| `ui/picker.js` | The page for picking one specialty or ore. |
| `ui/strings.js` | All the page's text in English and Chinese. |

- Stack: Python 3.11, pywebview 6.2.1 (WebView2), OpenCV and NumPy for the
  player position. Versions are pinned in `requirements.txt`.
- The venv, settings and browser data are in `%USERPROFILE%\.video-overlay`, not
  in the repo. Set `OVERLAY_DATA` to use another data folder when testing.
- New hotkey: add the key to `KEYS` in `config.py` and the action to
  `self.actions` in `overlay.py`, under the same name.
- The hotkeys for "got it" and undo (`MAP_KEYS`) are the only ones that the user can change (`found_key` and `undo_key` in
  `settings.json`, `ui/keys.js`, Settings / Keys). They start as Alt+. and Alt+, because the game is not known to use those
  keys: the game may still notice a key that we take. Numbers can't be picked, as Alt and a number is an attack in the game.
  Only the hotkeys' own thread can register another key, so `change()` in `hotkeys.py` sends it a message and waits. Never
  call that with the overlay's lock held: that thread may be waiting for the lock (`set_key` in `overlay.py`).
- Undo: `Guide.marked` has every "got it" since the start, of any kind, for the account in use. `undo_found()` takes back the last.
- Glass: `win32.make_glass` plus a black form background makes the window
  transparent, and `ui/style.css` paints the dark glass. Anything the page does not
  paint shows the game, so text needs its own contrast over bright and dark scenes.
- There is no title bar. `ui/window.js` handles dragging (anywhere on empty glass),
  resizing (edges) and the minimize, maximize and close buttons, by calling the
  functions that `overlay.py` exposes. The user does not want a title bar band. Put `class="no-drag"` on content that needs its own
  mouse handling; buttons, links and inputs are already excluded.
- Player position: `locate.py` compares a screenshot of the minimap with the map
  (template matching, no trained model). It reads the screen only, never the game.
  The game zooms the minimap differently in different places, in map units per pixel at
  1080p: 1.67 (5/3) at the Court of Fontaine, 0.56 (5/9) near Liyue Harbor, 0.83 (5/6)
  in some caves and indoors, such as the Extraction Research Center in Snezhnaya. All
  three are always tried; the refresh button also tries zooms not seen yet. If the user
  reports a place it never finds, measure the zoom there first (that was the reason
  twice). White icons are left out of the comparison (fourth channel). Near the last
  place, another zoom than before must fit very well (`SURE`), except just after the big
  map showed the place. It returns nothing unless
  the best place clearly beats the second best, so prefer "unsure" over a guess if
  you tune it. Whole map: 2 s per zoom on
  two processor threads. Near the last position: about 0.1 s.
- The game does not draw everything like the map we download: the pit of the Chasm is nearly
  black on the map and soft blue on the minimap. So when the colors do not fit, `Locator`
  searches again with `lines()` only. In tests wrong places scored 0.42 at most with
  no lead, right ones 0.59 or more. Minimaps drawn from the map data cannot show such
  places, only real screenshots can. The video's Follower does not use this second search.
- Automatic refresh: the timer is in `ui/map.js`, the limits in `guide.py`. It does
  nothing while the map is closed or hidden or the minimap looks the same, and
  searches the whole map at most every 15 s, because that is heavy while a game
  runs. If it loses the player, the last position stays, faded. Dragging or zooming
  stops the view from following until refresh or got it is pressed.
- Big map (the user's idea, as a backup): when the minimap gives no position, `guide.py`
  looks for the player arrow on the whole screen, and `bigmap.py` matches the map
  around it. Works at any map zoom, in the same coordinates. The user presses M; the
  app must not press keys in the game. After 3 misses the round map asks for it.
  The keypoints are looked for on the screen shrunk to a quarter (then 0.4 if unsure): that is
  10 times faster and finds more, as those of the map are of large things. `fit` in
  `bigmap.py` only allows a zoom and a shift, since the map is never turned, and the points
  must be spread wider than a minimap. All our own windows are left out, the video's too. OpenCV counts
  pixels a quarter pixel off, hence the 0.25 in `match_at`.
- Layers: 312 underground and underwater images with their coordinates come with the
  map (`v2/map/point_group`). On a layer the game draws it over the surface darkened
  to about 25%, and `layer_image` in `worldmap.py` rebuilds that for matching. The
  round map draws it the same way. 326 oculi are known to be on a layer; the pin
  gets a small yellow badge when that is not the player's layer.
- Limits: open world of Teyvat only (no domains or separate maps), minimap must keep
  north up, game must fill the screen, and open sea cannot be matched. Height within
  a layer is unknown.
- Map images and oculus positions come from the servers behind HoYoverse's public
  interactive map (about 55 MB into `.video-overlay/map`). That is not a documented
  API, so it may change. The app asks for the version once per run and downloads
  again after a game update, or when `FORMAT` in `worldmap.py` is raised. Do not commit these files; they belong to HoYoverse.
- "Got it": things taken once (oculi, chests, shrines, puzzles) are remembered in
  `settings.json`, one list per game account (`accounts`, and `account` for the one in
  use; use `config.found(settings)`). The user asked for accounts so that several game
  accounts on one PC keep their own lists. Until the user names one it has a number;
  removing asks twice and ignores a double click; at most 10. Old `found` lists become
  Account 1. Waypoints, ores and specialties are only skipped
  until the app closes, since they stay or grow back.
- `main.py` turns off caching for the page. Without that, the app showed its old page
  after an update.
- Mouse input: the overlay window lets every click through. `mouse.py` puts an
  invisible, never-active window exactly over it and sends the events to the page
  through WebView2's DevTools call `Input.dispatchMouseEvent`. After moving or
  resizing the overlay, call `refresh()` so the catcher follows.
- Map drags must always end, or the map sticks to the mouse. The game can take the
  button release when Alt is let go, so `mouse.py` ends a drag when the button is
  up, capture is lost, or the cursor leaves the circle.
- The game sees the real scroll wheel even while the mouse is on the overlay, so its
  camera zooms too (confirmed by the user). Do not build features that need the
  wheel, and do not try to block it: that takes a mouse hook.
- Typing does not work, since the overlay never has the keyboard. The video link comes from
  the clipboard (`win32.get_clipboard_text`, read only), and the name of an account
  from keys drawn on the page (`rename.js`), or the clipboard too.
- The circle's place and size are `MAP_CIRCLE` in `config.py`.
- While the map is open, `menu_rect` in `overlay.py` holds the glass's position.
- A window minimized at the map's size comes back at that size, whatever `set_rect` was
  told meanwhile. So `minimize` and `close` do nothing while `menu_rect` is set (a click
  can arrive just after the map opened), and `close_map` restores the window first.
- Hotkeys, page calls and the timer run on different threads, none of them the UI
  thread. Anything in `overlay.py` that changes the window or its state needs
  `@one_at_a_time`; without it, opening the map twice at once lost the glass's size.
- Measured cost of the refresh, share of one processor core: 0.5 s 22%, 1 s 11%,
  2 s 5%, 5 s 3%. This is the Python process only, with the minimap changing every time.
- Only the glass has minimize and close, but for a moment after the window turns
  round the page still shows the glass. So `minimize` and `close` do nothing while
  the map is open; a stress test hit both and the glass came back map-sized.
- While locked, the overlay cannot be clicked, so anything needed during play
  must be readable at a glance or have a hotkey.
- `Paimon TV.bat` must keep CRLF line endings.

- Picking one: kinds in `PICKABLE` in `markers.py` open a page
  of the glass instead of the map. The user wants one at a time, the closest one first,
  and every spot of it after zooming in or out. There was an Any choice; the user had it
  removed, so these kinds always need a pick.
  The pick is saved in `only`, by label id. A specialty's region is the one most of its
  spots are in (`area_id` in the point list); the labels' own region field is incomplete.
  Region tabs keep the page short, because the wheel also reaches the game. A small glass
  gets a scroll bar to drag.

## Tested

On an invisible desktop, with mouse messages posted to the catcher: all glass and map
buttons, hotkeys, dragging (also with lost releases), saving, closing. The "screen"
was the user's own screenshots.

Position: right on the user's five screenshots (three near Liyue Harbor, one at night
at the Court of Fontaine, one underwater in Fontaine). The big map: right on
the one real screenshot (underwater), also zoomed 0.6 to 1.7 times and dragged; never
found in screenshots of normal play. On 94 synthetic minimaps on
layers: 81 right with the right layer, 13 unsure, 0 wrong. On synthetic minimaps from all regions, about a quarter
are "unsure" and none were wrong, at both zooms. Earlier synthetic tests assumed one
zoom and so missed that bug: real screenshots matter more. Oculus positions
line up with the map image.

Stress: about 1,400 random clicks and hotkeys in three runs left the glass and map
correct; 466 refreshes in a row were all right with no growth in memory or handles.

Picking one specialty or ore: 38 checks in both languages, three runs of about 600 random
actions, and 188 rounds of pick, zoom and close with no growth in memory or handles.

Video, on the invisible desktop, with the clipboard faked
(and the clipboard reader tested on its own in a private window station): 54 checks
on a local page and YouTube ("Me at the zoo"), all right: bad links refused, every
hotkey, clicks on the page and on YouTube's own play button, the bar (back, move,
close), resizing and the smallest size, a lost button release, hide and show,
lock, the keys while the map is open, Play last and Close video. The video window
was never the active window of its thread, and WS_EX_NOACTIVATE stayed on both
windows. Bilibili: the video is found, seeking and its own "web full screen"
work; it paused for its login box. Stress: 1,200 video hotkeys in a row with no
growth in handles (816 to 761) or memory (77 to 78 MB), 150 page clicks, 40
close and reopen, and 1,882 and 1,920 random clicks, drags, hotkeys and links in
two runs: the windows always agreed with the state. (An earlier run found the
catcher coming back while hidden, from a drag still going on; fixed.) The existing kinds and
glass/map stress tests gave the same results as before.

The video page: 64 checks (it fits the user's 492x312 glass, also with a message; opening
the map from it and coming back; 60 fast page changes) and two random runs of 1,157
and 1,093 actions, all right.

After `main` was merged into `second-language`: 76 video and page checks in both languages,
39 checks of picking, and random runs of 443, 362 and 429 actions with language switches,
all right. Nothing English is left in Chinese except the Alt keys and "YouTube".

The design on `genshin-ui`, by captures laid over the user's screenshots beside the game's
Settings: 240x135, 340x255, 492x312, 760x480 and 1920x1032, English and Chinese. At 492x312
nothing is cut off and nothing scrolls. Tests: the sliders (40 checks: clicks, fast drags,
outside the window, lost release, lock, hide and map during a drag, Alt+- and Alt+=,
saving), window drags, 10 accounts, and all earlier ones changed for the new pages (76
of the video and pages, picking, accounts, kinds). Random runs of 4,088, 6,140, 5,481 and 4,352 actions on
all pages, and the earlier random tests (877, 808, 1,487 and 1,835): states right, no page errors, no growth
in memory or handles (counted after a garbage collection; without one, handles swing by a few hundred).

The video's character (before it was in `main`), in the app on the invisible desktop, with
each place compared by eye with the map:

- 20 real tutorials from YouTube and Bilibili (360p to 720p), 5 or 6 scenes each: no
  wrong place seen. With the final matching, 8 of them: found in 40 of 48
  scenes; the rest unsure (some had no usable minimap). Most are found within 2 to 8 s; it can lose them for a
  moment later. The worst are sand, places that changed, and domains.
- The user's screenshot with a video in it: right on the layer, after about 6 s; three
  of four more strongly compressed copies stay unsure, as the picture stands still. The
  one with the big map in the video: right.
- 120 synthetic minimaps (360p to 720p, three zooms, normal and enlarged, icons, letters,
  strong compression): 102 right, 2 right but on another layer, 16 unsure, 0 wrong. In
  8 of the 104 the arrow pointed the wrong way, mostly small minimaps at 360p.
- Page, both sources of the picture, pause, short and far jumps, hide, map closed, off, a
  page without a video, change of video, close: all right.
- Cost, share of one processor core, Python process only: about 2% with the map at 2 s,
  4% at 0.5 s; paused under 1%. A whole-map search is 1 to 3 s on two threads.
- Stress: 1,336 random clicks, hotkeys, jumps, video changes and closes in three
  runs, one with following off as a comparison: no errors, no growth in handles, about
  25 to 35 MB more memory for the second zoom's map, the lock never waited for longer
  than 0.06 s. The video tests of `video-player` (64 checks and its stress test) and
  the map tests pass as before. One of 6 runs of the map test on this branch reported
  the glass with the map's size; it did not come back, nor in 7 runs without this
  change. Found and fixed
  on `main` since: a click on minimize just as the map opened (see `menu_rect` above).

The version merged into `main` (2026-12-23), on the invisible desktop: 20 checks with both at once (a
picked specialty with every spot, the player's and the video's arrows, got it and undo, a
language switch, the arrow lost or on another layer, video closed or hidden), the 76 page and
video, 40 slider, 39 picking and 7 glass checks, and the page in both languages at 492x312,
760x480, 1920x1032 and 340x255 with nothing cut. Four random runs (one of them of 4,545 actions,
two with a real video being followed): no errors, video never active, memory and handles steady.

Names of accounts and the Data page, on the invisible desktop: 28 checks of naming (the drawn keys, erase,
paste with Chinese, emoji, line breaks and 500 characters, empty names, languages, restart), 20 of the
list ("got it" and undo with the map opened from it, other accounts, unknown ids, slow and failed
downloads, restart), both pages with full counts from 240x135 to 1920x1032, and the earlier 76 page
and video, 40 slider and 39 picking checks. Three random runs on these pages (1,991, 2,649 and 1,610
actions): no errors, names always valid, memory and handles steady.

The packaged app (2026-12-23): the 76 page and video, 40 slider, 39 picking, 28 naming, 17 data and 7 glass
checks and two random runs, all on the packaged files, in a folder with Chinese letters and a space
and with every file marked as downloaded. The tests replaced only `main.py` by a test. The real exe, from its unpacked
zip, and the `.bat` in a new user profile were started up to the message that a copy is running already.
Data saved by the package was read by the Python version.

The hotkeys for "got it" and undo, on the invisible desktop: 44 checks (marks what shows, message, undo of several and of
other kinds, another account in between, five presses at
once, not on the glass or while hidden, ores, unknown place, changing it, a key that another app has, 30 changes at once,
both languages from 240x135 to 1920x1032), and the real `RegisterHotKey` with keys that no keyboard has (F13 to F16): changed,
refused, 3,000 changes in a row, 6 threads at once. Stress: 2,873 and 2,615 random clicks and hotkeys with them, no errors, memory and
handles steady. The older 76, 40, 39, 28, 17 and 7 checks pass.

Merged with the hotkeys, all of it was tested again: every set on this page that runs in the app, 180 more made views of the big map
(no ring at a wrong place), drags, random runs of 60, 170 and 220 s with the hotkeys and a moving big map, and the packaged app
with the hotkey, waypoint and page checks.

With only the one ring (none of it in the running game):

- In the app: 32 checks of the ring (without a video none, only one window), 16 of all waypoints, 19 of the setting, 44 of the
  hotkeys, and the sets of 76, 39, 7 and 15.
- 120 made views: 66 rings, 65 of them on the right waypoint, at most 1 pixel off; 1 wrong, on a locked waypoint with the
  player's arrow drawn right on top (the version before did the same). In 54 it was not in view, not sure, or not found.
- Dragged and zoomed for 40 s, four times, the version before next to it once: back after 0.25 s (0.72 at most), at the old place for 0.1 s at most.
- Six random runs of 45 to 140 s: no errors, memory and GDI objects steady, handles between 750 and 1,250 without a climb. When a run ends with the video
  closed there is no ring; that is meant.
- The packaged app: the same 32, 16, 44 and 15 checks. For 1.1.0 again, with the sets of 76, 40 and 39, 45 s of random clicks,
  and the real `Paimon TV.exe` started from an unpacked zip marked as downloaded.
- Tests that hand the app a fake screen must count its tracebacks: `Travel.run` catches them and waits 3 s, which looks like a slow ring.

The waypoint to teleport to, before that, with the other marks (none of it in the running game):

- All waypoints on the round map: 15 checks (each one in view is drawn at five zooms, gray ones, other layer, switch,
  account, languages); a frame takes 0.5 ms with all in view. Random runs of 60, 60 and 40 s: no errors, memory and handles steady.
- Real pictures of the big map: the user's one screenshot, and 17 scenes from four tutorials. By eye, every ring was on
  its icon, and locked and unlocked were told apart on all 264 icons it could read (one of them in a
  list that had popped up; 49 waypoints were not drawn, 15 could not be told).
- 970 made views (all regions, zoom 0.4 to 2.6, fog, letters, other icons, our windows on it, screens from
  1280x720 to 3440x1440): ring on the right waypoint 513, on the second or third best 5, arrow at the edge 418,
  only a thin ring 7, nothing 27, at a wrong place 0. At most 1 pixel off.
- Dragged and zoomed for about 10 minutes in all, fast, slow and with a swing: gone after 0.05 to 0.17 s (once
  0.25), back 0.25 s after it stands still (0.4 at most), never wrong while it stood still. The same
  with the drags, a zoom and the closing of the map in the tutorials.
- After M it shows 0.4 to 0.6 s after the map stands still; 0.9 s if the map was open before the round map.
- In the app on the invisible desktop: 30 checks (hide, lock, map closed, switch, saving, accounts, video lost
  or closed, closing, window styles, never active) and 19 of the setting and the round map in both
  languages at three sizes. That clicks go through was checked on the real screen with a 4x4 pixel mark.
- All earlier sets pass (76, 40, 39, 7, 28, 17, 20 and 15 checks) and their random runs. Eleven random runs
  with a map that opens, closes, moves and zooms: no errors, no ring wrong for longer than 0.08 s, gone
  within 0.02 s when not wanted, the overlay's lock never waited for longer than 0.2 s, memory, handles, GDI objects and threads steady.
- Cost, share of one core, on top of the rest: 1 to 2% in play, 3 to 6% in menus and scenes, 7 to 10% with the big map
  open, 25 to 30% while it is dragged, nothing with the round map closed.

## Not tested yet

- The ring in the running game: how the map looks at the farthest zoom, undiscovered regions, the icons
  while the map opens, and what the game itself does meanwhile. Also Windows display scaling.
- The hotkeys for "got it" and undo in the running game.
- The packaged app on a PC without Python, on Windows 10, and with other antivirus programs.
- The Genshin look in the real game: how it reads over moving scenes, and dragging a slider with Alt held.
- The video's character in the real game, next to the player's own arrow, and what it
  costs there.
- Bilibili above 360p (needs a login), and videos with the minimap in another corner.
- The video player in the real game: whether the game ever loses focus when the
  video opens or is clicked, and whether Alt plus a click works on the site's
  controls. Also on a second monitor and at display scaling other than 100%.

- How much the automatic refresh costs while the game runs.
- The big map on the surface, and in the running game.
- Real caves; only underwater has been checked with a real screenshot.
- Regions other than Liyue and Fontaine, other minimap zooms, and screens other than
  1920x1080.
- Whether the game reacts to clicks or drags on the overlay while Alt is held.
- First start with the new packages through `Paimon TV.bat` on the user's PC.
