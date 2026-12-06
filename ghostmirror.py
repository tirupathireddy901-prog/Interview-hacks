import os
import sys
import re
import math
import json
import platform
import time
import shutil
import subprocess
import ctypes
from PySide6.QtCore import Qt, QTimer, Signal, QRectF, QPoint
from PySide6.QtGui import QAction, QIcon, QPainter, QColor, QPainterPath, QRegion
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QCheckBox, QSpinBox, QMessageBox,
    QGroupBox, QFormLayout, QSlider, QLineEdit, QScrollArea, QSystemTrayIcon, QMenu, QStyle,
    QDialog, QPlainTextEdit, QTabWidget, QFrame
)

APP_NAME = "GhostMirror v0.27"

# Black & white theme. Colours below are the only palette: #0a0a0a / #121212 surfaces, #f5f5f5 ink.
APP_QSS = """
QMainWindow, QDialog, QWidget#page { background:#0a0a0a; }
QWidget { color:#f5f5f5; font-family:"Segoe UI Variable","Segoe UI",sans-serif; font-size:13px; }
QLabel, QCheckBox { background:transparent; }
QLabel#title { font-size:24px; font-weight:800; }
QLabel#muted { color:#8a8a8a; font-size:11px; }
QLabel#cardtitle { color:#8a8a8a; font-size:10px; font-weight:800; }
QFrame#card { background:#121212; border:1px solid #232323; border-radius:14px; }
QFrame#card QLabel { border:0; }
QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; border:0; }
QTabWidget::pane { border:0; border-top:1px solid #1f1f1f; }
QTabBar { background:transparent; }
QTabBar::tab { background:transparent; color:#6f6f6f; padding:10px 6px; border:0;
               border-bottom:2px solid transparent; font-weight:700; font-size:12px; }
QTabBar::tab:selected { color:#ffffff; border-bottom:2px solid #ffffff; }
QTabBar::tab:hover:!selected { color:#c8c8c8; }
QPushButton { background:#181818; color:#f5f5f5; border:1px solid #2c2c2c; border-radius:10px;
              padding:9px 12px; font-weight:600; }
QPushButton:hover { background:#222222; border-color:#444444; }
QPushButton:pressed { background:#2c2c2c; }
QPushButton:disabled { background:#101010; color:#555555; border-color:#1c1c1c; }
QPushButton:checked { background:#f5f5f5; color:#0a0a0a; border-color:#f5f5f5; }
QPushButton[kind="primary"] { background:#f5f5f5; color:#0a0a0a; border:1px solid #f5f5f5; font-weight:800; }
QPushButton[kind="primary"]:hover { background:#d6d6d6; border-color:#d6d6d6; }
QPushButton[kind="primary"]:pressed { background:#bdbdbd; }
QPushButton[kind="primary"]:disabled { background:#2a2a2a; color:#777777; border-color:#2a2a2a; }
QLineEdit, QPlainTextEdit, QComboBox { background:#0d0d0d; color:#f5f5f5; border:1px solid #2c2c2c;
              border-radius:9px; padding:7px 10px; min-height:20px; selection-background-color:#f5f5f5;
              selection-color:#0a0a0a; }
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border:1px solid #f5f5f5; }
QComboBox QAbstractItemView { background:#121212; color:#f5f5f5; border:1px solid #2c2c2c; outline:0;
              selection-background-color:#f5f5f5; selection-color:#0a0a0a; padding:4px; }
QCheckBox { spacing:10px; min-height:26px; }
QCheckBox::indicator { width:18px; height:18px; border-radius:5px; border:1px solid #4a4a4a; background:#0d0d0d; }
QCheckBox::indicator:hover { border-color:#bbbbbb; }
QCheckBox::indicator:checked { background:#f5f5f5; border:1px solid #f5f5f5; }
QSlider::groove:horizontal { height:4px; background:#2a2a2a; border-radius:2px; }
QSlider::sub-page:horizontal { background:#f5f5f5; border-radius:2px; }
QSlider::handle:horizontal { background:#ffffff; width:16px; height:16px; margin:-6px 0; border-radius:8px; }
QScrollBar:vertical { background:transparent; width:8px; margin:2px; }
QScrollBar::handle:vertical { background:#2f2f2f; border-radius:3px; min-height:30px; }
QScrollBar::handle:vertical:hover { background:#4a4a4a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; }
QToolTip { background:#f5f5f5; color:#0a0a0a; border:0; padding:5px 8px; }
QMessageBox { background:#0a0a0a; }
"""
PREVIEW_TITLE = "GhostMirror Phone Preview"

# Folder that holds the app: next to GhostMirror.exe when frozen, else next to the .py.
# Settings, logs and saved volumes live here (NOT in PyInstaller's temp folder).
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    base = getattr(sys, "_MEIPASS", APP_DIR)
    return os.path.join(base, name)


def find_tool(name):
    """adb / scrcpy: first next to the app (scrcpy\\, tools\\, platform-tools\\), then PATH."""
    exe = name + (".exe" if sys.platform == "win32" else "")
    for folder in (APP_DIR, os.path.join(APP_DIR, "scrcpy"), os.path.join(APP_DIR, "tools"),
                   os.path.join(APP_DIR, "platform-tools")):
        candidate = os.path.join(folder, exe)
        if os.path.isfile(candidate):
            return candidate
    return shutil.which(name)

# name -> (max-size, bitrate, fps) for USB and for Wi-Fi (lighter stream = lower delay)
PROFILES = [
    ("Lowest latency (fastest)",  {"usb": ("960", "6M", 60),   "wifi": ("800", "4M", 60)}),
    ("Gaming (smooth 60 fps)",    {"usb": ("1280", "10M", 60), "wifi": ("1024", "6M", 60)}),
    ("Balanced",                  {"usb": ("1280", "8M", 60),  "wifi": ("1024", "5M", 60)}),
    ("Reading (sharp text)",      {"usb": ("1920", "12M", 30), "wifi": ("1440", "8M", 30)}),
    ("Battery saver",             {"usb": ("800", "3M", 30),   "wifi": ("720", "2M", 24)}),
    ("Original resolution",       {"usb": (None, "16M", 60),   "wifi": (None, "8M", 60)}),
]

CORNER_RADIUS = 40          # logical px, fixed
RIM_WIDTH = 3               # logical px, thin black rim that gives smooth edges
PHONE_DIAGONAL_IN = 6.83    # default overlay = real size of a 6.83-inch phone screen
# Android audio streams silenced by "MUTE PHONE SPEAKER" (alarm is left alone)
PHONE_STREAMS = {"media": 3, "ring": 2, "notification": 5, "system": 1}

# SetWindowDisplayAffinity values
WDA_NONE = 0x00000000
WDA_MONITOR = 0x00000001            # legacy: window appears BLACK in captures
WDA_EXCLUDEFROMCAPTURE = 0x00000011  # window is invisible in captures (Win10 2004+)


