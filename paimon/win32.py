"""The Windows calls the overlay needs. All ctypes code lives here."""
import ctypes
import struct
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")


class DWM_BLURBEHIND(ctypes.Structure):
    _fields_ = [("dwFlags", wintypes.DWORD), ("fEnable", wintypes.BOOL),
                ("hRgnBlur", wintypes.HANDLE), ("fTransitionOnMaximized", wintypes.BOOL)]


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                ("GradientColor", wintypes.DWORD), ("AnimationId", wintypes.DWORD)]


class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [("Attrib", ctypes.c_int), ("pvData", ctypes.c_void_p), ("cbData", ctypes.c_size_t)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", wintypes.BYTE), ("BlendFlags", wintypes.BYTE),
                ("SourceConstantAlpha", wintypes.BYTE), ("AlphaFormat", wintypes.BYTE)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


LONG_PTR = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LONG_PTR, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HANDLE), ("hIcon", wintypes.HANDLE),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class TRACKMOUSEEVENT(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("hwndTrack", wintypes.HWND), ("dwHoverTime", wintypes.DWORD)]


user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LONG_PTR]
user32.SetWindowLongPtrW.restype = LONG_PTR
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
user32.SetLayeredWindowAttributes.argtypes = [
    wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.MonitorFromRect.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD]
user32.MonitorFromRect.restype = wintypes.HANDLE
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.MonitorFromWindow.restype = wintypes.HANDLE
user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
kernel32.GetUserDefaultUILanguage.restype = wintypes.WORD
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASS)]
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD] + [ctypes.c_int] * 4 + [
    wintypes.HWND, wintypes.HANDLE, wintypes.HANDLE, ctypes.c_void_p]
