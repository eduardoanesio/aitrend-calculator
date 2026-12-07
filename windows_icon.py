"""Load ICO handles at the window DPI, bypassing Tk PNG scaling."""
import ctypes
from ctypes import wintypes


def icon_dimensions(handle):
    class IconInfo(ctypes.Structure):
        _fields_ = [("is_icon", wintypes.BOOL), ("x", wintypes.DWORD), ("y", wintypes.DWORD),
                    ("mask", wintypes.HBITMAP), ("color", wintypes.HBITMAP)]
    class Bitmap(ctypes.Structure):
        _fields_ = [("type", wintypes.LONG), ("width", wintypes.LONG), ("height", wintypes.LONG),
                    ("stride", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD),
                    ("pixels", ctypes.c_void_p)]
    user = ctypes.WinDLL("user32", use_last_error=True)
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    user.GetIconInfo.restype = wintypes.BOOL
    gdi.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
    gdi.GetObjectW.restype = ctypes.c_int
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi.DeleteObject.restype = wintypes.BOOL
    info = IconInfo()
    if not user.GetIconInfo(handle, ctypes.byref(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        bitmap = Bitmap()
        if not gdi.GetObjectW(info.color or info.mask, ctypes.sizeof(bitmap), ctypes.byref(bitmap)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (bitmap.width, bitmap.height if info.color else bitmap.height // 2)
    finally:
        for obj in (info.color, info.mask):
            if obj:
                gdi.DeleteObject(obj)


class WindowsIcon:
    def __init__(self, window, path):
        self.window, self.path = window, str(path)
        self.handles = []
        self.current = None
        self.details = {}
        self.api = ctypes.WinDLL("user32", use_last_error=True)
        self.api.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.api.GetAncestor.restype = wintypes.HWND
        self.api.GetDpiForWindow.argtypes = [wintypes.HWND]
        self.api.GetDpiForWindow.restype = wintypes.UINT
        self.api.GetSystemMetricsForDpi.argtypes = [ctypes.c_int, wintypes.UINT]
        self.api.GetSystemMetricsForDpi.restype = ctypes.c_int
        self.api.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.api.LoadImageW.restype = wintypes.HANDLE
        self.api.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        self.api.SendMessageW.restype = ctypes.c_ssize_t
        self.api.DestroyIcon.argtypes = [wintypes.HANDLE]
        self.api.DestroyIcon.restype = wintypes.BOOL

    def apply(self):
        hwnd = self.api.GetAncestor(self.window.winfo_id(), 2) or self.window.winfo_id()  # GA_ROOT
        dpi = self.api.GetDpiForWindow(hwnd) or 96
        small = (self.api.GetSystemMetricsForDpi(49, dpi), self.api.GetSystemMetricsForDpi(50, dpi))  # SM_CXSMICON/SM_CYSMICON
        large = (self.api.GetSystemMetricsForDpi(11, dpi), self.api.GetSystemMetricsForDpi(12, dpi))  # SM_CXICON/SM_CYICON
        if self.current == (hwnd, dpi, small, large):
            return self.details
        handles = []
        for width, height in (small, large):
            handle = self.api.LoadImageW(None, self.path, 1, width, height, 16)  # IMAGE_ICON, LR_LOADFROMFILE
            if not handle:
                for loaded in handles:
                    self.api.DestroyIcon(loaded)
                raise ctypes.WinError(ctypes.get_last_error())
            handles.append(handle)
        for kind, handle in enumerate(handles):
            self.api.SendMessageW(hwnd, 128, kind, handle)  # WM_SETICON (ICON_SMALL=0, ICON_BIG=1)
        self.close()
        self.handles = handles
        self.current = (hwnd, dpi, small, large)
        self.details = {"dpi": dpi, "small": small, "large": large,
                        "loaded_small": icon_dimensions(handles[0]), "loaded_large": icon_dimensions(handles[1])}
        return self.details

    def close(self):
        for handle in self.handles:
            self.api.DestroyIcon(handle)
        self.handles = []