def apply_scrcpy_taskbar_style():
    """Remove only scrcpy's taskbar button; keep its preview window visible."""
    if sys.platform != "win32":
        return
    title = PREVIEW_TITLE
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, title)
    if not hwnd:
        return
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_APPWINDOW = 0x00040000
    SWP_NOSIZE = 0x0001
    SWP_NOMOVE = 0x0002
    SWP_NOZORDER = 0x0004
    SWP_FRAMECHANGED = 0x0020

    get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
    set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
    get_long.restype = ctypes.c_ssize_t
    get_long.argtypes = [ctypes.c_void_p, ctypes.c_int]
    set_long.restype = ctypes.c_ssize_t
    set_long.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]

    ex_style = get_long(hwnd, GWL_EXSTYLE)
    new_style = (ex_style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
    if new_style != ex_style:
        set_long(hwnd, GWL_EXSTYLE, new_style)
        user32.SetWindowPos(
            hwnd, None, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
        )



def _user32():
    user32 = ctypes.windll.user32
    user32.SetWindowDisplayAffinity.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    user32.SetWindowDisplayAffinity.restype = ctypes.c_int
    return user32


def set_capture_protection(hwnd, enabled):
    """Exclude (or restore) a window of THIS process from screen capture.

    WDA_EXCLUDEFROMCAPTURE: window is completely absent from screenshots,
    screen recording and screen sharing (Win10 build 19041+). On older
    Windows it falls back to WDA_MONITOR (shows as a black box).
    Windows only allows this for windows owned by the calling process.
    Returns (ok, mode_name).
    """
    if sys.platform != "win32" or not hwnd:
        return False, "unsupported"
    user32 = _user32()
    if not enabled:
        return bool(user32.SetWindowDisplayAffinity(int(hwnd), WDA_NONE)), "off"
    if user32.SetWindowDisplayAffinity(int(hwnd), WDA_EXCLUDEFROMCAPTURE):
        return True, "EXCLUDEFROMCAPTURE"
    if user32.SetWindowDisplayAffinity(int(hwnd), WDA_MONITOR):
        return True, "MONITOR (black box fallback)"
    return False, "failed"


def find_preview_hwnd():
    if sys.platform != "win32":
        return 0
    return _user32().FindWindowW(None, PREVIEW_TITLE) or 0


def embed_window(child_hwnd, parent_hwnd, width, height, y=0):
    """Re-parent a foreign window (scrcpy) into our own host window."""
    user32 = ctypes.windll.user32
    get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
    set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
    get_long.restype = ctypes.c_ssize_t
    get_long.argtypes = [ctypes.c_void_p, ctypes.c_int]
    set_long.restype = ctypes.c_ssize_t
    set_long.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetParent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    user32.MoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_int]

    GWL_STYLE, GWL_EXSTYLE = -16, -20
    WS_CHILD, WS_VISIBLE = 0x40000000, 0x10000000
    WS_POPUP, WS_CAPTION, WS_THICKFRAME = 0x80000000, 0x00C00000, 0x00040000
    WS_SYSMENU, WS_MINBOX, WS_MAXBOX = 0x00080000, 0x00020000, 0x00010000
    WS_EX_APPWINDOW, WS_EX_TOOLWINDOW = 0x00040000, 0x00000080

    user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.ShowWindow(child_hwnd, 0)   # SW_HIDE: makes Windows drop the taskbar button

    style = get_long(child_hwnd, GWL_STYLE)
    style &= ~(WS_POPUP | WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINBOX | WS_MAXBOX)
    style |= WS_CHILD | WS_VISIBLE
    set_long(child_hwnd, GWL_STYLE, style)
    ex = get_long(child_hwnd, GWL_EXSTYLE)
    set_long(child_hwnd, GWL_EXSTYLE, (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)
    user32.SetParent(child_hwnd, int(parent_hwnd))
    user32.MoveWindow(child_hwnd, 0, y, width, height, 1)
    user32.ShowWindow(child_hwnd, 5)   # SW_SHOW (now a child, so no taskbar button)


def resize_child(child_hwnd, width, height, y=0):
    if sys.platform == "win32" and child_hwnd:
        user32 = ctypes.windll.user32
        user32.MoveWindow.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, ctypes.c_int]
        user32.MoveWindow(child_hwnd, 0, y, width, height, 1)


def is_wifi_serial(serial):
    """adb serials of wireless devices: 'ip:port' or 'adb-XXXX._adb-tls-connect._tcp'."""
    return bool(serial) and (":" in serial or serial.startswith("adb-") or "_adb-tls" in serial)


def dwm_no_round(hwnd):
    """Stop Windows 11 from adding its own (smaller) rounding to our windows."""
    if sys.platform == "win32":
        try:
            pref = ctypes.c_int(1)   # DWMWCP_DONOTROUND
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(int(hwnd)), 33, ctypes.byref(pref), 4)
        except Exception:
            pass


