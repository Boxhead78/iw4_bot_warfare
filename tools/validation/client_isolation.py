"""Temporary source overlay for a private, independently built IW4x test client.

The release patcher does not import this module. Keep the client's singleton,
IPC endpoints, URL handler and persistent identity separate from normal play.
Keep the game activity of test clients out of Discord.
Leave SteamUser, Auth, signatures and connection checks intact on both sides.
"""

from __future__ import annotations

import re
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

MODULES = Path("src/Components/Modules")
BASE = {
    "Discord.cpp": "5be11d77006034fe20ebea1b8c1f7346b46b3d341240ab47a407795e155d302a",
    "Singleton.cpp": "97f302191c904065078690d631375891485f4891497ccd71664dc0ff64959c54",
    "IPCPipe.hpp": "37c8160f7be792c833c42b09dcdad6505d754f3cb702162e9004bf12e39b296f",
    "ConnectProtocol.cpp": "2c6a647cc48a87369ed3cb471657734e1a55350db8916fd1a870175eb2ff71bb",
    "FileSystem.cpp": "10a9e86e33878847e3c68333ec28e25e8e53d2960092eed0027957811f18ec62",
}
MARKER = "Fresh isolated test instance"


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

    if name == "Discord.cpp":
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
