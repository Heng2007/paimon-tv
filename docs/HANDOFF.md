# Handoff: read this before editing

Notes for any AI agent working on this project. Agents on different sessions
often cannot message each other, so this file is how they stay in step.
Last updated: 2026-12-21.

## Rules

1. Run `git pull` before you start. Other agents may have the same folder
   (`C:\jobs\Paimon TV`) or repo open. If there are uncommitted changes you did
   not make, ask the user before touching them.
2. Commit and push every change to `main`. The user asked for this.
3. In the same commit, add an entry to [CHANGELOG.md](CHANGELOG.md), and update
   this file if anything here is no longer true.
4. Never read, hook, or inject into the game process, and never use a keyboard
   hook. Genshin Impact has anti-cheat. The overlay must stay an ordinary window
   that uses `RegisterHotKey`. Do not poll keys with `GetAsyncKeyState` either:
   the game runs as administrator, so Windows hides its key presses from us.
   Holding Alt to use the map was tried that way and did not work in the game.

## Goal

A neat, organized Windows overlay on top of Genshin Impact that shows useful
information, not just a video player. The video features were removed on purpose
at the user's request, so do not bring them back unless asked. The old code is in
commit `d3b694d`.

## Where things stand

The overlay has two views:

- **Glass menu**: dark glass with window buttons and one option, Oculus. The user
  tried clear glass and chose dark. New options go here as buttons.
- **Round map**: opened by Oculus. The glass disappears and a circle under the
  game's minimap shows all oculi. Clicks go through to the game until
  Alt+Up makes the map active: then scroll zooms, drag pans, and a back button
  shows. Alt+Up again, or clicking the game, gives the mouse back to the game. The user said not to worry about the player's location for now.

Ideas mentioned but not decided: marker choices other than oculi, a daily
checklist, resin timer, character builds.

| Hotkey | Action |
|---|---|
| Alt+Up | Glass: lock / unlock (locked = clicks go to the game). Map: use the map / back to the game |
| Alt+\ | Hide / show |
| Alt+- / Alt+= | Clearer / darker glass (0 to 100%, starts at 90%). Does nothing on the map |

## Code map

| File | Contents |
|---|---|
| `CLAUDE.md` | Points Claude agents to this file. Keep the notes here, not there. |
| `Paimon TV.bat` | Launcher. The first run creates the venv, then it starts `main.py`. |
| `main.py` | Entry point; allows only one running copy. |
| `paimon/config.py` | Hotkeys, paths, saved settings. |
| `paimon/overlay.py` | The window and the action behind each hotkey. |
| `paimon/hotkeys.py` | Registers and listens for global hotkeys. |
| `paimon/win32.py` | All ctypes / Windows API code. Keep it here. |
| `ui/` | The page shown in the overlay (HTML and CSS). |

- Stack: Python 3.11, pywebview 6.2.1 (WebView2). There are no other dependencies.
- The venv, settings and browser data are in `%USERPROFILE%\.video-overlay`, not
  in the repo. Set `OVERLAY_DATA` to use another data folder when testing.
- New hotkey: add the key to `KEYS` in `config.py` and the action to
  `self.actions` in `overlay.py`, under the same name.
- Glass: `win32.make_glass` plus a black form background makes the window
  transparent, and `ui/style.css` paints the dark glass. Anything the page does not
  paint shows the game, so text needs its own contrast over bright and dark scenes.
- There is no title bar. `ui/window.js` handles dragging (anywhere on empty glass),
  resizing (edges) and the minimize, maximize and close buttons, by calling the
  functions that `overlay.py` exposes. The user does not want a title bar band. Put `class="no-drag"` on content that needs its own
  mouse handling; buttons, links and inputs are already excluded.
- The map is the site's official embed in an iframe (`ui/map.js`), documented at
  https://genshin-impact-map.appsample.com/help/embed/. It has no public API, so
  do not use its private data servers. The iframe is hidden, not removed, when the
  map closes, so its place and zoom are kept. Its corner label is cropped on purpose.
- The circle's place and size are `MAP_CIRCLE` in `config.py`.
- While the map is open, `menu_rect` in `overlay.py` holds the glass's position.
- Hotkey actions run on the hotkey thread, not the UI thread.
- While locked, the overlay cannot be clicked, so anything needed during play
  must be readable at a glance or have a hotkey.
- `Paimon TV.bat` must keep CRLF line endings.

## Tested

On an invisible desktop, by posting hotkey messages: page loads, lock and unlock,
hide and show, darkness, always on top, settings saved on close, and move, resize,
minimize, maximize and close with simulated mouse events. Map: opening, turning
it on and off, zoom, the back button, and closing the app from the map. Focus
changes were simulated there.

On the real screen, with a tiny test window: `make_glass` shows what is behind.
The user's screenshot shows the see-through window working over the game.
The launcher starts `main.py`, seen running on the user's PC.

## Not tested yet

- Whether the overlay takes focus from the game on unlock. The check fails on the
  invisible desktop, which may only be a limit of that setup.
- Moving and resizing with a real mouse.
- Using the map with Alt+Up over the real game. Opening it there works.
