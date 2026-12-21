"""Paimon TV: start the overlay (only one copy at a time)."""
import webview

from paimon import config, win32
from paimon.overlay import Overlay


def main():
    if not win32.claim_single_instance("VideoOverlaySingleInstance"):
        win32.message_box(
            f"Paimon TV is already running.\nPress Alt+{config.KEYS['hide']} if it is hidden.")
        return
    Overlay()
    webview.start(private_mode=False, storage_path=str(config.DATA / "browser"))


if __name__ == "__main__":
    main()
