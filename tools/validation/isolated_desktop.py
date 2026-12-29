"""Run one private IW4x probe on a noninteractive Windows window station.

Use only from a dedicated launcher process. Pass the yielded name as
STARTUPINFO.lpDesktop, keep the context alive until the child exits, and
never fall back to the caller's desktop. No cursor reset or input injection.
"""

from __future__ import annotations

import ctypes as ct
import os
import secrets
from contextlib import contextmanager
from ctypes import wintypes as wt
from datetime import datetime, timezone
from functools import lru_cache

ENVIRONMENT = "IW4X_ISOLATED_INPUT_V2"
READ_CONTROL = 0x20000
WINSTA_ENUMDESKTOPS = 1
WINSTA_READATTRIBUTES = 2
WINSTA_CREATEDESKTOP = 8
WINSTA_WRITEATTRIBUTES = 16
WINSTA_ACCESSGLOBALATOMS = 32
WINSTA_ENUMERATE = 256
RIGHTS = (
    READ_CONTROL
    | WINSTA_ENUMDESKTOPS
    | WINSTA_READATTRIBUTES
    | WINSTA_CREATEDESKTOP
    | WINSTA_ACCESSGLOBALATOMS
    | WINSTA_ENUMERATE
)
UOI_FLAGS = 1
UOI_NAME = 2
WSF_VISIBLE = 1
ERROR_ACCESS_DENIED = 5


class Security(ct.Structure):
    _fields_ = [("length", wt.DWORD), ("descriptor", ct.c_void_p), ("inherit", wt.BOOL)]


class Flags(ct.Structure):
    _fields_ = [("inherit", wt.BOOL), ("reserved", wt.BOOL), ("flags", wt.DWORD)]


def api(library, name, ret, *args):
    method = getattr(library, name)
    method.argtypes = list(args)
    method.restype = ret
    return method


