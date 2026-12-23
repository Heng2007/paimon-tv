# Paimon TV

**English** | [简体中文](README.zh-CN.md)

A guide for Travelers that floats above Genshin Impact on your PC. It shows where you are in Teyvat and
points you to the nearest oculus, chest or local specialty, and it plays a tutorial video next to
the game, so you never have to leave it.

Its menu is styled after the game's own Settings page, in English and Simplified Chinese.

## What it does

### Round map

A small round map appears right under the game's mini-map. It shows your character as a blue
arrow and the nearest thing you are looking for:

| In the menu | What it finds |
|---|---|
| **Oculus** | All types, from Anemoculi to Cryoculi |
| **Chests** | Common, Exquisite, Precious, Luxurious and Remarkable Chests |
| **Waypoints** | Teleport Waypoints, Statues of The Seven and Domains |
| **Shrines** | Shrines of Depths |
| **Puzzles** | Seelie, Time Trial Challenges, Elemental Monuments, Pressure Plates and more |
| **Ores** | The ore you pick, such as Crystal Chunks, Magical Crystal Chunks or Amethyst Lumps |
| **Specialties** | The local specialty you pick, by region, such as Cor Lapis or Qingxin |

- For ores and specialties it points to the nearest one. Zoom out to see every spot.
- All Teleport Waypoints, Statues of The Seven and Domains are on it too, so you always see where you can teleport.
- Underground and underwater areas are shown layer by layer, like in the game.
- Once you have taken something, press **Got it** and the map moves on to the next one. Undo takes that back.

### Tutorial videos

Copy the link of a video from YouTube, Bilibili or another site and press **Paste & play**.
The video plays in its own window above the game, with hotkeys for one hand.

If the video shows the game's mini-map, Paimon TV also finds **where the character in the video
is** and shows it on the round map as a yellow arrow.

### Where to teleport

With the round map open, open the game's own map (<kbd>M</kbd>). A ring marks the waypoint closest to the
character in the video, or without a video the one closest to what you are looking for. Arrows at the edge show
which way to drag the map if it is further away. You click it and teleport yourself: Paimon TV only shows where.
You can turn this off in **Settings > Display > Show waypoints**.

### Accounts and data

- Up to 10 accounts, each with its own name and its own list of what you have taken.
- The **Data** page lists how many of each type of oculus, chest, shrine and puzzle an account has.
  It counts what you marked as "Got it" in Paimon TV. It can't see your progress in the game.

## Install

Paimon TV needs Windows 11. Windows 10 may work but has not been tried.

There are two versions. They are the same app and share your settings and lists, so you can switch at
any time. Only one can run at once.

### The app (easiest)

Nothing else to install.

