# Changelog

Every change to Paimon TV, newest first. Times are local (UTC-5).
Add an entry in the same commit as the change it describes.

## 2026-12-23

### 18:56 - Version 1.1.0
- A new `Paimon TV.exe` under Releases, with everything since 1.0.0: all waypoints on the round map, the ring around the one to teleport to, the hotkeys for "got it" and undo, and the faster look at the game's big map.

### 18:08 - Tidied up GitHub
- The five old branches are gone from GitHub. All of their work is in the main version, so nothing is lost.
- One line of code that nothing used was removed.

### 18:00 - Only one ring
- The game's own map (M) now shows only the yellow ring, around the waypoint closest to the video's character. The thinner rings, the arrows at the edge and the small yellow arrow are gone.
- Without a video there is no ring, also not on the round map; before, a cream one marked the waypoint closest to what the round map points to.
- If the waypoint is outside the visible part of the game's map, nothing shows there. The round map still shows all waypoints, with the ring around the one to take.

### 17:30 - The waypoints merged into main
- All waypoints on the round map, and the ring that shows on the game's own map where to teleport, are now part of the main version, next to the hotkeys for "got it" and undo.

### 17:15 - A hotkey for undo
- Alt+, takes back the last "got it", like the undo button, and the map says what came back. It can be changed in Settings, Keys, like the one for "got it": click its line, then the new key.
- Undo, with the key or the button, now goes back through everything you marked since the app started, not only the last one, and also after you switched to another kind of thing.

### 17:05 - A hotkey for "got it"
- Alt+. marks what the round map points to as "got it" and shows the next one, like the button with the tick, but without the mouse. The map says what was marked for two seconds; the undo button still takes it back.
- New section "Keys" in Settings: click another key on the drawn keyboard to use that one with Alt. If another app already has it, the page says so and the old key stays.
- It only works while the round map is open.

### 16:40 - All waypoints on the round map (branch `waypoint-travel`)
- The round map shows every teleport waypoint, Statue of The Seven and domain, with the game's own icons, not only the closest one. Zoomed far out they are dots, so they do not pile up.
- The one to teleport to has a ring in the same color as on the game's map: yellow for the video's character, cream without a video.
- Those that showed as locked on your game's map are gray.
- The switch in Settings, Display is now called "Show waypoints".

### 14:20 - Shows which waypoint to teleport to (branch `waypoint-travel`)
- With the round map open, open the game's own map (M): a yellow ring marks the waypoint closest to the video's character, exactly over its icon. Click it there and teleport as always; the app only shows where. Thinner rings mark the next best two, and a small yellow arrow the character itself.
- If that waypoint is outside the visible part, arrows at the edge show which way to drag the map: one, two or three for near, far and very far.
- Without a video, the ring (then cream) marks the waypoint closest to what the round map points to.
- Waypoints that show gray (locked) or not at all on your map are passed over, once they have been seen on it.
- While you drag or zoom, the rings go away, and come back about a quarter of a second after the map stands still. Where the app is not sure, such as over open sea, it shows nothing.
- The round map shows that waypoint too, as a small blue diamond, with its name under the other one.
- New switch "Nearest waypoint" in Settings, Display. It is on at first.

### 14:05 - The game's big map is read faster and more exactly (branch `waypoint-travel`)
- Finding you on the big map (M) takes about 0.1 s of work instead of 0.4 to 1.7 s, and the place is exact to about a pixel.
- A map that shows in the video window is no longer mistaken for the game's own.

### 12:59 - A second version that needs no Python (1.0.0)
- `Paimon TV.exe`: unpack the zip from Releases and start it. Nothing else to install. `Paimon TV.bat` stays for those who have Python; both share the same settings and lists.
- Raising the version number on `main` builds the app on GitHub and puts it under Releases.
- An icon of its own, and the licences of everything inside.
- The READMEs explain both ways to install.

### 12:48 - MIT license
- The code is now under the MIT License (`LICENSE`), and both READMEs say so. The Philosopher font keeps its own licence.

### 12:40 - README in English and Chinese
- What Paimon TV does, how to install and use it, the hotkeys and the limits, for players. `README.md` is in English and `README.zh-CN.md` in Simplified Chinese, each with the game's official terms.

