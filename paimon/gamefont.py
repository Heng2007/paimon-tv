"""The game's own font, if the game is installed on this PC.

It belongs to HoYoverse, so it is never copied or added to this project: main.py serves
it to the page straight from the game's folder. Only this file is read, never the
running game. Without it, the page uses the font in ui/fonts.
"""
import winreg
from pathlib import Path

PAGE_PATH = "fonts/game.ttf"  # what ui/style.css asks for; there is no such file in ui/
FILE = "zh-cn.ttf"  # it has the Latin letters too
FONTS = "StreamingAssets/MiHoYoSDKRes/HttpServerResources/font"
# Where the game's launcher (worldwide, China) says it installed the game.
LAUNCHERS = r"Software\Cognosphere\HYP\1_0\hk4e_global", r"Software\miHoYo\HYP\1_1\hk4e_cn"


def folder():
    """The folder with the font, or None."""
    for launcher in LAUNCHERS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, launcher) as key:
                game = Path(winreg.QueryValueEx(key, "GameInstallPath")[0])
        except OSError:
            continue
        for data in ("GenshinImpact_Data", "YuanShen_Data"):
            if (game / data / FONTS / FILE).is_file():
                return game / data / FONTS
    return None
