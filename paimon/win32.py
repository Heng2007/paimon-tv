"""The Windows calls the overlay needs. All ctypes code lives here."""
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32")
dwmapi = ctypes.WinDLL("dwmapi")


class DWM_BLURBEHIND(ctypes.Structure):
    _fields_ = [("dwFlags", wintypes.DWORD), ("fEnable", wintypes.BOOL),
                ("hRgnBlur", wintypes.HANDLE), ("fTransitionOnMaximized", wintypes.BOOL)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


LONG_PTR = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
user32.SetLayeredWindowAttributes.argtypes = [
    wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.IsWindow.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.MonitorFromRect.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD]
user32.MonitorFromRect.restype = wintypes.HANDLE
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.MonitorFromWindow.restype = wintypes.HANDLE
user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateRectRgn.restype = wintypes.HANDLE
gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
dwmapi.DwmEnableBlurBehindWindow.argtypes = [wintypes.HWND, ctypes.POINTER(DWM_BLURBEHIND)]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE

GWL_EXSTYLE = -20
EX_LAYERED, EX_TRANSPARENT, EX_NOACTIVATE = 0x80000, 0x20, 0x08000000
LWA_ALPHA = 2
DWM_BB_ENABLE, DWM_BB_BLURREGION = 1, 2
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE = 1, 2, 4, 0x10
SW_HIDE, SW_SHOWNOACTIVATE, SW_MINIMIZE = 0, 4, 6
MONITOR_DEFAULTTONEAREST = 2
MOD_ALT, MOD_NOREPEAT, WM_HOTKEY = 1, 0x4000, 0x0312
MB_ICONINFORMATION = 0x40
ERROR_ALREADY_EXISTS = 183
VK_ALT = 0x12

VK = {
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28, "Home": 0x24,
    "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
    **{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
    **{f"F{n}": 0x6F + n for n in range(1, 13)},
}


# ---- App ----
def claim_single_instance(name):
    """False if another copy holds the name. Windows frees it when we exit."""
    kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


def message_box(text):
    user32.MessageBoxW(None, text, "Paimon TV", MB_ICONINFORMATION)


# ---- Window ----
def set_mouse(hwnd, click_through, can_focus):
    """click_through: the mouse goes to whatever is underneath.
    can_focus: clicking the window takes the keyboard from the game.
    """
    ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) | EX_LAYERED
    ex &= ~(EX_TRANSPARENT | EX_NOACTIVATE)
    if click_through:
        ex |= EX_TRANSPARENT
    if not can_focus:
        ex |= EX_NOACTIVATE
    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex)
    user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)  # layered windows need this to draw


def make_glass(hwnd):
    """Let whatever is behind show through wherever the window paints nothing.

    Blurring an empty region blurs nothing, but makes Windows respect the
    window's own transparency.
    """
    region = gdi32.CreateRectRgn(0, 0, -1, -1)
    blur = DWM_BLURBEHIND(DWM_BB_ENABLE | DWM_BB_BLURREGION, True, region, False)
    dwmapi.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(blur))
    gdi32.DeleteObject(region)


def raise_to_top(hwnd):
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)


def show(hwnd, visible):
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE if visible else SW_HIDE)


def minimize(hwnd):
    user32.ShowWindow(hwnd, SW_MINIMIZE)


def is_minimized(hwnd):
    return bool(user32.IsIconic(hwnd))


def get_monitor(hwnd, with_taskbar):
    """The window's monitor as a rect."""
    info = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    monitor = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    user32.GetMonitorInfoW(monitor, ctypes.byref(info))
    area = info.rcMonitor if with_taskbar else info.rcWork
    return [area.left, area.top, area.right, area.bottom]


def get_rect(hwnd):
    """[left, top, right, bottom], or None while minimized."""
    rect = wintypes.RECT()
    if user32.IsIconic(hwnd) or not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return [rect.left, rect.top, rect.right, rect.bottom]


def set_rect(hwnd, rect):
    """Move the window, unless that spot is no longer on any monitor."""
    if user32.MonitorFromRect(ctypes.byref(wintypes.RECT(*rect)), 0):
        left, top, right, bottom = rect
        user32.SetWindowPos(hwnd, None, left, top, right - left, bottom - top,
                            SWP_NOZORDER | SWP_NOACTIVATE)


def get_cursor():
    point = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y


def alt_is_down():
    return user32.GetAsyncKeyState(VK_ALT) < 0


def get_foreground():
    return user32.GetForegroundWindow()


def set_foreground(hwnd):
    if user32.IsWindow(hwnd):
        user32.SetForegroundWindow(hwnd)
