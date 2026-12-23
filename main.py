"""Paimon TV: start the overlay (only one copy at a time)."""
import functools

import bottle
import webview

from paimon import config, gamefont, strings, win32
from paimon.overlay import Overlay

# pywebview serves ui/ from here. It means to turn off caching but does not manage
# to, and then an updated app can show its old page. If that ever happens again,
# another port gets rid of whatever the browser kept.
PORT = 42173
send_file = functools.partial(bottle.static_file, headers={"Cache-Control": "no-store"})


def static_file(name, root, **options):
    if name == gamefont.PAGE_PATH and (fonts := gamefont.folder()):
        name, root = gamefont.FILE, str(fonts)
    return send_file(name, root=root, **options)


bottle.static_file = static_file
# A link that opens a new window (target=_blank) in the video window stays in that
# window. By default it would open the web browser, which would take the focus
# from the game.
webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False


def main():
    if not win32.claim_single_instance("VideoOverlaySingleInstance"):
        language = config.load_settings()["language"]
        win32.message_box(strings.text(language, "running", key=config.KEYS["hide"]))
        return
    Overlay()
    webview.start(private_mode=False, storage_path=str(config.DATA / "browser"), http_port=PORT)


if __name__ == "__main__":
    main()
