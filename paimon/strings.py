"""Text that Python shows itself, in English and Simplified Chinese.

The page's text is in ui/strings.js. Errors for the page are sent by name (see
guide.py) and put into words there, so they change when the language does.
"""
LANGUAGES = ("en", "zh")

TEXT = {
    "en": {
        "running": "Paimon TV is already running.\nPress Alt+{key} if it is hidden.",
        "taken": "Another app already uses these hotkeys:",
        # hotkey actions, see config.KEYS
        "map": "map", "lock": "lock", "hide": "hide", "clearer": "clearer", "darker": "darker",
        "found": "round map: got it", "undo": "round map: undo",
        "play": "video: play / pause", "back": "video: 5 s back", "forward": "video: 5 s forward",
        "quieter": "video: quieter", "louder": "video: louder", "fill": "video: fill the window",
    },
    "zh": {
        "running": "Paimon TV 已经在运行。\n如果它被隐藏了，请按 Alt+{key}。",
        "taken": "这些快捷键已被其他程序占用：",
        "map": "地图", "lock": "锁定", "hide": "隐藏", "clearer": "更透明", "darker": "更暗",
        "found": "圆形地图：已获得", "undo": "圆形地图：撤销",
        "play": "视频：播放 / 暂停", "back": "视频：后退 5 秒", "forward": "视频：前进 5 秒",
        "quieter": "视频：音量减", "louder": "视频：音量加", "fill": "视频：画面铺满窗口",
    },
}

# Shown on the page of the video window, whose scripts are in video.py.
VIDEO = {
    "en": {"none": "No video on this page", "play": "Play", "pause": "Pause", "seconds": "s",
           "volume": "Volume", "locked": "Locked", "unlocked": "Unlocked",
           "barBack": "Back", "barMove": "Drag to move", "barClose": "Close the video"},
    "zh": {"none": "这个页面没有视频", "play": "播放", "pause": "暂停", "seconds": "秒",
           "volume": "音量", "locked": "已锁定", "unlocked": "已解锁",
           "barBack": "返回", "barMove": "拖动来移动", "barClose": "关闭视频"},
}


def text(language, name, **values):
    words = TEXT.get(language, TEXT["en"]).get(name) or TEXT["en"][name]
    return words.format(**values)


def taken_hotkeys(language, taken):
    """taken: (key, action) pairs that another app has."""
    lines = [f"Alt+{key} ({text(language, action)})" for key, action in taken]
    return "\n".join([text(language, "taken"), *lines])
