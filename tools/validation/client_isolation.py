"""Temporary source overlay for a private, independently built IW4x test client.

The release patcher does not import this module. Keep the client's singleton,
IPC endpoints, URL handler and persistent identity separate from normal play.
Keep the game activity of test clients out of Discord. Require a private
noninteractive window station and leave the system mouse untouched.
Leave SteamUser, Auth, signatures and connection checks intact on both sides.
"""

from __future__ import annotations

import re
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

MODULES = Path("src/Components/Modules")
BASE = {
    "RawMouse.cpp": "4cb07aa3483e645ad5842ae7620c9096adf4a3e0d321320fd1fed89a8f5a347b",
    "Window.cpp": "7e70581416f5ad7aa34a589f0b8129d1aae05ec0bfca0f33bd391494028a228e",
    "Discord.cpp": "5be11d77006034fe20ebea1b8c1f7346b46b3d341240ab47a407795e155d302a",
    "Singleton.cpp": "97f302191c904065078690d631375891485f4891497ccd71664dc0ff64959c54",
    "IPCPipe.hpp": "37c8160f7be792c833c42b09dcdad6505d754f3cb702162e9004bf12e39b296f",
    "ConnectProtocol.cpp": "2c6a647cc48a87369ed3cb471657734e1a55350db8916fd1a870175eb2ff71bb",
    "FileSystem.cpp": "10a9e86e33878847e3c68333ec28e25e8e53d2960092eed0027957811f18ec62",
}
MARKER = "Fresh isolated test instance"


STATION_ENV = b"IW4X_ISOLATED_INPUT_V2"
DISALLOWED_INPUT = (
    b"ClipCursor",
    b"SetCursorPos",
    b"SetPhysicalCursorPos",
    b"SetCapture",
    b"ReleaseCapture",
    b"RegisterRawInputDevices",
    b"ShowCursor",
    b"SetCursor",
)
# Validate the actual process station and its effective handle rights.
# STARTUPINFO alone can reopen the object with MAXIMUM_ALLOWED access.
STATION_CHECK = rb"""    {
      char expected[172]{};
      char actual[96]{};
      char desktop[96]{};
      USEROBJECTFLAGS state{};
      DWORD needed = 0;
      const auto station = GetProcessWindowStation();
      const auto length = GetEnvironmentVariableA("IW4X_ISOLATED_INPUT_V2", expected, sizeof(expected));
      if (!station || !length || length >= sizeof(expected)) ExitProcess(ERROR_ACCESS_DENIED);
      auto* separator = std::strchr(expected, '\\');
      if (!separator ||
          !GetUserObjectInformationA(station, UOI_FLAGS, &state, sizeof(state), &needed) ||
          (state.dwFlags & WSF_VISIBLE) != 0 ||
          !GetUserObjectInformationA(station, UOI_NAME, actual, sizeof(actual), &needed) ||
          !GetUserObjectInformationA(GetThreadDesktop(GetCurrentThreadId()), UOI_NAME,
                                    desktop, sizeof(desktop), &needed))
        ExitProcess(ERROR_ACCESS_DENIED);
      *separator = 0;
      if (_strnicmp(actual, "Service-", 8) != 0 || std::strcmp(expected, actual) != 0 ||
          std::strncmp(desktop, "IW4xLab-", 8) != 0 || std::strcmp(separator + 1, desktop) != 0)
        ExitProcess(ERROR_ACCESS_DENIED);

      constexpr DWORD rights = READ_CONTROL | WINSTA_ENUMDESKTOPS | WINSTA_READATTRIBUTES |
        WINSTA_CREATEDESKTOP | WINSTA_ACCESSGLOBALATOMS | WINSTA_ENUMERATE;
      static_assert((rights & WINSTA_WRITEATTRIBUTES) == 0);
      const auto isolated = OpenWindowStationA(actual, FALSE, rights);
      if (!isolated || !SetProcessWindowStation(isolated)) ExitProcess(ERROR_ACCESS_DENIED);
      using Inspect = LONG (NTAPI *)(HANDLE, int, void*, ULONG, ULONG*);
      const auto ntdll = GetModuleHandleA("ntdll.dll");
      const auto query = ntdll ? GetProcAddress(ntdll, "NtQueryObject") : nullptr;
      if (!query) ExitProcess(ERROR_ACCESS_DENIED);
      Inspect inspect{};
      static_assert(sizeof(inspect) == sizeof(query));
      std::memcpy(&inspect, &query, sizeof(inspect));
      ULONG basic[14]{};
      ULONG size = 0;
      if (inspect(GetProcessWindowStation(), 0, basic, sizeof(basic), &size) != 0 ||
          size < 2 * sizeof(ULONG) || basic[1] != rights)
        ExitProcess(ERROR_ACCESS_DENIED);
    }
"""