class DragHandle(QWidget):
    """Small pill at the top of the overlay: drag it to move the phone screen."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.off = None
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.SizeAllCursor)
        self.resize(64, 14)

    def place(self):
        self.move(self.host.x() + (self.host.width() - self.width()) // 2, self.host.y() + 8)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 150))
        p.drawRoundedRect(self.rect().adjusted(0, 3, 0, -3), 4, 4)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.off = event.globalPosition().toPoint() - self.host.pos()

    def mouseMoveEvent(self, event):
        if self.off is not None:
            self.host.move(event.globalPosition().toPoint() - self.off)

    def mouseReleaseEvent(self, event):
        self.off = None


class ResizeHandle(QWidget):
    """Pill at the bottom of the overlay: drag up/down to stretch the screen height.
    The width follows so the phone keeps its exact shape (no bars)."""

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.start = None
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.SizeVerCursor)
        self.resize(64, 14)

    def place(self):
        self.move(self.host.x() + (self.host.width() - self.width()) // 2,
                  self.host.y() + self.host.height() - self.height() - 12)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 150))
        p.drawRoundedRect(self.rect().adjusted(0, 3, 0, -3), 4, 4)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start = (event.globalPosition().y(), self.host.height())

    def mouseMoveEvent(self, event):
        if self.start is not None:
            y0, h0 = self.start
            self.host.user_resize_height(int(h0 + (event.globalPosition().y() - y0)))

    def mouseReleaseEvent(self, event):
        if self.start is not None:
            self.start = None
            self.host.finish_resize()


class RimWindow(QWidget):
    """Click-through, per-pixel-alpha window drawn exactly over the overlay.

    It paints a thin anti-aliased black rounded rim. Together with the (pixel
    stepped) rounded cut-out of the host window underneath, the visible edge is
    perfectly smooth at any radius.
    """

    def __init__(self, host):
        super().__init__()
        self.host = host
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                            | Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

    def sync(self):
        if self.geometry() != self.host.geometry():
            self.setGeometry(self.host.geometry())

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        outer = QPainterPath()
        outer.addRoundedRect(QRectF(0, 0, w, h), CORNER_RADIUS, CORNER_RADIUS)
        inner = QPainterPath()
        inner.addRoundedRect(QRectF(RIM_WIDTH, RIM_WIDTH, w - 2 * RIM_WIDTH, h - 2 * RIM_WIDTH),
                             CORNER_RADIUS - RIM_WIDTH, CORNER_RADIUS - RIM_WIDTH)
        p.fillPath(outer.subtracted(inner), QColor(5, 5, 5))


class PreviewHost(QWidget):
    """Frameless window owned by GhostMirror that holds scrcpy's window.

    The host copies the exact size scrcpy chose for its own window, so the
    picture is never stretched or letter-boxed. It belongs to our process, so
    WDA_EXCLUDEFROMCAPTURE works on it (and on the rim / handle windows).
    """

    closed = Signal()

    def __init__(self, on_top, protect):
        super().__init__()
        self.child_hwnd = 0
        self.protect = protect
        self.assigned = None
        self.setWindowTitle("GhostMirror Host")
        flags = Qt.Tool | Qt.FramelessWindowHint   # Tool => no taskbar button
        if on_top:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setStyleSheet("background:#000;")
        self.ratio = 0.46            # width / height of the phone screen
        self.start_pos = None        # remembered (x, y)
        self.on_resized = None       # callback(logical_long_side) after a drag-resize
        self.handle = DragHandle(self)
        self.rhandle = ResizeHandle(self)
        self.rim = RimWindow(self)
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.check_child_size)
        self.watch.start(150)

    def phys_size(self):
        return window_size(int(self.winId()))

    def apply_shape(self):
        """Rounded cut-out in physical pixels (exact), then sync the smooth rim."""
        dwm_no_round(self.winId())
        if sys.platform == "win32":
            pw, ph = self.phys_size()
            if pw > 8 and ph > 8:
                rp = max(2, int(round(CORNER_RADIUS * self.devicePixelRatioF())))
                gdi, user32 = ctypes.windll.gdi32, ctypes.windll.user32
                gdi.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
                gdi.CreateRoundRectRgn.restype = ctypes.c_void_p
                user32.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
                # inset by 1px: the rim (drawn on top) hides the stair-steps
                rgn = gdi.CreateRoundRectRgn(1, 1, pw - 1, ph - 1, 2 * (rp - 1), 2 * (rp - 1))
                user32.SetWindowRgn(int(self.winId()), rgn, 1)
        self.rim.sync()
        self.rim.update()

    def set_physical(self, cw, ch, keep_ratio=True):
        """Make the host (and the embedded scrcpy window) exactly cw x ch physical px."""
        dpr = self.devicePixelRatioF()
        self.resize(max(1, int(round(cw / dpr))), max(1, int(round(ch / dpr))))
        pw, ph = self.phys_size()
        if pw < 50 or ph < 50:
            pw, ph = cw, ch
        resize_child(self.child_hwnd, pw, ph, 0)
        self.assigned = (pw, ph)
        if not keep_ratio and ph:
            self.ratio = pw / float(ph)
        self.apply_shape()
        self.handle.place()
        self.rhandle.place()

    def reshape(self, cw, ch):
        """scrcpy resized itself (e.g. phone rotated): follow it."""
        self.set_physical(cw, ch, keep_ratio=False)

    def user_resize_height(self, h_logical):
        """Stretch by dragging: height chosen by the user, width keeps the phone shape."""
        dpr = self.devicePixelRatioF()
        screen = (self.screen() or QApplication.primaryScreen()).geometry()
        h = max(240, min(int(h_logical), int(screen.height() * 0.98)))
        ph = int(round(h * dpr))
        pw = int(round(ph * self.ratio))
        self.set_physical(pw, ph, keep_ratio=True)

    def finish_resize(self):
        """After the drag: nudge scrcpy so it redraws crisply, then remember the size."""
        pw, ph = self.assigned or (0, 0)
        if pw:
            resize_child(self.child_hwnd, pw + 1, ph, 0)
            resize_child(self.child_hwnd, pw, ph, 0)
        if self.on_resized:
            self.on_resized(max(self.width(), self.height()))

    def check_child_size(self):
        """Keep rim/handle above; follow scrcpy if it resizes itself (rotation)."""
        if not self.child_hwnd or not self.isVisible():
            return
        self.rim.sync()
        self.rim.raise_()
        self.handle.place()
        self.handle.raise_()
        self.rhandle.place()
        self.rhandle.raise_()
        w, h = window_size(self.child_hwnd)
        if self.assigned and w > 50 and h > 50 and (
                abs(w - self.assigned[0]) > 2 or abs(h - self.assigned[1]) > 2):
            self.reshape(w, h)

    def set_hidden(self, hidden):
        """Panic hide: everything disappears instantly; mirroring keeps running."""
        if hidden:
            for w in (self.handle, self.rhandle, self.rim, self):
                w.hide()
        else:
            self.show()
            self.apply_shape()
            self.rim.sync()
            for w in (self.rim, self.handle, self.rhandle):
                w.show()
            self.rim.raise_()
            self.handle.place()
            self.handle.raise_()
            self.rhandle.place()
            self.rhandle.raise_()

    def attach(self, child_hwnd):
        self.child_hwnd = child_hwnd
        cw, ch = window_size(child_hwnd)
        if cw < 50 or ch < 50:
            cw, ch = 360, 800
        dpr = self.devicePixelRatioF()
        self.resize(max(1, int(round(cw / dpr))), max(1, int(round(ch / dpr))))
        screen = (self.screen() or QApplication.primaryScreen()).geometry()
        self.move(screen.x() + (screen.width() - self.width()) // 2,
                  screen.y() + (screen.height() - self.height()) // 2)
        if self.start_pos:                       # remembered position, only if still on a screen
            x, y = self.start_pos
            if any(sc.geometry().contains(QPoint(x + 60, y + 60)) for sc in QApplication.screens()):
                self.move(x, y)
        self.show()
        pw, ph = self.phys_size()
        if pw < 50 or ph < 50:
            pw, ph = cw, ch
        embed_window(child_hwnd, self.winId(), pw, ph, 0)
        self.assigned = (pw, ph)
        self.ratio = pw / float(ph)
        self.rim.sync()
        self.rim.show()
        self.handle.show()
        self.rhandle.show()
        for w in (self.rim, self.handle, self.rhandle):
            dwm_no_round(w.winId())
            set_capture_protection(w.winId(), self.protect)
        self.apply_shape()
        self.rim.raise_()
        self.handle.place()
        self.handle.raise_()
        self.rhandle.place()
        self.rhandle.raise_()
        return set_capture_protection(self.winId(), self.protect)

    def set_opacity_percent(self, pct):
        value = max(0, min(100, pct)) / 100.0
        self.setWindowOpacity(value)
        self.rim.setWindowOpacity(value)

    def set_protect(self, enabled):
        self.protect = enabled
        set_capture_protection(self.handle.winId(), enabled)
        set_capture_protection(self.rhandle.winId(), enabled)
        set_capture_protection(self.rim.winId(), enabled)
        return set_capture_protection(self.winId(), enabled)

    def moveEvent(self, event):
        self.rim.sync()
        self.handle.place()
        self.rhandle.place()
        super().moveEvent(event)

    def resizeEvent(self, event):
        self.rim.sync()
        self.rhandle.place()
        super().resizeEvent(event)

    def closeEvent(self, event):
        self.rim.close()
        self.handle.close()
        self.rhandle.close()
        self.closed.emit()
        event.accept()


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16),
                ("Data3", ctypes.c_uint16), ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    g = _GUID()
    ctypes.windll.ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(g))
    return g


def windows_of_same_process(hwnd):
    """All top-level windows owned by the process that owns hwnd (plus hwnd)."""
    user32 = ctypes.windll.user32
    pid = ctypes.c_ulong(0)
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    found = [hwnd]
    if not pid.value:
        return found
    proto = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)

    def cb(h, _):
        p2 = ctypes.c_ulong(0)
        user32.GetWindowThreadProcessId(h, ctypes.byref(p2))
        if p2.value == pid.value and h not in found:
            found.append(h)
        return 1
    user32.EnumWindows(proto(cb), 0)
    return found


def remove_taskbar_tabs(hwnds):
    """Ask Explorer to delete the taskbar button (ITaskbarList::DeleteTab)."""
    if sys.platform != "win32":
        return 0
    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    obj = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(
        ctypes.byref(_guid("{56FDF344-FD6D-11d0-958A-006097C9A090}")), None, 5,
        ctypes.byref(_guid("{56FDF342-FD6D-11d0-958A-006097C9A090}")),
        ctypes.byref(obj))
    if hr != 0 or not obj.value:
        return hr
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    hr_init = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vtbl[3])
    delete_tab = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)(vtbl[5])
    release = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
    last = hr_init(obj)
    for h in hwnds:
        last = delete_tab(obj, h)
    release(obj)
    return last


def window_size(hwnd):
    """(width, height) in physical pixels of any window."""
    if sys.platform != "win32" or not hwnd:
        return 0, 0
    from ctypes import wintypes
    r = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.RECT)]
    if not ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return 0, 0
    return r.right - r.left, r.bottom - r.top


def cursor_pos():
    from ctypes import wintypes
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def key_down(vk):
    return sys.platform == "win32" and bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def hidden_run(args, timeout=8):
    return subprocess.run(
        args, capture_output=True, text=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
    )


class DiagnosticsDialog(QDialog):
    """Shows a support report that can be copied or saved."""

    def __init__(self, parent, text, save_path):
        super().__init__(parent)
        self.save_path = save_path
        self.setWindowTitle("GhostMirror - Diagnostics")
        self.resize(760, 560)
        lay = QVBoxLayout(self)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setStyleSheet("font-family:Consolas,monospace;font-size:12px;")
        self.view.setPlainText(text)
        lay.addWidget(self.view)
        self.note = QLabel("")
        lay.addWidget(self.note)
        row = QHBoxLayout()
        copy = QPushButton("COPY ALL")
        copy.clicked.connect(lambda: (QApplication.clipboard().setText(self.view.toPlainText()),
                                      self.note.setText("Copied to the clipboard.")))
        save = QPushButton("SAVE TO FILE")
        save.clicked.connect(self.save)
        close = QPushButton("CLOSE")
        close.clicked.connect(self.accept)
        for b in (copy, save, close):
            row.addWidget(b)
        lay.addLayout(row)

    def save(self):
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                f.write(self.view.toPlainText())
            self.note.setText("Saved: " + self.save_path)
        except Exception as exc:
            self.note.setText("Could not save: " + str(exc))


class GhostMirror(QMainWindow):
    def __init__(self):
        super().__init__()
        self.proc = None
        self.adb = find_tool("adb")
        self.scrcpy = find_tool("scrcpy")
        self.serial = None
        self.wifi_perf_on = False
        self.licensed = False
        self._lic_prompted = False
        self.lic_status = None
        self._warned = set()
        self.panic = False
        self._panic_main_visible = False
        self._last_pos = None
        self.allow_exit = False
        self.host = None
        self.attach_tries = 0

        self.setWindowTitle(APP_NAME)
        if os.path.isfile(resource_path("ghostmirror.ico")):
            self.setWindowIcon(QIcon(resource_path("ghostmirror.ico")))
        self.resize(440, 660)
        self.setMinimumSize(400, 560)
        self.setStyleSheet(APP_QSS)

        def card(title_text):
            frame = QFrame()
            frame.setObjectName("card")
            lay = QVBoxLayout(frame)
            lay.setContentsMargins(16, 14, 16, 16)
            lay.setSpacing(10)
            head = QLabel(title_text.upper())
            head.setObjectName("cardtitle")
            lay.addWidget(head)
            return frame, lay

        def primary(button):
            button.setProperty("kind", "primary")
            button.setCursor(Qt.PointingHandCursor)
            return button

        def page(*widgets):
            body = QWidget()
            body.setObjectName("page")
            lay = QVBoxLayout(body)
            lay.setContentsMargins(2, 14, 2, 6)
            lay.setSpacing(12)
            for w in widgets:
                lay.addWidget(w)
            lay.addStretch(1)
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.NoFrame)
            sc.setWidget(body)
            return sc

        # ---------- header ----------
        title = QLabel("GhostMirror")
        title.setObjectName("title")
        version = QLabel(APP_NAME.replace("GhostMirror ", ""))
        version.setObjectName("muted")
        version.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        head_row = QHBoxLayout()
        head_row.addWidget(title)
        head_row.addStretch(1)
        head_row.addWidget(version)
        self.status = QLabel("Checking ADB and phone...")
        self.status.setStyleSheet("font-size:12px;font-weight:600;color:#9a9a9a;")

        # ---------- CONNECT tab ----------
        phone_card, phone_lay = card("Phone")
        self.device_info = QLabel("Connect your Android phone and approve USB debugging.")
        self.device_info.setObjectName("muted")
        self.device_info.setWordWrap(True)
        self.check_btn = primary(QPushButton("CHECK PHONE"))
        self.check_btn.clicked.connect(self.check_phone)
        self.diag_btn = QPushButton("DIAGNOSTICS")
        self.diag_btn.setToolTip("Copy or save a support report")
        self.diag_btn.clicked.connect(self.run_diagnostics)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addWidget(self.check_btn, 3)
        btn_row.addWidget(self.diag_btn, 2)
        phone_lay.addWidget(self.device_info)
        phone_lay.addLayout(btn_row)

        conn_card, conn_lay = card("Connection")
        self.conn_combo = QComboBox()
        self.conn_combo.addItems(["Auto (USB first, then Wi-Fi)", "USB only", "Wi-Fi only"])
        self.conn_combo.currentIndexChanged.connect(lambda _: self.check_phone())
        self.ip_edit = QLineEdit()
        self.ip_edit.setPlaceholderText("Phone Wi-Fi IP, e.g. 192.168.1.25")
        self.ip_edit.setText(self.load_settings().get("wifi_ip", ""))
        self.wifi_setup_btn = QPushButton("SET UP WI-FI")
        self.wifi_setup_btn.setToolTip("Phone must be plugged in by USB once, then you can unplug it")
        self.wifi_connect_btn = QPushButton("CONNECT")
        self.wifi_disc_btn = QPushButton("DISCONNECT")
        wifi_row = QHBoxLayout()
        wifi_row.setSpacing(8)
        for b, fn in ((self.wifi_setup_btn, self.wifi_setup), (self.wifi_connect_btn, self.wifi_connect),
                      (self.wifi_disc_btn, self.wifi_disconnect)):
            b.clicked.connect(fn)
            wifi_row.addWidget(b)
        self.pair_addr_edit = QLineEdit()
        self.pair_addr_edit.setPlaceholderText("Pairing ip:port (Wireless debugging)")
        self.pair_code_edit = QLineEdit()
        self.pair_code_edit.setPlaceholderText("6-digit code")
        self.pair_btn = QPushButton("PAIR")
        self.pair_btn.clicked.connect(self.wifi_pair)
        pair_row = QHBoxLayout()
        pair_row.setSpacing(8)
        pair_row.addWidget(self.pair_code_edit, 1)
        pair_row.addWidget(self.pair_btn, 1)
        hint = QLabel("Plug in once, press SET UP WI-FI, then unplug. For the fastest Wi-Fi use 5 GHz "
                      "on the same router. USB always has the lowest delay.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        conn_lay.addWidget(self.conn_combo)
        conn_lay.addWidget(self.ip_edit)
        conn_lay.addLayout(wifi_row)
        conn_lay.addWidget(self.pair_addr_edit)
        conn_lay.addLayout(pair_row)
        conn_lay.addWidget(hint)

        # ---------- DISPLAY tab ----------
        quality_card, quality_lay = card("Quality")
        self.size_combo = QComboBox()
        self.size_combo.addItems([name for name, _ in PROFILES])
        self.size_combo.setCurrentIndex(0)
        quality_lay.addWidget(self.size_combo)

        window_card, window_lay = card("Overlay")
        self.top_check = QCheckBox("Always on top")
        self.top_check.setChecked(True)
        self.capture_check = QCheckBox("Hide from screen share / recording")
        self.capture_check.setChecked(True)
        self.capture_check.setToolTip(
            "Uses SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE). "
            "Needs Windows 10 version 2004 or newer. Applies to the next START MIRROR.")
        self.capture_check.toggled.connect(self.capture_toggled)
        self.land_check = QCheckBox("Landscape mode   (Ctrl+Alt+L)")
        self.land_check.setToolTip("Rotates the phone. Ctrl+Alt+Q stops mirroring.")
        self.land_check.toggled.connect(self.landscape_toggled)
        self.auto_check = QCheckBox("Auto-reconnect if the phone disconnects")
        self.auto_check.setChecked(False)
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(100)
        self.opacity_label = QLabel("100%")
        self.opacity_label.setMinimumWidth(40)
        self.opacity_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.opacity_slider.valueChanged.connect(self.opacity_changed)
        op_title = QLabel("Opacity   (Ctrl+Alt+Up / Down)")
        op_title.setObjectName("muted")
        op_row = QHBoxLayout()
        op_row.addWidget(self.opacity_slider, 1)
        op_row.addWidget(self.opacity_label)
        self.reset_btn = QPushButton("RESET SIZE  (6.83-inch)")
        self.reset_btn.setToolTip("Stretch the height by dragging the pill at the bottom of the overlay")
        self.reset_btn.clicked.connect(self.reset_size)
        for w in (self.top_check, self.capture_check, self.land_check, self.auto_check):
            window_lay.addWidget(w)
        window_lay.addSpacing(4)
        window_lay.addWidget(op_title)
        window_lay.addLayout(op_row)
        window_lay.addSpacing(4)
        window_lay.addWidget(self.reset_btn)

        # ---------- SOUND tab ----------
        sound_card, sound_lay = card("Sound")
        self.sound_on = False
        self.sound_btn = QPushButton("Sound disconnected   -   click to connect")
        self.sound_btn.setCheckable(True)
        self.sound_btn.clicked.connect(self.sound_toggled)
        self.mute_btn = QPushButton("Mute phone speaker")
        self.mute_btn.setCheckable(True)
        self.mute_btn.clicked.connect(self.mute_toggled)
        self.phone_muted = False
        self.update_sound_styles()
        sound_note = QLabel("Connected: the phone's audio plays on this PC. Disconnected: no audio is sent at all. "
                            "Mute silences the phone's own speaker (media, ring, notifications).")
        sound_note.setObjectName("muted")
        sound_note.setWordWrap(True)
        sound_lay.addWidget(self.sound_btn)
        sound_lay.addWidget(self.mute_btn)
        sound_lay.addWidget(sound_note)

        # ---------- ACCOUNT tab ----------
        keys_card, keys_lay = card("Shortcuts")
        for combo, what in (("Ctrl+Alt+H", "Hide / show everything instantly"),
                            ("Ctrl+Alt+L", "Landscape on / off"),
                            ("Ctrl+Alt+Up / Down", "Opacity"),
                            ("Ctrl+Alt+Q", "Stop mirroring"),
                            ("Ctrl+Alt+Drag", "Move the overlay anywhere")):
            row = QHBoxLayout()
            k = QLabel(combo)
            k.setStyleSheet("font-weight:700;")
            d = QLabel(what)
            d.setObjectName("muted")
            d.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(k)
            row.addStretch(1)
            row.addWidget(d)
            keys_lay.addLayout(row)

        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.setUsesScrollButtons(False)
        tabs.tabBar().setExpanding(True)
        tabs.tabBar().setCursor(Qt.PointingHandCursor)
        tabs.addTab(page(phone_card, conn_card), "Connect")
        tabs.addTab(page(quality_card, window_card), "Display")
        tabs.addTab(page(sound_card), "Sound")
        tabs.addTab(page(keys_card), "Shortcuts")

        # ---------- footer (always visible) ----------
        self.start_btn = primary(QPushButton("START MIRROR"))
        self.start_btn.setMinimumHeight(44)
        self.stop_btn = QPushButton("STOP")
        self.stop_btn.setMinimumHeight(44)
        self.start_btn.clicked.connect(self.start_mirroring)
        self.stop_btn.clicked.connect(self.stop_mirroring)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.addWidget(self.start_btn, 3)
        actions.addWidget(self.stop_btn, 1)
        self.message = QLabel(
            "Close or minimize this window to keep GhostMirror running in the "
            "notification area. Use its tray icon to reopen or exit."
        )
        self.message.setObjectName("muted")
        self.message.setWordWrap(True)
        self.message.setAlignment(Qt.AlignCenter)

        root = QVBoxLayout()
        root.setSpacing(8)
        root.setContentsMargins(18, 16, 18, 14)
        root.addLayout(head_row)
        root.addWidget(self.status)
        root.addWidget(tabs, 1)
        root.addLayout(actions)
        root.addWidget(self.message)

        central = QWidget()
        central.setObjectName("page")
        central.setLayout(root)
        self.setCentralWidget(central)

        self.setup_tray()
        self.load_ui_settings()
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(400)
        self.save_timer.timeout.connect(self.save_ui)
        for sig in (self.size_combo.currentIndexChanged, self.conn_combo.currentIndexChanged,
                    self.top_check.toggled, self.capture_check.toggled, self.land_check.toggled,
                    self.auto_check.toggled, self.opacity_slider.valueChanged):
            sig.connect(self.queue_save)
        self.pos_timer = QTimer(self)
        self.pos_timer.timeout.connect(self.position_tick)
        self.pos_timer.start(2000)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.periodic_check)
        self.timer.start(3000)
        self.hotkey_down = False
        self.drag_start = None
        self.drag_timer = QTimer(self)
        self.drag_timer.timeout.connect(self.poll_drag)
        self.drag_timer.start(16)
        self.tab_timer = QTimer(self)
        self.tab_timer.timeout.connect(self.hide_taskbar_button)
        self.tab_timer.start(500)
        self.hotkey_timer = QTimer(self)
        self.hotkey_timer.timeout.connect(self.poll_hotkeys)
        self.hotkey_timer.start(100)
        self.attach_timer = QTimer(self)
        self.attach_timer.timeout.connect(self.try_attach)
        self.check_phone()

    def setup_tray(self):
        icon = (QIcon(resource_path("ghostmirror.ico")) if os.path.isfile(resource_path("ghostmirror.ico"))
                else self.style().standardIcon(QStyle.SP_ComputerIcon))
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("GhostMirror is running")

        menu = QMenu()
        show_action = QAction("Open GhostMirror", self)
        show_action.triggered.connect(self.show_window)
        start_action = QAction("Start mirroring", self)
        start_action.triggered.connect(self.start_mirroring)
        stop_action = QAction("Stop mirroring", self)
        stop_action.triggered.connect(self.stop_mirroring)
        panic_action = QAction("Hide / show overlay  (Ctrl+Alt+H)", self)
        panic_action.triggered.connect(self.toggle_panic)
        exit_action = QAction("Exit GhostMirror", self)
        exit_action.triggered.connect(self.exit_app)

        menu.addAction(show_action)
        menu.addSeparator()
        menu.addAction(start_action)
        menu.addAction(stop_action)
        menu.addAction(panic_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.show()

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_window()

    def show_window(self):
        self.show()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def refresh_tools(self):
        self.adb = find_tool("adb")
        self.scrcpy = find_tool("scrcpy")
        return bool(self.adb and self.scrcpy)

    def connected_devices(self):
        if not self.adb:
            return [], "ADB was not found in PATH."
        result = hidden_run([self.adb, "devices"], timeout=5)
        ready, waiting = [], []
        for line in result.stdout.splitlines()[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                if parts[1] == "device":
                    ready.append(parts[0])
                elif parts[1] in ("unauthorized", "offline"):
                    waiting.append((parts[0], parts[1]))
        if waiting:
            return ready, "Phone needs authorization or is offline: " + ", ".join(
                f"{serial} ({state})" for serial, state in waiting
            )
        return ready, ""

    def check_phone(self):
        if not self.refresh_tools():
            missing = []
            if not self.adb:
                missing.append("ADB")
            if not self.scrcpy:
                missing.append("scrcpy")
            self.status.setText("TOOLS NOT FOUND")
            self.status.setStyleSheet("font-size:12px;color:#f87171;font-weight:700;")
            self.device_info.setText("Missing: " + ", ".join(missing) + ". Install them and reopen GhostMirror.")
            return False
        try:
            devices, note = self.connected_devices()
            serial = self.pick_serial(devices)
            if serial:
                self.serial = serial
                kind = "Wi-Fi" if is_wifi_serial(serial) else "USB"
                self.status.setText("PHONE CONNECTED - " + kind)
                self.status.setStyleSheet("font-size:12px;color:#4ade80;font-weight:700;")
                others = [d for d in devices if d != serial]
                self.device_info.setText(f"Using: {serial} ({kind})" +
                                         (f"   |   also connected: {', '.join(others)}" if others else ""))
                return True
            if devices:
                self.status.setText("PHONE NOT READY")
                self.status.setStyleSheet("font-size:12px;color:#fbbf24;font-weight:700;")
                self.device_info.setText("Connected: " + ", ".join(devices) +
                                         " - but none matches the chosen connection (" +
                                         self.conn_combo.currentText() + ").")
                return False
            self.status.setText("PHONE NOT READY")
            self.status.setStyleSheet("font-size:12px;color:#fbbf24;font-weight:700;")
            self.device_info.setText(note or "No authorized phone found. Check USB cable and USB debugging.")
            return False
        except Exception as exc:
            self.status.setText("CONNECTION CHECK FAILED")
            self.device_info.setText(str(exc))
            return False

    def pick_serial(self, devices):
        """Choose the phone according to Connection: Auto / USB only / Wi-Fi only."""
        usb = [d for d in devices if not is_wifi_serial(d)]
        wifi = [d for d in devices if is_wifi_serial(d)]
        mode = self.conn_combo.currentIndex()
        if mode == 1:
            return usb[0] if usb else None
        if mode == 2:
            return wifi[0] if wifi else None
        return usb[0] if usb else (wifi[0] if wifi else None)

    def ensure_serial(self):
        if not self.adb:
            return None
        try:
            self.serial = self.pick_serial(self.connected_devices()[0])
        except Exception:
            self.serial = None
        return self.serial

    def adb_args(self, *a):
        base = [self.adb]
        if self.serial:
            base += ["-s", self.serial]
        return base + list(a)

    # ---------------- Wi-Fi ----------------
    def phone_ip(self, serial):
        try:
            out = hidden_run([self.adb, "-s", serial, "shell", "ip", "-f", "inet", "addr", "show", "wlan0"], 6).stdout
            m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/", out or "")
            if m:
                return m.group(1)
            out = hidden_run([self.adb, "-s", serial, "shell", "ip", "route"], 6).stdout
            for line in (out or "").splitlines():
                m = re.search(r"wlan\d.*src (\d+\.\d+\.\d+\.\d+)", line)
                if m:
                    return m.group(1)
        except Exception:
            pass
        return None

    def wifi_address(self):
        addr = self.ip_edit.text().strip()
        if not addr:
            return ""
        return addr if ":" in addr else addr + ":5555"

    def wifi_setup(self):
        """With the phone on USB: switch adb to Wi-Fi and connect. Then unplug."""
        if not self.refresh_tools():
            self.check_phone()
            return
        devices = self.connected_devices()[0]
        usb = [d for d in devices if not is_wifi_serial(d)]
        if not usb:
            QMessageBox.information(self, "Plug in first",
                "Connect the phone with the USB cable first (USB debugging allowed),\n"
                "keep the phone on the same Wi-Fi as this PC, then press SET UP WI-FI.")
            return
        serial = usb[0]
        self.message.setText("Setting up Wi-Fi...")
        QApplication.processEvents()
        ip = self.phone_ip(serial)
        if not ip:
            QMessageBox.warning(self, "Wi-Fi not found",
                "Could not read the phone's Wi-Fi address. Turn Wi-Fi on and join the same\n"
                "network as this PC, then try again.")
            return
        try:
            hidden_run([self.adb, "-s", serial, "tcpip", "5555"], 10)
            ok, out = False, ""
            for _ in range(4):
                time.sleep(1.5)
                out = (hidden_run([self.adb, "connect", f"{ip}:5555"], 10).stdout or "").strip()
                if "connected to" in out.lower():
                    ok = True
                    break
        except Exception as exc:
            QMessageBox.warning(self, "Wi-Fi setup failed", str(exc))
            return
        self.ip_edit.setText(ip)
        self.save_settings(wifi_ip=ip)
        self.check_phone()
        if ok:
            self.message.setText(f"Wi-Fi ready ({ip}:5555). You can unplug the cable now.")
        else:
            QMessageBox.warning(self, "Wi-Fi connect failed", out or "No answer from the phone.")

    def wifi_connect(self):
        if not self.refresh_tools():
            self.check_phone()
            return
        addr = self.wifi_address() or (self.load_settings().get("wifi_ip", "") + ":5555").lstrip(":")
        if not addr or addr.startswith(":"):
            self.message.setText("Type the phone's Wi-Fi IP first (or use SET UP WI-FI).")
            return
        self.message.setText("Connecting to " + addr + " ...")
        QApplication.processEvents()
        try:
            out = (hidden_run([self.adb, "connect", addr], 10).stdout or "").strip()
        except Exception as exc:
            out = str(exc)
        self.message.setText(out or "No answer.")
        self.save_settings(wifi_ip=addr.split(":")[0])
        self.check_phone()

    def wifi_disconnect(self):
        if not self.adb:
            return
        addr = self.wifi_address()
        try:
            out = (hidden_run([self.adb, "disconnect"] + ([addr] if addr else []), 8).stdout or "").strip()
        except Exception as exc:
            out = str(exc)
        self.message.setText(out or "Wi-Fi disconnected.")
        self.check_phone()

    def wifi_pair(self):
        """Android 11+ 'Wireless debugging' pairing (no cable needed)."""
        if not self.refresh_tools():
            self.check_phone()
            return
        addr, code = self.pair_addr_edit.text().strip(), self.pair_code_edit.text().strip()
        if not addr or not code:
            self.message.setText("Enter the pairing address (ip:port) and the 6-digit code from the phone.")
            return
        try:
            out = (hidden_run([self.adb, "pair", addr, code], 20).stdout or "").strip()
        except Exception as exc:
            out = str(exc)
        QMessageBox.information(self, "Pairing", out or "No answer from the phone.")

    def wifi_perf(self, on):
        """Best effort: ask the phone's Wi-Fi radio for high performance / low latency."""
        self.wifi_perf_on = on
        for mode in ("force-hi-perf-mode", "force-low-latency-mode"):
            try:
                self.adb_shell("cmd", "wifi", mode, "enabled" if on else "disabled")
            except Exception:
                pass

    def scrcpy_help(self):
        """Text of `scrcpy --help`, used to only pass options this scrcpy knows."""
        if getattr(self, "_help_for", None) != self.scrcpy:
            try:
                r = hidden_run([self.scrcpy, "--help"], timeout=8)
                self._help = (r.stdout or "") + (r.stderr or "")
            except Exception:
                self._help = ""
            self._help_for = self.scrcpy
        return self._help

    def build_scrcpy_args(self):
        help_text = self.scrcpy_help()

        def ok(flag):
            # unknown help text => assume supported only for long-standing core flags
            return flag in help_text if help_text else False

        args = [self.scrcpy] + (["-s", self.serial] if self.serial else []) + ["--window-title", PREVIEW_TITLE]
        if ok("--stay-awake"):
            args.append("--stay-awake")
        if not self.sound_on and ok("--no-audio"):
            args.append("--no-audio")        # audio connection is never even opened
        if ok("--video-codec"):
            args += ["--video-codec", "h264"]
        if ok("--video-codec-options"):
            args += ["--video-codec-options", "low-latency=1"]
        if ok("--display-buffer"):
            args += ["--display-buffer", "0"]
        if ok("--no-clipboard-autosync"):
            args.append("--no-clipboard-autosync")
        if ok("--no-mouse-hover"):
            args.append("--no-mouse-hover")
        if self.capture_check.isChecked():
            if ok("--window-borderless"):
                args.append("--window-borderless")
        elif self.top_check.isChecked() and ok("--always-on-top"):
            args.append("--always-on-top")
        # Default window = real size of a 6.83-inch phone screen, exact phone shape.
        if ok("--window-width") and ok("--window-height"):
            w, h = self.phone_window_pixels()
            args += ["--window-width", str(w), "--window-height", str(h)]
        bitrate_flag = "--video-bit-rate" if ok("--video-bit-rate") else "--bit-rate"
        idx = max(0, min(self.size_combo.currentIndex(), len(PROFILES) - 1))
        size, rate, fps = PROFILES[idx][1]["wifi" if is_wifi_serial(self.serial) else "usb"]
        if ok("--max-fps"):
            args += ["--max-fps", str(fps)]
        if size:
            args += ["--max-size", size]
        args += [bitrate_flag, rate]
        return args

    def report_scrcpy_exit(self):
        tail = self.log_tail()
        self.message.setText("scrcpy stopped: " + (tail.splitlines()[-1] if tail else "unknown reason"))
        QMessageBox.warning(self, "scrcpy stopped",
                            "scrcpy closed right after starting.\n\n" + tail)

    def read_video_size(self):
        """Real phone video size from scrcpy's own log (updates on rotation)."""
        try:
            with open(self.log_path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except Exception:
            return None
        m = re.findall(r"(?:Initial texture|New texture|Texture):\s*(\d+)x(\d+)", text)
        if m:
            return int(m[-1][0]), int(m[-1][1])
        return None

    def adb_screen_size(self):
        """Fallback: physical screen size from adb (portrait)."""
        try:
            out = hidden_run(self.adb_args("shell", "wm", "size"), 5).stdout
            sizes = re.findall(r"(\d+)x(\d+)", out)
            if sizes:
                return int(sizes[-1][0]), int(sizes[-1][1])
        except Exception:
            pass
        return None

    def settings_file(self):
        return os.path.join(APP_DIR, "ghostmirror_settings.json")

    def load_settings(self):
        try:
            with open(self.settings_file(), encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def save_settings(self, **kw):
        data = self.load_settings()
        data.update(kw)
        try:
            with open(self.settings_file(), "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def saved_long_side(self):
        try:
            return int(self.load_settings().get("long_side", 0))
        except Exception:
            return 0

    def save_long_side(self, value):
        self.save_settings(long_side=int(value))

    def reset_size(self):
        """Back to the real 6.83-inch phone size."""
        self.save_settings(long_side=0)
        if self.host is not None:
            w, h = self.phone_window_pixels()
            self.host.set_physical(w, h, keep_ratio=False)
        self.message.setText("Overlay size reset to the 6.83-inch phone size.")

    def phone_window_pixels(self):
        """(width, height) in physical px of a 6.83-inch phone screen at real size."""
        dims = self.adb_screen_size()
        lo, hi = sorted(dims) if dims else (1280, 2772)
        ratio = lo / float(hi)
        screen = QApplication.primaryScreen()
        dpr = screen.devicePixelRatio()
        ppi = screen.physicalDotsPerInch()
        if not (80 <= ppi <= 320):
            ppi = 96 * dpr
        long_phys = PHONE_DIAGONAL_IN / math.sqrt(1 + ratio * ratio) * ppi
        long_phys = max(480.0, min(long_phys, 0.88 * screen.geometry().height() * dpr))
        long_l = int(round(long_phys / dpr))
        saved = self.saved_long_side()
        if saved:                      # size the user chose by dragging
            long_l = max(240, min(saved, int(screen.geometry().height() * 0.98)))
        short_l = int(round(long_l * ratio))
        long_p, short_p = int(round(long_l * dpr)), int(round(short_l * dpr))
        landscape = self.land_check.isChecked() or self.device_is_landscape()
        return (long_p, short_p) if landscape else (short_p, long_p)

    def update_sound_styles(self):
        self.sound_btn.setChecked(self.sound_on)
        self.sound_btn.setText("Sound connected   -   click to disconnect" if self.sound_on
                               else "Sound disconnected   -   click to connect")
        self.mute_btn.setChecked(self.phone_muted)
        self.mute_btn.setText("Phone speaker muted   -   click to restore" if self.phone_muted
                              else "Mute phone speaker")

    def sound_toggled(self):
        self.sound_on = self.sound_btn.isChecked()
        self.update_sound_styles()
        self.queue_save()
        running = self.proc is not None and self.proc.poll() is None
        if running:       # audio is decided when scrcpy starts, so restart it
            self.message.setText("Restarting the preview to " + (
                "connect" if self.sound_on else "fully disconnect") + " sound...")
            self.stop_mirroring()
            QTimer.singleShot(600, self.start_mirroring)
        else:
            self.message.setText("Sound " + ("connected" if self.sound_on else "disconnected")
                                 + " (applies to the next START MIRROR).")

    def volumes_file(self):
        return os.path.join(APP_DIR, "phone_volumes.json")

    def mute_toggled(self):
        want = self.mute_btn.isChecked()
        ok = self.mute_phone() if want else self.unmute_phone()
        self.phone_muted = want if ok else (not want)
        self.update_sound_styles()

    def adb_shell(self, *a):
        return hidden_run(self.adb_args("shell", *a), 6).stdout or ""

    def mute_phone(self):
        if not (self.adb and self.ensure_serial()):
            self.message.setText("Connect the phone first.")
            return False
        saved = {}
        for name, n in PHONE_STREAMS.items():
            try:
                m = re.search(r"volume is (\d+)", self.adb_shell(
                    "cmd", "media_session", "volume", "--stream", str(n), "--get"))
                if m:
                    saved[str(n)] = int(m.group(1))
                    self.adb_shell("cmd", "media_session", "volume", "--stream", str(n), "--set", "0")
            except Exception:
                pass
        if not saved:
            self.message.setText("This phone does not allow volume control over adb.")
            return False
        try:
            with open(self.volumes_file(), "w", encoding="utf-8") as f:
                json.dump(saved, f)
        except Exception:
            pass
        self.message.setText("Phone speaker muted (alarm volume left unchanged).")
        return True

    def unmute_phone(self):
        try:
            with open(self.volumes_file(), encoding="utf-8") as f:
                saved = json.load(f)
        except Exception:
            saved = {}
        if not saved:
            self.message.setText("No saved volumes to restore.")
            return True
        for n, v in saved.items():
            try:
                self.adb_shell("cmd", "media_session", "volume", "--stream", str(n), "--set", str(v))
            except Exception:
                pass
        try:
            os.remove(self.volumes_file())
        except Exception:
            pass
        self.message.setText("Phone volumes restored.")
        return True

    def device_is_landscape(self):
        try:
            out = hidden_run(self.adb_args("shell", "dumpsys", "input"), 6).stdout
            m = re.findall(r"SurfaceOrientation:\s*(\d)", out)
            return bool(m) and m[0] in ("1", "3")
        except Exception:
            return False

    def log_tail(self, n=12):
        try:
            with open(self.log_path, encoding="utf-8", errors="replace") as f:
                return "".join(f.readlines()[-n:]).strip()
        except Exception:
            return ""

    def hide_taskbar_button(self):
        """Keep every scrcpy window off the taskbar while the preview runs."""
        if sys.platform != "win32" or self.proc is None or self.proc.poll() is not None:
            return
        hwnd = (self.host.child_hwnd if self.host is not None else 0) or find_preview_hwnd()
        if not hwnd:
            return
        try:
            remove_taskbar_tabs(windows_of_same_process(hwnd))
        except Exception:
            pass

    def poll_drag(self):
        """Hold Ctrl+Alt and drag with the left mouse button to move the overlay."""
        if self.host is None or not (key_down(0x11) and key_down(0x12) and key_down(0x01)):
            self.drag_start = None
            return
        cx, cy = cursor_pos()
        if self.drag_start is None:
            self.drag_start = (cx, cy, self.host.x(), self.host.y())
            return
        sx, sy, hx, hy = self.drag_start
        dpr = self.host.devicePixelRatioF()
        self.host.move(int(hx + (cx - sx) / dpr), int(hy + (cy - sy) / dpr))

    def landscape_toggled(self, enabled):
        """Rotate the PHONE itself; the overlay reshapes to follow."""
        if not self.adb or not self.ensure_serial():
            return
        try:
            hidden_run(self.adb_args("shell", "settings", "put", "system", "accelerometer_rotation", "0"), 5)
            hidden_run(self.adb_args("shell", "settings", "put", "system", "user_rotation", "1" if enabled else "0"), 5)
            self.message.setText("Phone set to " + ("landscape." if enabled else "portrait."))
        except Exception as exc:
            self.message.setText(f"Could not rotate phone: {exc}")

    def opacity_changed(self, value):
        self.opacity_label.setText(f"{value}%")
        if self.host is not None:
            self.host.set_opacity_percent(value)

    def poll_hotkeys(self):
        """Ctrl+Alt+F full screen, +Q stop, +L landscape, +Up/Down opacity
        (global; works while the preview has focus)."""
        keys = {"h": 0x48, "r": 0x52, "q": 0x51, "l": 0x4C, "up": 0x26, "down": 0x28}
        pressed = None
        if key_down(0x11) and key_down(0x12):
            pressed = next((n for n, vk in keys.items() if key_down(vk)), None)
        if pressed is None:
            self.hotkey_down = False
            return
        if self.hotkey_down:
            return
        self.hotkey_down = True
        if pressed in ("up", "down"):
            step = 10 if pressed == "up" else -10
            self.opacity_slider.setValue(max(0, min(100, self.opacity_slider.value() + step)))
        elif pressed == "h":
            self.toggle_panic()
        elif self.host is not None:
            if pressed == "r":
                self.reset_size()
            elif pressed == "l":
                self.land_check.setChecked(not self.land_check.isChecked())
            elif pressed == "q":
                self.stop_mirroring()

    def showEvent(self, event):
        super().showEvent(event)
        self.apply_self_protection()

    def apply_self_protection(self):
        """Protect GhostMirror's own control window too."""
        ok, mode = set_capture_protection(int(self.winId()), self.capture_check.isChecked())
        return ok, mode

    def capture_toggled(self, enabled):
        self.apply_self_protection()
        if self.host is not None:
            ok, mode = self.host.set_protect(enabled)
            self.message.setText(f"Capture protection {'ON' if enabled else 'OFF'} ({mode}).")
        else:
            self.message.setText("Capture protection setting saved. Applies to the next START MIRROR.")

    def try_attach(self):
        """Wait for scrcpy's window, then embed it in our protected host."""
        self.attach_tries += 1
        if self.proc is None or self.proc.poll() is not None or self.attach_tries > 60:
            self.attach_timer.stop()
            if self.proc is not None and self.proc.poll() is not None:
                self.report_scrcpy_exit()
            elif self.attach_tries > 60:
                self.message.setText("Could not find the scrcpy window to protect.\n" + self.log_tail(4))
            return
        hwnd = find_preview_hwnd()
        if not hwnd:
            return
        sz = self.read_video_size()
        if sz is None and self.attach_tries >= 30:
            sz = self.adb_screen_size()          # fallback after ~9 s
        if sz is None and self.attach_tries < 45:
            return                               # wait for the real video size
        self.attach_timer.stop()
        self.host = PreviewHost(self.top_check.isChecked(), True)
        self.host.set_opacity_percent(self.opacity_slider.value())
        pos = self.load_settings().get("pos")
        if isinstance(pos, list) and len(pos) == 2:
            self.host.start_pos = (int(pos[0]), int(pos[1]))
        if self.panic:
            QTimer.singleShot(0, lambda: self.host and self.host.set_hidden(True))
        self.host.on_resized = self.save_long_side
        self.host.closed.connect(self.stop_mirroring)
        ok, mode = self.host.attach(hwnd)
        if ok:
            self.message.setText(f"Preview running with capture protection: {mode}.")
        else:
            self.message.setText(
                "Preview running, but Windows refused capture protection "
                "(needs Windows 10 2004+).")

    # ---------------- panic hide ----------------
    def toggle_panic(self):
        """Ctrl+Alt+H: hide the overlay AND this window instantly / bring them back."""
        self.panic = not self.panic
        if self.panic:
            self._panic_main_visible = self.isVisible()
            if self.host is not None:
                self.host.set_hidden(True)
            self.hide()
        else:
            if self.host is not None:
                self.host.set_hidden(False)
            if self._panic_main_visible:
                self.show_window()

    # ---------------- remembered settings ----------------
    def load_ui_settings(self):
        s = self.load_settings()

        def quiet(widget, fn, value):
            widget.blockSignals(True)
            try:
                fn(value)
            finally:
                widget.blockSignals(False)

        if "profile" in s:
            quiet(self.size_combo, self.size_combo.setCurrentIndex, max(0, min(int(s["profile"]), len(PROFILES) - 1)))
        if "conn" in s:
            quiet(self.conn_combo, self.conn_combo.setCurrentIndex, max(0, min(int(s["conn"]), 2)))
        for key, box in (("on_top", self.top_check), ("capture", self.capture_check),
                         ("landscape", self.land_check), ("auto", self.auto_check)):
            if key in s:
                quiet(box, box.setChecked, bool(s[key]))
        if "opacity" in s:
            v = max(0, min(int(s["opacity"]), 100))
            quiet(self.opacity_slider, self.opacity_slider.setValue, v)
            self.opacity_label.setText(f"{v}%")
        self.sound_on = bool(s.get("sound", False))
        self.update_sound_styles()

    def save_ui(self):
        self.save_settings(
            profile=self.size_combo.currentIndex(), conn=self.conn_combo.currentIndex(),
            on_top=self.top_check.isChecked(), capture=self.capture_check.isChecked(),
            landscape=self.land_check.isChecked(), auto=self.auto_check.isChecked(),
            opacity=self.opacity_slider.value(), sound=self.sound_on)

    def queue_save(self, *_):
        self.save_timer.start()

    def position_tick(self):
        if self.host is not None and self.host.isVisible():
            pos = [self.host.x(), self.host.y()]
            if pos != self._last_pos:
                self._last_pos = pos
                self.save_settings(pos=pos)

    # ---------------- diagnostics ----------------
    def collect_diagnostics(self):
        def mask(text):
            return re.sub(r"(?m)^(\S{4})\S+", r"\1****", text or "")

        def first_line(args, t=6):
            try:
                out = hidden_run(args, t)
                return ((out.stdout or out.stderr or "").strip().splitlines() or ["(no output)"])[0]
            except Exception as exc:
                return f"(failed: {exc})"

        L = [f"{APP_NAME}   {time.strftime('%Y-%m-%d %H:%M:%S')}", ""]
        build = 0
        if sys.platform == "win32":
            try:
                build = sys.getwindowsversion().build
            except Exception:
                pass
        L.append(f"System: {platform.platform()}  (Windows build {build or 'n/a'})")
        L.append("Capture protection API (needs build 19041+): " + ("yes" if build >= 19041 else "NO - upgrade Windows"))
        scr = QApplication.primaryScreen()
        L.append(f"Screen: {scr.geometry().width()}x{scr.geometry().height()} logical, scale {scr.devicePixelRatio():.2f}, "
                 f"reported {scr.physicalDotsPerInch():.0f} ppi")
        L.append(f"App folder: {APP_DIR}")
        L.append("")
        self.refresh_tools()
        L.append(f"adb:    {self.adb or 'NOT FOUND'}")
        if self.adb:
            L.append("        " + first_line([self.adb, "version"]))
        L.append(f"scrcpy: {self.scrcpy or 'NOT FOUND'}")
        if self.scrcpy:
            L.append("        " + first_line([self.scrcpy, "--version"]))
        L.append("")
        if self.adb:
            try:
                L.append("adb devices:")
                L.append(mask(hidden_run([self.adb, "devices", "-l"], 8).stdout))
            except Exception as exc:
                L.append(f"(adb devices failed: {exc})")
            serial = self.ensure_serial()
            L.append(f"Connection mode: {self.conn_combo.currentText()}   chosen: "
                     f"{mask(serial) if serial else 'none'} ({'Wi-Fi' if is_wifi_serial(serial) else 'USB'})")
            if serial:
                for label, cmd in (("Model", ("getprop", "ro.product.model")),
                                   ("Android", ("getprop", "ro.build.version.release")),
                                   ("Screen", ("wm", "size"))):
                    try:
                        L.append(f"{label}: " + ((self.adb_shell(*cmd).strip().splitlines() or ["?"])[-1]))
                    except Exception as exc:
                        L.append(f"{label}: (failed: {exc})")
        L.append("")
        if self.scrcpy:
            help_text = self.scrcpy_help()
            flags = ["--stay-awake", "--no-audio", "--max-fps", "--video-codec", "--video-codec-options",
                     "--display-buffer", "--window-borderless", "--window-width", "--window-height",
                     "--video-bit-rate", "--no-clipboard-autosync", "--no-mouse-hover", "--always-on-top"]
            L.append("scrcpy options this version supports:")
            L.append("  " + "   ".join(f"{f}:{'yes' if f in help_text else 'NO'}" for f in flags))
        L.append("")
        L.append(f"Profile: {self.size_combo.currentText()}   opacity {self.opacity_slider.value()}%   "
                 f"capture protection {'on' if self.capture_check.isChecked() else 'off'}   "
                 f"sound {'connected' if self.sound_on else 'disconnected'}")
        L.append("Overlay: " + (f"running at {self.host.x()},{self.host.y()} size {self.host.width()}x{self.host.height()}"
                               if self.host is not None else "not running"))
        L.append("")
        L.append("Last scrcpy log lines:")
        L.append(self.log_tail(15) if getattr(self, "log_path", None) else "(preview not started yet)")
        return "\n".join(L)

    def run_diagnostics(self):
        self.message.setText("Collecting diagnostics...")
        QApplication.processEvents()
        text = self.collect_diagnostics()
        self.message.setText("Diagnostics ready.")
        DiagnosticsDialog(self, text, os.path.join(APP_DIR, "diagnostics.txt")).exec()

    def refresh_license(self):
        return True

    def start_mirroring(self):
        if not self.refresh_tools():
            self.check_phone()
            QMessageBox.warning(self, "Missing tools", "ADB and scrcpy must be installed and available in PATH.")
            return
        devices, note = self.connected_devices()
        if not devices:
            QMessageBox.warning(self, "Phone not ready", note or "Connect and authorize your Android phone first.")
            return
        self.serial = self.pick_serial(devices)
        if not self.serial:
            QMessageBox.warning(self, "No matching connection",
                "Connected: " + ", ".join(devices) + "\nbut none matches the chosen connection ("
                + self.conn_combo.currentText() + ").")
            return
        if self.proc and self.proc.poll() is None:
            self.message.setText("Mirroring is already running.")
            return
        try:
            self.log_path = os.path.join(APP_DIR, "scrcpy_log.txt")
            self.started_at = time.time()
            if self.land_check.isChecked():
                self.landscape_toggled(True)
            args = self.build_scrcpy_args()
            log = open(self.log_path, "w", encoding="utf-8")
            log.write("Command: " + " ".join(args) + "\n\n")
            log.flush()
            self.proc = subprocess.Popen(
                args, stdout=log, stderr=subprocess.STDOUT,
                env=dict(os.environ, ADB=self.adb),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            if is_wifi_serial(self.serial):
                self.wifi_perf(True)
            self.message.setText("Preview launched. GhostMirror can be minimized to the notification area.")
            if self.capture_check.isChecked() and sys.platform == "win32":
                self.attach_tries = 0
                self.attach_timer.start(300)
        except Exception as exc:
            QMessageBox.critical(self, "Could not start preview", str(exc))

    def stop_mirroring(self):
        self.panic = False
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        self.attach_timer.stop()
        if self.host is not None:
            host, self.host = self.host, None
            host.closed.disconnect()
            host.close()
        if self.wifi_perf_on:
            self.wifi_perf(False)
        self.message.setText("Preview stopped.")

    def periodic_check(self):
        connected = self.check_phone()
        running = self.proc is not None and self.proc.poll() is None
        if running and self.host is None and not self.capture_check.isChecked():
            apply_scrcpy_taskbar_style()
        if self.proc is not None and not running:
            if time.time() - getattr(self, "started_at", 0) < 15 and not self.attach_timer.isActive():
                self.report_scrcpy_exit()
            self.proc = None
            if self.host is not None:
                host, self.host = self.host, None
                host.closed.disconnect()
                host.close()
            self.message.setText("Preview process ended.")
        if self.auto_check.isChecked() and connected and not running:
            self.start_mirroring()

    def closeEvent(self, event):
        if self.allow_exit:
            event.accept()
        else:
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "GhostMirror",
                "Still running in the notification area. Right-click its icon to exit.",
                QSystemTrayIcon.Information,
                3000
            )

    def exit_app(self):
        self.allow_exit = True
        if self.phone_muted:
            self.unmute_phone()
        self.stop_mirroring()
        self.tray.hide()
        QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = GhostMirror()
    window.show()
    sys.exit(app.exec())