### 12:12 - Names for accounts, and a Data page
- Accounts can have a name of your own: Settings, Account, "Change its name". You click the letters on the page, since the overlay never takes the keyboard from the game. Paste puts in a name you copied, such as a Chinese one. Saving an empty name brings the number back.
- The first page shows that name with a Data button, in place of "Account 1 · 12 found". "Things found" is gone from Settings.
- Data lists what the account has out of how many there are: all together, and each type of oculus, chest, shrine and puzzle. It counts what you marked as "got it" on the round map; the app can't see the game's own numbers.

### 11:58 - The video's character merged into main
- The yellow arrow for the character of the video, on the round map, is now part of the main version.
- Its "On the map" switch is a row on the Video page in the Genshin look, in English and Chinese.
- It works together with picking a specialty: zooming out still shows every spot, and the map stays where you put it while both arrows move.

### 11:43 - The Genshin look merged into main
- The look of the game's Settings, the game's lettering, the blurred see-through glass and the rounded corners are now part of the main version.

### 11:23 - Rounded corners (branch `genshin-ui`)
- The glass has the rounded corners of a Windows 11 window, like the game's launcher. Full screen stays square.

### 11:08 - Finds you by the pit of the Chasm
- Around the big pit of the Chasm the game's minimap has other colors than the downloaded map, so your arrow was never found there, not even after pressing M. When the colors do not fit, the app now compares only the lines (cliffs and paths).
- Places elsewhere that were too unclear before are found more often too.

### 10:45 - See-through, blurred glass like the game's (branch `genshin-ui`)
- The game now shows through the glass, blurred, as behind its own menus. The round map is unchanged.
- Darkness starts at 30% for everyone once, as the old values belonged to the nearly solid glass. The slider and Alt+- / Alt+= work as before.
- The glass has square corners.

### 00:35 - The game's own lettering, no white edge (branch `genshin-ui`)
- The glass uses the game's own font, in English and Chinese, read from the game installed on the PC. It is not copied into this project. Without the game, the earlier free font shows.
- Text sizes and letter spacing now match the game's Settings.
- The thin white line around the glass is gone.

### 00:10 - The look of the game's Settings (branch `genshin-ui`)
- Every page of the glass now looks like Genshin's own Settings: dark bar with a gold title, categories with small diamonds at the left, cream rows at the right, round buttons, and a white outline under the mouse.
- Map refresh is a slider: drag the diamond or click the line, and it stops at 0.5, 1, 2 or 5 s. The darkness of the glass is a slider too, and follows Alt+- and Alt+=.
- The account moved into Settings. The first page only shows which one is in use, in the corner where the game has the UID.
- Specialties have their regions at the left, like categories.
- Everything grows with the window, also to full screen. A narrow glass gets its categories on top.
- The round map's buttons are round and cream; they do the same as before, in the same places.
- Fixed: after the game took a button release, the next click or drag on the glass did nothing.

## 2026-12-22

### 23:52 - Settings, Chinese and picking a specialty merged into main
- The Settings page, English / 中文, and picking one specialty or ore are now part of the main version.

### 23:33 - Video player joined, in Chinese too (branch `second-language`)
- This branch now has everything from `main`: the video player, the cave fix and the minimize fix.
- The Video page, its messages and the short messages over the video follow the language chosen in Settings.

### 23:33 - Finds you in caves with another minimap zoom
- In some caves (such as the Extraction Research Center in Snezhnaya) the game zooms the minimap in a way the app did not know, so your arrow was only found after pressing M, and lost again right after. It now finds and follows you there.
- White icons on the minimap no longer get in the way.

### 23:03 - Fixed: glass coming back the size of the map
- Clicking minimize just as the map opened could bring the glass back as small as the map, and clicking close then could end the app. Both clicks are now ignored while the map is open.
- Fixed an error when a drag started just as the glass was minimized.

### 21:57 - See where the video's character is (branch video-tracker)
- While a video plays, the round map shows a second, yellow arrow where the character of the video is, next to your own blue one. It reads the minimap in the video's top left corner, also when the creator enlarged it.
- If they are outside the circle, small chevrons at its edge point the way: one is near, three is far. If you are close enough, the map zooms out to show both.
- The arrow fades while the video's minimap can't be read, and goes away when the video jumps far, changes or closes.
- When the video shows the game's big map, the place is read from that too.
- New "On the map" button on the Video page turns it on or off. It starts on.