user32.CreateWindowExW.restype = wintypes.HWND
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LONG_PTR
dwmapi.DwmSetWindowAttribute.argtypes = [
    wintypes.HWND, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
user32.SetWindowCompositionAttribute.argtypes = [
    wintypes.HWND, ctypes.POINTER(WINDOWCOMPOSITIONATTRIBDATA)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.SetCapture.argtypes = [wintypes.HWND]
user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
user32.TrackMouseEvent.argtypes = [ctypes.POINTER(TRACKMOUSEEVENT)]
user32.LoadCursorW.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
user32.LoadCursorW.restype = wintypes.HANDLE
user32.SetCursor.argtypes = [wintypes.HANDLE]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HANDLE
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.argtypes = [
    wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
    wintypes.HANDLE, wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HANDLE
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
gdi32.SelectObject.restype = wintypes.HANDLE
gdi32.BitBlt.argtypes = [wintypes.HDC] + [ctypes.c_int] * 4 + [wintypes.HDC] + [ctypes.c_int] * 2 + [wintypes.DWORD]
gdi32.StretchBlt.argtypes = [
    wintypes.HDC] + [ctypes.c_int] * 4 + [wintypes.HDC] + [ctypes.c_int] * 4 + [wintypes.DWORD]
gdi32.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
user32.UpdateLayeredWindow.argtypes = [
    wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT), ctypes.POINTER(wintypes.SIZE),
    wintypes.HDC, ctypes.POINTER(wintypes.POINT), wintypes.COLORREF,
    ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.CreateEllipticRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateEllipticRgn.restype = wintypes.HANDLE
gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateRectRgn.restype = wintypes.HANDLE
gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
gdi32.GetStockObject.argtypes = [ctypes.c_int]
gdi32.GetStockObject.restype = wintypes.HANDLE
dwmapi.DwmEnableBlurBehindWindow.argtypes = [wintypes.HWND, ctypes.POINTER(DWM_BLURBEHIND)]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]

GWL_EXSTYLE = -20
EX_LAYERED, EX_TRANSPARENT, EX_NOACTIVATE = 0x80000, 0x20, 0x08000000
EX_TOPMOST, EX_TOOLWINDOW, WS_POPUP = 0x8, 0x80, 0x80000000
WM_SETCURSOR, WM_MOUSEACTIVATE, WM_MOUSEMOVE, WM_MOUSELEAVE = 0x20, 0x21, 0x200, 0x2A3
WM_LBUTTONDOWN, WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_MOUSEWHEEL = 0x201, 0x202, 0x203, 0x20A
WM_CAPTURECHANGED, MK_LBUTTON = 0x215, 1
WM_SHOWWINDOW = 0x18
MA_NOACTIVATE, TME_LEAVE = 3, 2
LWA_ALPHA = 2
DWM_BB_ENABLE, DWM_BB_BLURREGION = 1, 2
DWMWA_WINDOW_CORNER_PREFERENCE, DWMWA_BORDER_COLOR = 33, 34
DWMWCP_DONOTROUND, DWMWCP_ROUND, DWMWA_COLOR_NONE = 1, 2, 0xFFFFFFFE
WCA_ACCENT_POLICY, ACCENT_ENABLE_BLURBEHIND, BLACK_BRUSH = 19, 3, 4
HWND_TOPMOST = -1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE = 1, 2, 4, 0x10
SW_HIDE, SW_SHOWNOACTIVATE, SW_SHOWMINNOACTIVE = 0, 4, 7
MONITOR_DEFAULTTONEAREST = 2
MOD_ALT, MOD_NOREPEAT, WM_HOTKEY, WM_APP = 1, 0x4000, 0x0312, 0x8000
MB_ICONINFORMATION = 0x40
ERROR_ALREADY_EXISTS = 183
LANG_CHINESE = 0x04  # primary language id
SRCCOPY, COLORONCOLOR = 0x00CC0020, 3
ULW_ALPHA, AC_SRC_ALPHA = 2, 1
CF_UNICODETEXT = 13

VK = {
    "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28, "Home": 0x24,
    "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF,
    "`": 0xC0, "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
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


def windows_is_chinese():
    """Whether Windows shows its menus in Chinese (any kind)."""
    return kernel32.GetUserDefaultUILanguage() & 0x3FF == LANG_CHINESE


def get_clipboard_text():
    """The text on the clipboard, or "" if there is none (only reads it)."""
    for _ in range(10):  # another app may have it open for a moment
        if user32.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        pointer = kernel32.GlobalLock(handle) if handle else None
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


# ---- Window ----
def make_untouchable(hwnd):
    """The mouse passes through, and the window never becomes the active one."""
    ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex | EX_LAYERED | EX_TRANSPARENT | EX_NOACTIVATE)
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
    user32.ShowWindow(hwnd, SW_SHOWMINNOACTIVE)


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


def get_scale(hwnd):
    """1.0 at 100% display scaling, 1.5 at 150%."""
    return user32.GetDpiForWindow(hwnd) / 96


# ---- Screen ----
def create_bitmap(screen, width, height):
    """(memory, bitmap, address of its BGRA bytes, top row first, what to select again in the end)"""
    header = struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateDIBSection(screen, header, 0, ctypes.byref(bits), None, 0)
    return memory, bitmap, bits, gdi32.SelectObject(memory, bitmap)


def screenshot(rect):
    """What the screen shows inside rect, as raw BGRA bytes, top row first."""
    return small_screenshot(rect, rect[2] - rect[0], rect[3] - rect[1])


def small_screenshot(rect, width, height):
    """The same, made this small by leaving out pixels. Faster, and enough to see
    whether anything has changed.
    """
    left, top, right, bottom = rect
    screen = user32.GetDC(None)
    memory, bitmap, bits, previous = create_bitmap(screen, width, height)
    try:
        if (width, height) == (right - left, bottom - top):
            copied = gdi32.BitBlt(memory, 0, 0, width, height, screen, left, top, SRCCOPY)
        else:
            gdi32.SetStretchBltMode(memory, COLORONCOLOR)
            copied = gdi32.StretchBlt(memory, 0, 0, width, height,
                                      screen, left, top, right - left, bottom - top, SRCCOPY)
        if not copied:
            raise ctypes.WinError(ctypes.get_last_error())
        gdi32.GdiFlush()
        return ctypes.string_at(bits, width * height * 4)
    finally:
        gdi32.SelectObject(memory, previous)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)


# ---- Mouse catcher window (used by mouse.py) ----
def create_catcher_window(proc, class_name):
    """A window too faint to see that gets the mouse but never becomes active.

    Each catcher needs its own class_name: a class keeps the proc it was first
    registered with.
    """
    module = kernel32.GetModuleHandleW(None)
    user32.RegisterClassW(ctypes.byref(WNDCLASS(
        lpfnWndProc=proc, hInstance=module, lpszClassName=class_name)))
    hwnd = user32.CreateWindowExW(
        EX_LAYERED | EX_NOACTIVATE | EX_TOPMOST | EX_TOOLWINDOW, class_name, None,
        WS_POPUP, 0, 0, 1, 1, None, None, module, None)
    user32.SetLayeredWindowAttributes(hwnd, 0, 1, LWA_ALPHA)  # at 0 it would get no clicks
    return hwnd


# ---- Blur window (used by blur.py) ----
def create_blur_window(proc, class_name):
    """A window that shows what is behind it, blurred, and never gets the mouse.

    SetWindowCompositionAttribute is not documented by Microsoft, but widely used. The
    documented backdrops turn to a plain colour in a window that is not active.
    """
    module = kernel32.GetModuleHandleW(None)
    user32.RegisterClassW(ctypes.byref(WNDCLASS(  # black shows as fully transparent
        lpfnWndProc=proc, hInstance=module, lpszClassName=class_name,
        hbrBackground=gdi32.GetStockObject(BLACK_BRUSH))))
    hwnd = user32.CreateWindowExW(
        EX_LAYERED | EX_TRANSPARENT | EX_NOACTIVATE | EX_TOPMOST | EX_TOOLWINDOW, class_name, None,
        WS_POPUP, 0, 0, 1, 1, None, None, module, None)
    user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
    policy = ACCENT_POLICY(ACCENT_ENABLE_BLURBEHIND, 0, 0, 0)
    user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(WINDOWCOMPOSITIONATTRIBDATA(
        WCA_ACCENT_POLICY, ctypes.addressof(policy), ctypes.sizeof(policy))))
    return hwnd