def without_pointer(name: str, original: bytes) -> bytes:
    """Replace the pinned client's input entry points in the lab only."""
    data = original

    def block(start, stop, replacement):
        nonlocal data
        i = data.index(start)
        j = data.index(stop, i + len(start))
        data = data[:i] + replacement + data[j:]

    if name == "RawMouse.cpp":
        # Retain this revision's own engine entry points. Never fall back
        # to stock recentering or input polling when raw input is off.
        first = data.index(b"    Utils::Hook (", data.index(b"  RawMouse::RawMouse ()"))
        stop = data.index(b"    M_RawInput =", first)
        bindings = data[first:stop]
        if bindings.count(b"HOOK_CALL") != 5 or bindings.count(b"IN_RecenterMouse") != 1:
            raise ValueError("Unexpected mouse bindings")
        data = (
            b"""#include "RawMouse.hpp"

namespace Components
{
  void RawMouse::IN_Init() {}
  void RawMouse::IN_Frame() {}
  void RawMouse::IN_MouseMove() {}
  BOOL RawMouse::IN_RecenterMouse() { return FALSE; }

  RawMouse::RawMouse()
  {
"""
            + bindings
            + b"""  }
}
"""
        )
    elif name == "Window.cpp":
        block(
            b"  bool Window::IsCursorWithin(",
            b"  HWND Window::GetWindow()",
            b"  bool Window::IsCursorWithin(HWND) { return false; }\n\n",
        )
        block(
            b"  int WINAPI Window::ShowCursorHook(",
            b"  HWND WINAPI Window::CreateMainWindow(",
            b"  int WINAPI Window::ShowCursorHook(BOOL show) { return show ? 0 : -1; }\n\n",
        )
        block(
            b"  void Window::ApplyCursor()",
            b"  LRESULT WINAPI Window::MessageHandler(",
            b"  void Window::ApplyCursor() {}\n\n",
        )
        block(b"    // Draw the cursor if necessary", b"    // Don't let the game interact", b"")
        block(
            b"    Window::OnWndMessage(WM_SETCURSOR,",
            b"    Window::EnableDpiAwareness();",
            b"    Window::OnWndMessage(WM_SETCURSOR, [](WPARAM, LPARAM) { return TRUE; });\n",
        )
    else:
        raise ValueError("Unexpected input module")
    if any(re.search(rb"\b" + f + rb"\s*\(", data) for f in DISALLOWED_INPUT):
        raise ValueError("Unexpected system cursor call in private client")
    return data


def symbols(slot: str):
    if not re.fullmatch(r"[a-z][a-z0-9]{0,15}", slot):
        raise ValueError("Invalid client slot")
    label = b"IW4x-Lab-" + slot.encode("ascii")
    return {
        b"iw4x_mutex": label + b"-lock",
        b"IW4x-Server": label + b"-server",
        b"IW4x-Client": label + b"-client",
    }