### 20:28 - Video player merged into main
- The video window and its page on the glass are now part of the main version.

### 20:18 - Video has its own page (branch video-player)
- The first page of the glass only has one Video button now, so it is less crowded. Paste & play, Play last, Close video and the keys are on the page it opens.
- The keys are drawn as little keyboard keys instead of written as text.

### 18:28 - No Any button (branch `second-language`)
- Removed the Any choice from Specialties and Ores: you always pick one. If the app last showed the nearest of any, Alt+` shows oculi until you pick.

### 18:22 - Pick one specialty or ore (branch `second-language`)
- Specialties and Ores open a page with a button for each one, with its icon and its name in your language. Specialties are grouped by region. Any shows the nearest of all, as before.
- The round map shows the closest one. After zooming in or out it shows every spot of it; refresh and got it go back to only the closest.
- The choice is remembered, also for Alt+`. The map data updates once by itself.

### 17:50 - Video player (branch video-player)
- Copy a video link, then press Paste & play on the glass: the video plays in its own window on top of the game, so one screen is enough.
- YouTube, Bilibili and any page with a video. The site's own buttons work with the mouse (hold Alt in the game).
- Alt+Down play / pause, Alt+Left / Right 5 s back / forward, Alt+[ / ] volume, Alt+' video fills its window. They also work while the round map is open.
- With the mouse near the top of the video: back, move and close. Drag an edge to resize.
- Alt+\ hides the video too and pauses it, and plays it again when shown. The last link and the window's place are remembered.

### 17:40 - Chinese (branch `second-language`)
- New Settings page on the glass: the gear button at the top opens it, the arrow goes back. Map refresh moved there.
- Settings has a Language row: English or 中文 (Simplified Chinese). It switches at once, also while the round map is open, and is remembered.
- The first time, the app picks Chinese if Windows is in Chinese, otherwise English.
- Everything is translated: buttons, tooltips, map messages, account names (账号 1) and the app's message boxes. Game terms use the official Chinese names (神瞳, 宝箱, 地灵龛 ...).
- The round map shows the name of what the pin points to (for example 岩神瞳 or Geoculus) while the mouse is on it.
- The names in Chinese download once more after this update (a few seconds; the map pictures are kept).
- Fixed: a click in the moment the map opened could minimize or close the overlay, and the glass then came back the size of the map.

### 17:10 - One list per game account
- The glass has an Account row: switch with the arrows, add with +, remove with the bin (click it twice, a second apart).
- Each account has its own "got it" list, so several game accounts can share one PC. The list from before becomes Account 1.
- Accounts are named Account 1, 2 and so on, since the overlay can't take typing. Up to 10.

## 2026-12-21