def round_corners(hwnd, rounded):
    """By Windows 11 itself, 8 px at 100% scaling. Windows 10 keeps them square."""
    for name, value in ((DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND if rounded else DWMWCP_DONOTROUND),
                        (DWMWA_BORDER_COLOR, DWMWA_COLOR_NONE)):  # else it draws a light edge
        dwmapi.DwmSetWindowAttribute(hwnd, name, ctypes.byref(wintypes.DWORD(value)), 4)


def place_under(hwnd, above, rect):
    left, top, right, bottom = rect
    user32.SetWindowPos(hwnd, above, left, top, right - left, bottom - top, SWP_NOACTIVATE)


# ---- The ring on the game's map (used by ring.py) ----
def create_mark_window(proc, class_name):
    """A window that is only the picture given to draw_mark(). The mouse goes through."""
    module = kernel32.GetModuleHandleW(None)
    user32.RegisterClassW(ctypes.byref(WNDCLASS(  # fails, without harm, for all but the first
        lpfnWndProc=proc, hInstance=module, lpszClassName=class_name)))
    return user32.CreateWindowExW(
        EX_LAYERED | EX_TRANSPARENT | EX_NOACTIVATE | EX_TOPMOST | EX_TOOLWINDOW, class_name, None,
        WS_POPUP, 0, 0, 1, 1, None, None, module, None)


def draw_mark(hwnd, left, top, width, height, pixels):
    """pixels: BGRA bytes, top row first, with the colors already multiplied by the alpha."""
    screen = user32.GetDC(None)
    memory, bitmap, bits, previous = create_bitmap(screen, width, height)
    try:
        ctypes.memmove(bits, pixels, width * height * 4)
        user32.UpdateLayeredWindow(
            hwnd, screen, ctypes.byref(wintypes.POINT(left, top)), ctypes.byref(wintypes.SIZE(width, height)),
            memory, ctypes.byref(wintypes.POINT(0, 0)), 0,
            ctypes.byref(BLENDFUNCTION(0, 0, 255, AC_SRC_ALPHA)), ULW_ALPHA)
    finally:
        gdi32.SelectObject(memory, previous)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(None, screen)


def message_loop():
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.DispatchMessageW(ctypes.byref(msg))


def set_shape(hwnd, width, height, is_round):
    """Windows owns the region afterwards, so it is not deleted here."""
    region = gdi32.CreateEllipticRgn(0, 0, width + 1, height + 1) if is_round else None
    user32.SetWindowRgn(hwnd, region, False)


def notify_on_leave(hwnd):
    user32.TrackMouseEvent(ctypes.byref(TRACKMOUSEEVENT(
        ctypes.sizeof(TRACKMOUSEEVENT), TME_LEAVE, hwnd, 0)))


def set_cursor(cursor_id):
    user32.SetCursor(user32.LoadCursorW(None, cursor_id))