def render(name: str, original: bytes, slot: str) -> bytes:
    names = symbols(slot)
    buf = original.replace(b"\r\n", b"\n")
    if name not in BASE or sha256(buf).hexdigest() != BASE[name]:
        raise ValueError(f"Unexpected pre-test source in {name}")

    def unique(old, new):
        nonlocal buf
        if buf.count(old) != 1:
            raise ValueError(f"Unrecognized test client location in {name}")
        buf = buf.replace(old, new)

    if name in ("RawMouse.cpp", "Window.cpp"):
        buf = without_pointer(name, buf)
    elif name == "Discord.cpp":
        # Separate engine IPC names alone cannot isolate rich presence.
        # The pinned component has only one out-of-line method.
        buf = b'#include "Discord.hpp"\n\nnamespace Components\n{\n  Discord::Discord() = default;\n}\n'
    elif name == "Singleton.cpp":
        unique(b'"iw4x_mutex"', b'"' + names[b"iw4x_mutex"] + b'"')
        # Refuse to run a validation DLL outside a marked lab, even if copied by mistake.
        start = b"    Mutex = CreateMutexA("
        unique(
            start,
            b"""    if (!std::filesystem::is_regular_file("ready.txt")) ExitProcess(ERROR_BAD_PATHNAME);
"""
            + STATION_CHECK
            + start,
        )
    elif name == "IPCPipe.hpp":
        for key in (b"IW4x-Server", b"IW4x-Client"):
            unique(b'"' + key + b'"', b'"' + names[key] + b'"')
    elif name == "ConnectProtocol.cpp":
        # No shell registration or forwarding from the test copy.
        unique(
            b"    InstallProtocol();\n    EvaluateProtocol();",
            b"    // This private client has no URL handler.",
        )
    elif name == "FileSystem.cpp":
        # A fresh key is created by the normal engine on the lab's first join.
        # Store it beside the test copy, including when a launcher changes CWD.
        begin = buf.index(b"    PWSTR path;", buf.index(b"FileSystem::GetAppdataPath()"))
        end = buf.index(b"\n  }", begin)
        unique(
            buf[begin:end],
            b"""    wchar_t file[MAX_PATH]{};
    const DWORD length = GetModuleFileNameW(nullptr, file, MAX_PATH);
    if (!length || length >= MAX_PATH) throw std::runtime_error("Invalid lab client path");
    const auto root = std::filesystem::path(file).parent_path();
    if (!std::filesystem::is_regular_file(root / "ready.txt")) throw std::runtime_error("Lab marker missing");
    return root / "iw4x-lab-state-"""
            + slot.encode("ascii")
            + b"""";""",
        )
    return buf.replace(b"\n", b"\r\n") if b"\r\n" in original else buf


def verify(data: bytes, slot: str):
    if b"Discord: Connected as" in data or b"Discord: Ignoring join request" in data:
        raise ValueError("Unexpected presence callbacks in test client")
    if not all(
        marker + b"\0" in data
        for marker in (STATION_ENV, b"NtQueryObject", b"SetProcessWindowStation", b"OpenWindowStationA")
    ) or any(name + b"\0" in data for name in DISALLOWED_INPUT):
        raise ValueError("Isolated cursor protection missing or unsafe input import")
    for shared, private in symbols(slot).items():
        if shared + b"\0" in data or private + b"\0" not in data:
            raise ValueError("Client singleton or IPC endpoint is not isolated")
    if b"iw4x-lab-state-" + slot.encode("ascii") + b"\0" not in data:
        raise ValueError("Lab identity path missing")


@contextmanager
def overlay(checkout: Path, lab: Path, slot: str):
    """Call in a private source checkout with exclusive build access."""
    symbols(slot)
    marker = lab / "ready.txt"
    identity = lab / ("iw4x-lab-state-" + slot)
    if (
        marker.resolve() != marker
        or not marker.is_file()
        or marker.read_text().strip() != MARKER
        or identity.resolve() != identity
        or (identity.exists() and not identity.is_dir())
    ):
        raise ValueError("An independent lab copy is required")
    planned = {}
    for name in BASE:
        path = checkout / MODULES / name
        if path.resolve() != path or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(f"Expected independent source in {path}")
        original = path.read_bytes()
        planned[path] = (original, render(name, original, slot))
    changed = {}
    try:
        for path, (original, private) in planned.items():
            if path.read_bytes() != original:
                raise ValueError("Build source changed during preflight")
            path.write_bytes(private)
            changed[path] = (original, private)
        yield
    finally:
        conflicts = []
        for path, (original, private) in changed.items():
            if (
                path.resolve() != path
                or not path.is_file()
                or path.stat().st_nlink != 1
                or path.read_bytes() != private
            ):
                conflicts.append(path.name)
                continue
            path.write_bytes(original)
        if conflicts:
            raise ValueError(f"Test build saw external edits in {conflicts}")