def require(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


def query(user, station):
    info = api(
        user,
        "GetUserObjectInformationW",
        wt.BOOL,
        wt.HANDLE,
        ct.c_int,
        ct.c_void_p,
        wt.DWORD,
        ct.POINTER(wt.DWORD),
    )
    flags = Flags()
    actual = ct.create_unicode_buffer(256)
    need = wt.DWORD()
    require(info(station, UOI_FLAGS, ct.byref(flags), ct.sizeof(flags), ct.byref(need)))
    require(info(station, UOI_NAME, actual, ct.sizeof(actual), ct.byref(need)))
    return actual.value, bool(flags.flags & WSF_VISIBLE)


def granted(handle):
    """Check the access mask of this handle, not the user account."""
    ntdll = ct.WinDLL("ntdll", use_last_error=True)
    inspect = api(
        ntdll, "NtQueryObject", wt.LONG, wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD, ct.POINTER(wt.DWORD)
    )
    raw = (wt.DWORD * 14)()
    used = wt.DWORD()
    error = inspect(handle, 0, ct.byref(raw), ct.sizeof(raw), ct.byref(used))
    if error or used.value < 8:
        raise RuntimeError("No grant status", hex(error & 0xFFFFFFFF), used.value)
    return raw[1]


def verify_station(user, station, expected):
    if not expected.lower().startswith("service-") or query(user, station) != (expected, False):
        raise RuntimeError("The test station must be noninteractive")
    access = granted(station)
    if access != RIGHTS or access & WINSTA_WRITEATTRIBUTES:
        raise RuntimeError("Cannot prove that cursor writes are denied", hex(access))


def narrow_access(user, expected):
    current = api(user, "GetProcessWindowStation", wt.HANDLE)
    station = require(current())
    if not expected.lower().startswith("service-") or query(user, station) != (expected, False):
        raise RuntimeError("The test station must be noninteractive")
    obtain = api(user, "OpenWindowStationW", wt.HANDLE, wt.LPCWSTR, wt.BOOL, wt.DWORD)
    select = api(user, "SetProcessWindowStation", wt.BOOL, wt.HANDLE)
    narrow = require(obtain(expected, False, RIGHTS))
    verify_station(user, narrow, expected)
    require(select(narrow))
    verify_station(user, require(current()), expected)


@lru_cache(maxsize=1)
def bounds_api():
    user = ct.WinDLL("user32", use_last_error=True)
    metric = api(user, "GetSystemMetrics", ct.c_int, ct.c_int)
    read = api(user, "GetClipCursor", wt.BOOL, ct.POINTER(wt.RECT))
    return metric, read


def bounds_changed(reason, expected, actual):
    """Retain the first failed measurement even if cleanup sees a free display."""
    when = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    raise RuntimeError(f"{reason} at {when}, expected bounds {expected}, observed {actual}")


def complete_displays():
    """Obtain the two whole-display layouts directly from the launcher's station."""
    metric, _ = bounds_api()
    x, y, width, height = (metric(index) for index in (76, 77, 78, 79))
    return {(0, 0, metric(0), metric(1)), (x, y, x + width, y + height)}


def check_display(expected, stage):
    current = free_bounds()
    if current != expected:
        # Windows can switch between the full primary monitor and the
        # virtual display with no game running. Record only those exact
        # transitions. A test-window-sized rectangle must still fail.
        if {expected, current} <= complete_displays():
            when = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            print(f"Display change during {stage} at {when} from {expected} to {current}", flush=True)
        else:
            bounds_changed(f"The user's screen bounds changed during {stage}", expected, current)
    return current


def free_bounds():
    """Read the launcher's existing rectangle without fetching a cursor position.

    A desktop application can already be using just one of several displays.
    Preserve that state as the baseline. The station access mask, private
    desktop and per-child verification are independent of this diagnostic.
    """
    metric, read = bounds_api()
    x, y, width, height = (metric(index) for index in (76, 77, 78, 79))
    rect = wt.RECT()
    require(read(ct.byref(rect)))
    result = (rect.left, rect.top, rect.right, rect.bottom)
    if not (x <= rect.left < rect.right <= x + width and y <= rect.top < rect.bottom <= y + height):
        bounds_changed("Invalid desktop bounds", (x, y, x + width, y + height), result)
    return result


def verify_child():
    """Smoke test inside the child using its actual process handles."""
    user = ct.WinDLL("user32", use_last_error=True)
    expected, desk = os.environ[ENVIRONMENT].split("\\")
    narrow_access(user, expected)
    current = api(ct.WinDLL("kernel32", use_last_error=True), "GetCurrentThreadId", wt.DWORD)()
    desktop = require(api(user, "GetThreadDesktop", wt.HANDLE, wt.DWORD)(current))
    if not desk.startswith("IW4xLab-") or query(user, desktop)[0] != desk:
        raise RuntimeError("The private desktop is not active in the child")


@contextmanager
def restricted(rights):
    adv = ct.WinDLL("advapi32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = api(
        adv,
        "ConvertStringSecurityDescriptorToSecurityDescriptorW",
        wt.BOOL,
        wt.LPCWSTR,
        wt.DWORD,
        ct.POINTER(ct.c_void_p),
        ct.c_void_p,
    )
    release = api(kernel, "LocalFree", ct.c_void_p, ct.c_void_p)
    # Applies only when Windows creates a new object. Reopening its
    # automatic station never changes the existing permissions.
    # OW is the owner rights SID. No inherited write or global permissions.
    descriptor = ct.c_void_p()
    require(create(f"D:P(A;;0x{rights:08x};;;OW)", 1, ct.byref(descriptor), None))
    try:
        yield Security(ct.sizeof(Security), descriptor, False)
    finally:
        release(descriptor)


@contextmanager
def isolated_desktop():
    if os.name != "nt" or ENVIRONMENT in os.environ:
        raise RuntimeError("Expected a fresh private Windows launcher")
    user = ct.WinDLL("user32", use_last_error=True)
    current = api(user, "GetProcessWindowStation", wt.HANDLE)
    select = api(user, "SetProcessWindowStation", wt.BOOL, wt.HANDLE)
    create = api(
        user, "CreateWindowStationW", wt.HANDLE, wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.POINTER(Security)
    )
    close = api(user, "CloseWindowStation", wt.BOOL, wt.HANDLE)
    make = api(
        user,
        "CreateDesktopW",
        wt.HANDLE,
        wt.LPCWSTR,
        ct.c_void_p,
        ct.c_void_p,
        wt.DWORD,
        wt.DWORD,
        ct.POINTER(Security),
    )
    drop = api(user, "CloseDesktop", wt.BOOL, wt.HANDLE)
    previous = require(current())
    bounds = free_bounds()
    title = "IW4xLab-" + secrets.token_hex(16)
    with restricted(RIGHTS) as security:
        station = require(create(None, 0, RIGHTS, ct.byref(security)))
    desk = None
    try:
        name = query(user, station)[0]
        verify_station(user, station, name)
        require(select(station))
        try:
            with restricted(0x1FF) as security:
                desk = require(make(title, None, None, 0, 0x1FF, ct.byref(security)))
        finally:
            require(select(previous))
        if current() != previous:
            raise RuntimeError("Cannot restore the launcher's original station")
        check_display(bounds, "setup")
        os.environ[ENVIRONMENT] = name + "\\" + title
        try:
            yield os.environ[ENVIRONMENT]
        finally:
            del os.environ[ENVIRONMENT]
            check_display(bounds, "the test")
    finally:
        try:
            if desk:
                require(drop(desk))
        finally:
            require(close(station))


class BoundsCheck:
    """Record full-display transitions and stop the private child on other changes."""

    def __init__(self):
        self.initial = self.last = free_bounds()
        self.samples = 1
        self.transitions = 0

    def check(self):
        current = check_display(self.last, "the test")
        if current != self.last:
            self.transitions += 1
            self.last = current
        self.samples += 1

    def wait(self, wait_ms, duration):
        # wait_ms is the launcher's wait on the exact child process handle.
        while duration > 0:
            interval = min(duration, 25)
            result = wait_ms(interval)
            self.check()
            if result == 0:
                return True
            if result != 258:
                raise RuntimeError("Cannot supervise the private child")
            duration -= interval
        return False