### 16:21 - More things to find
- Added buttons beside Oculus: Chests, Waypoints, Shrines, Puzzles, Ores and Specialties. Each opens the round map with the nearest one.
- "Got it" is remembered for oculi, chests, shrines and puzzles. For waypoints, ores and specialties it skips that one until you close the app.
- Alt+` opens the map with whatever you chose last.
- Fixed: after an update, the app could still show its old page.

### 16:15 - Finds you on the game's big map
- When the minimap is not enough, press M in the game: the app reads your position from the big map and the round map jumps there.
- If it can't find you for a while, the round map says so and asks you to open the big map.

### 15:51 - Underground and underwater
- The app now finds you in caves and underwater too, using 312 layer maps, and the round map shows the layer you are on.
- An oculus on a different layer than you gets a small yellow badge.
- The map data downloads once more (about 30 MB extra). Maps from older game versions are deleted after an update.

### 15:34 - Fixed: never finding the player in some places
- The game zooms its minimap out in some places, such as the Court of Fontaine, and the app only knew the closer zoom. It now handles both.
- The refresh button also tries zooms that have not been seen yet.
- Searching the whole map is about twice as fast, and is retried every 10 seconds instead of 20.

### 15:22 - Setting for how often the map refreshes
- Added "Map refresh" to the glass: 0.5 s, 1 s, 2 s or 5 s. The choice is remembered; it starts at 2 s.
- Fixed: opening the map twice at almost the same moment could shrink the glass to the size of the map.
- The app reserves about 640 MB less memory.

### 15:13 - Map follows you every 2 seconds
- While the round map is open, your position and the nearest oculus update by themselves every 2 seconds.
- If it can't find you, your arrow fades and stays where you were last seen. It searches the whole map again at most every 20 seconds; the refresh button does it right away.
- If you drag or zoom, the view stays put until you press refresh or got it.
- Searching now uses at most two processor threads, to leave the rest to the game.

### 14:46 - Player position and nearest oculus
- The round map now shows where you are and the nearest oculus you have not found, instead of the embedded website with every oculus.
- Your position and direction are read from a screenshot of the game's minimap. The matching runs on your PC, and nothing is read from the game itself.
- New buttons: refresh, got it (shows the next oculus) and undo. Found oculi are remembered.
- The map (about 25 MB) downloads the first time, and again after game updates.
- `Paimon TV.bat` installs two more packages: OpenCV and NumPy.

### 14:25 - Map no longer sticks to the mouse
- The map moves only while the mouse button is held. It used to keep following the mouse if Alt was let go during a drag, or if the drag ended on one of the map's buttons.
- A map drag now stops when the cursor leaves the circle.

### 14:17 - Zoom buttons on the map
- Added - and + buttons to the circle, because the game's camera also zooms with the scroll wheel. Hold one to keep zooming.
- They show next to the back button while the mouse is on the map. The wheel still zooms the map as well.

### 14:10 - Overlay never takes focus from the game
- Using the glass or the map no longer makes the game minimize.
- The map works whenever the mouse is on it. In the game, hold Alt to get the cursor.
- New hotkey Alt+` opens the map and goes back to the glass. Alt+Up now only locks and unlocks the glass.
- The mouse is caught by an invisible window (`paimon/mouse.py`) that never becomes active.

### 14:02 - Map control moved to Alt+Up
- Holding Alt over the map did nothing while the game was in front, so it was removed.
- Alt+Up now switches the mouse to the map, and back to the game. Clicking the game also switches back.
- To return from the map to the glass, press Alt+Up and click the back button.

### 13:57 - Oculus map
- Added an Oculus button on the glass. It replaces the glass with a round map under the game's minimap, showing all eight kinds of oculus.
- Hold Alt with the mouse on the map to scroll to zoom, drag to move, or click the back button. Otherwise clicks go to the game.
- Alt+Up goes back from the map to the glass.

### 13:42 - Dark glass again, with window buttons
- The glass is the original dark color at 90%, still without the title bar.
- Added minimize and maximize next to close, in the top right corner while unlocked.
- Alt+- and Alt+= now make the glass clearer or darker (0 to 100%). The saved white tint is ignored.
- Alt+\ also brings back a minimized overlay.

### 13:09 - Removed the title bar
- The white band at the top is gone, locked or unlocked.
- Drag anywhere on the glass to move it, drag an edge or corner to resize it.
- A small close button in the top right corner shows while unlocked.
- There is no minimize or maximize button; Alt+\ hides the overlay.

### 13:06 - Clear glass instead of dark (`6d2ae96`)
- The window background is now transparent with a light white tint and a thin edge, instead of a dark window faded as a whole. Content drawn on it stays fully solid.
- Alt+- and Alt+= now change the white tint (0 to 60%, starts at 10%) instead of the whole window's opacity.
- The old saved opacity is ignored; the window position is kept.

### 13:04 - Added CLAUDE.md (`b3e506d`)
- It points Claude agents to [HANDOFF.md](HANDOFF.md) automatically.

### 13:03 - Added project docs (`cc203fb`)
- Added this changelog and [HANDOFF.md](HANDOFF.md), the notes for other AI agents.

### 13:03 - Stripped down to an empty overlay (`c58424f`)
- Removed all video features: play/pause, seek, volume, fill window, YouTube and Bilibili links, start page, on-screen messages.
- Removed their hotkeys. Lock, hide and opacity remain.
- Split the single `overlay.py` into `main.py`, the `paimon/` package and `ui/`.
- `Paimon TV.bat` now starts `main.py`.
- If another app already uses a hotkey, a message box now says so. This used to be shown on the start page.

### 12:36 - First version (`d3b694d`)
- Always-on-top video overlay for watching guides while playing, controlled by global hotkeys.