1. Download `Paimon-TV-….zip` from the [latest release](https://github.com/Heng2007/paimon-tv/releases/latest).
2. Right-click it, choose **Extract All**, and keep the files in the folder together.
3. Double-click **`Paimon TV.exe`** in the folder.

Windows may say that it protected your PC, because the app is not signed. If you got it from the page
above, choose **More info**, then **Run anyway**.

To update, download the new version and replace the folder.

### With Python

For those who want to read or change the code, or always have the newest version.

1. Install [Python 3.11](https://www.python.org/downloads/release/python-3119/), with the `py` launcher that its installer offers.
2. Download this repository (**Code → Download ZIP**) and unpack it, or clone it with Git.
3. Double-click **`Paimon TV.bat`**. The first start installs what it needs, which can take a few minutes.

To update, download it again or run `git pull`.

### The first start

The first time you open the round map, it downloads the map of Teyvat (about 55 MB). It does so again
after a game update that changes the map. Your settings and lists are kept when you update.

## How to use it

1. Start the game, then Paimon TV.
2. Hold <kbd>Alt</kbd> in the game to get the mouse cursor, and click what you want to find.
3. The round map opens and finds you. Hold <kbd>Alt</kbd> and move the mouse over it for its buttons:
   find me again, Got it, undo, zoom and back. Drag to look around.
4. If it can't find you, open the game's map (<kbd>M</kbd>) for a moment. It can find you there too.

In **Settings** (the gear) you can change the account, how often the map refreshes, how dark the
menu is, the keys for Got it and Undo, and the language.

### Hotkeys

| Keys | What they do |
|---|---|
| <kbd>Alt</kbd> + <kbd>`</kbd> | Open the round map / back to the menu |
| <kbd>Alt</kbd> + <kbd>.</kbd> | Got it: mark what the round map points to, and show the next one |
| <kbd>Alt</kbd> + <kbd>,</kbd> | Undo the last Got it, then the one before, and so on |
| <kbd>Alt</kbd> + <kbd>\\</kbd> | Hide / show everything |
| <kbd>Alt</kbd> + <kbd>↑</kbd> | Lock / unlock the menu. When locked, clicks go to the game |
| <kbd>Alt</kbd> + <kbd>-</kbd> / <kbd>=</kbd> | Make the menu clearer / darker |
| <kbd>Alt</kbd> + <kbd>↓</kbd> | Video: play / pause |
| <kbd>Alt</kbd> + <kbd>←</kbd> / <kbd>→</kbd> | Video: 5 seconds back / forward |
| <kbd>Alt</kbd> + <kbd>[</kbd> / <kbd>]</kbd> | Video: volume down / up |
| <kbd>Alt</kbd> + <kbd>'</kbd> | Video: fill the window |

You can pick other keys for Got it and Undo in **Settings > Keys**.

## What it can't do

- It covers Teyvat's main map, from Mondstadt to Snezhnaya. It does not work inside Domains or on
  separate maps such as Enkanomiya, The Chasm: Underground Mines or the Serenitea Pot.
- The game has to fill the screen, and its mini-map has to keep north at the top.
- It was tested at 1920x1080. Other screen sizes should work but have not been tried in the game.
- Open sea and plain sand look the same everywhere, so it may not find you there.
- The site's own full-screen button does nothing in the video window. Use <kbd>Alt</kbd> + <kbd>'</kbd> instead.

## Is it safe for my account?

Paimon TV looks at the picture on your screen, as a screenshot does. It does **not** read or change
the running game or its memory, and it does not press keys or click in the game for you. The only
game file it opens is the font, for its own menu, and it changes none.
Teleporting, fighting and collecting are always up to you.

It is not made or approved by HoYoverse, though, and nobody but HoYoverse can promise how they
see a third-party tool. Use it at your own risk.

## Your data

Everything is kept on your PC in `%USERPROFILE%\.video-overlay`: your settings, your lists, the map,
and the sign-ins of the video window. Paimon TV has no server of its own. After the first setup it goes online
only for the map, from HoYoverse's public interactive map, and for the websites of the videos you open.

To remove Paimon TV, either version, close it and delete its folder and `%USERPROFILE%\.video-overlay`.

## For developers

Python 3.11, [pywebview](https://pywebview.flowrl.com/) (WebView2), OpenCV and NumPy. Your position is found
by matching the mini-map with the world map, without a trained model.

`py -3.11 package/build.py` makes the packaged app.

- [docs/HANDOFF.md](docs/HANDOFF.md): how everything works, and the rules for changing it. Read it first.
- [docs/CHANGELOG.md](docs/CHANGELOG.md): every change, newest first.

## License

The code is under the [MIT License](LICENSE): you may use, change and share it, also in your own projects,
as long as you keep the license text with it. The Philosopher font has its own license, see below.

## Credits

Genshin Impact, its map, icons and names belong to HoYoverse. This is a fan project, and none of
the game's files are in this repository. If the game is installed, the menu uses the game's font from there;
otherwise it uses [Philosopher](ui/fonts/Philosopher-OFL.txt) (SIL Open Font License).
