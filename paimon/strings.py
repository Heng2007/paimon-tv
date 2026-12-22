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
    },
    "zh": {
        "running": "Paimon TV 已经在运行。\n如果它被隐藏了，请按 Alt+{key}。",
        "taken": "这些快捷键已被其他程序占用：",
        "map": "地图", "lock": "锁定", "hide": "隐藏", "clearer": "更透明", "darker": "更暗",
    },
}


def text(language, name, **values):
    words = TEXT.get(language, TEXT["en"]).get(name) or TEXT["en"][name]
    return words.format(**values)


def taken_hotkeys(language, taken):
    """taken: (key, action) pairs that another app has."""
    lines = [f"Alt+{key} ({text(language, action)})" for key, action in taken]
    return "\n".join([text(language, "taken"), *lines])
