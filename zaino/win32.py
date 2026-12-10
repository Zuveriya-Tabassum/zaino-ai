"""Windows window helpers for Zaino AI.

Tk sets "topmost" once. Some apps take the top later. These helpers put the
window back on top when that happens.
"""

import sys

WINDOWS = sys.platform.startswith("win")

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080


def _hwnd(window):
    import ctypes

    hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
    return hwnd or window.winfo_id()


def topmost(window):
    """Put the window above normal windows, again if another app went up."""
    if not WINDOWS:
        return
    try:
        import ctypes

        ctypes.windll.user32.SetWindowPos(
            _hwnd(window),
            HWND_TOPMOST,
            0,
            0,
            0,
            0,
            SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE,
        )
    except Exception:
        pass


def tool_window(window):
    """Keep the window out of the taskbar and the Alt-Tab list."""
    if not WINDOWS:
        return
    try:
        import ctypes

        hwnd = _hwnd(window)
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(
            hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW
        )
        ctypes.windll.user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_FRAMECHANGED
        )
    except Exception:
        pass
