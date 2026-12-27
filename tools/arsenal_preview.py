"""Local class-preview rows for IW4x. These never enter the numeric weapon list."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import NamedTuple
import re
import zipfile

from arsenal_profiles import PROFILES, profile_options
from career import MOUNTS

TABLE = "mp/statstable.csv"
TEXT = "localizedstrings/bw_arms.str"
FILES = {TABLE, TEXT}
SUPPORTED = "d27d9b698d0e34ab31f723512527f49712767a025f562e329fb7dc7a27319d13"
POPUP = "ui_mp/emz_macros.inc"
POPUP_SHA = "5fab46de1bf52f1d1ee3cbcdb6575773447cf7ab9326271ddb0eb3e8b75e322d"


class Source(NamedTuple):
    table: bytes
    popup: bytes


WINDOW = 15
START = 'localvarint("bwGunTop")'


def row_window(index):
    visible = f"{index} >= {START} && {index} < {START} + {WINDOW}"
    position = f"exp rect y ( 4 + 20 * ( {index} - {START} ) )"
    return visible, position


def menu(front, source):
    """Keep local weapon macros, scroll their three layers as one row.

    A profile can have weaponNew, camoNew or attachmentNew set on a weapon
    whose new career requirement is higher. Do not clear any of those bits.
    Defer the New badge until the lock goes away. Apply this to this menu's
    private include only. Other users of the macros are untouched.
    """
    if source is None:
        return front
    include = f'#include "{POPUP}"'.encode("ascii")
    if front.count(include) != 1 or hashlib.sha256(source.popup).hexdigest() != POPUP_SHA:
        raise ValueError("Unrecognized IW4x weapon buttons. Check local changes before updating.")
    visible, position = (s.encode("ascii") for s in row_window("itemNum"))
    frame = rb"rect (?:-64|162) \(4 \+ \(itemNum\*20\)\) (?:336|40) 20 1 1"
    data, rects = re.subn(frame, lambda m: m[0] + b" " + position, source.popup)
    data, marks = re.subn(rb'visible when \( ', b'visible when ( ' + visible + b' && ', data)
    data, buttons = re.subn(rb'(group "mw2_popup_button"[^{}]*?)visible 1',
                             lambda m: m[1]+b'visible when ( '+visible+b' )', data)
    pattern = rb'(?=\( getplayerdata\( "weaponNew")'
    data, badges = re.subn(pattern, rb'isitemunlocked( weaponArg ) && ', data)
    if (rects, marks, buttons, badges) != (9, 6, 3, 3):
        raise ValueError("Unexpected weapon button or badge count")
    return front.replace(include, data.rstrip(b"\r\n"))


def matching(sources):
    if not sources or len(set(sources)) != 1:
        raise ValueError("Missing or inconsistent client/server preview table")
    return sources[0]


def read(paths):
    sources = []
    for path in paths:
        if not path.is_file():
            continue
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if TABLE not in names and POPUP not in names:
                sources.append(None)
                continue
            if any(names.count(ref) != 1 or archive.getinfo(ref).file_size > 250_000 for ref in (TABLE, POPUP)):
                raise ValueError("Invalid IW4x preview table or class buttons")
            sources.append(Source(archive.read(TABLE), archive.read(POPUP)))
    return matching(sources)


def local(root: Path) -> Source:
    value = read([root / name for name in MOUNTS])
    if not value:
        raise ValueError("No IW4x weapon table")
    return value


def preview_key(key):
    return "bw_view_" + key


def ratings(info):
    """Five class-card bars on IW4's 0..100 scale. These are UI estimates.

    Use the actual recoil coefficient, damage endpoints, falloff, shot
    interval and move scale. Pistol and machine-pistol bars compare against
    their own class. Movement uses the game's narrow range of multipliers.
    """
    pistol = info.platform in {"usp", "beretta", "coltanaconda"}
    machine_pistol = info.platform in {"tmp", "glock", "beretta393"}
    stability = 130 - 60 * info.kick
    power = 1.65 * info.near + 1.5 * info.far - 39
    reach = (info.range_start + info.range_end) / 40
    cadence = 6000 / info.interval - 6
    mobility = 66 + (info.speed - .95) * 680
    if info.platform == "spas12":
        # Per pellet damage and a pump cycle give different scales.
        power = info.near * 2.26
        cadence = 29000 / (info.interval + info.cycle_ms)
        mobility -= 21
    elif info.platform == "cheytac":
        # Reticle precision before the shot and the complete bolt cycle.
        stability = 107 - 9 * info.kick
        power = info.near * 1.4
        cadence = 22000 / (info.interval + info.cycle_ms)
    elif info.platform in {"barrett", "wa2000"}:
        stability = 108 - 12 * info.kick
        power = info.near * 1.35
        reach = (info.range_start + info.range_end) / 75
        cadence = 8900 / info.interval
    elif info.view == "bw_executioner":
        power = info.near * 3.65
        reach = (info.range_start + info.range_end) / 39
        stability -= 7
    elif pistol:
        stability -= 10
        power -= 30
        reach *= 1.4
        cadence *= 1.8
    elif machine_pistol:
        power += 23
        reach *= 1.35
    if pistol or machine_pistol:
        mobility -= 50
    return tuple(str(min(100, max(1, round(n)))) for n in (stability, power, reach, cadence, mobility))


def files(source):
    if source is None:
        return {}
    base = source.table
    if hashlib.sha256(base).hexdigest() != SUPPORTED:
        raise ValueError("Unrecognized IW4x weapon table. Check local changes before updating.")
    original = base.decode("ascii").splitlines()
    parents = {line.split(",")[4]: line.split(",") for line in original[1:]}
    additions = []
    text = ['VERSION "1"']
    for key, weapon in PROFILES.items():
        name = preview_key(key)
        if name in parents or not re.fullmatch(r"[a-z0-9_]+", name):
            raise ValueError("Duplicate or invalid class preview key")
        if not re.fullmatch(r"[a-zA-Z0-9. -]+", weapon.label):
            raise ValueError("Unsafe preview label")
        # No numeric id, no challenge reference, no "weapon_" type. The
        # server and class code continue to see the original 0..149 slots.
        # The Bling preview reads columns 11 and 12 for mount visibility.
        parent = parents[weapon.platform]
        label = "BW_WEAPON_" + key.upper()
        art = "card_" + weapon.view if weapon.view.startswith("bw_") else parent[6]
        added = [""] * 27
        added[0], added[2], added[3], added[4], added[6] = name, "preview", label, name, art
        options = profile_options(weapon)
        added[11:11+len(options)] = options
        added[22:27] = ratings(weapon)
        additions.append(",".join(added))
        text.extend([f'REFERENCE "{label}"', f'LANG_ENGLISH "{weapon.label}"'])
    newline = b"\r\n" if b"\r\n" in base else b"\n"
    suffix = newline.join(row.encode("ascii") for row in additions) + newline
    return {TABLE: base + (b"" if base.endswith(b"\n") else newline) + suffix,
            TEXT: ("\n".join([*text, "ENDMARKER"]) + "\n").encode("ascii")}
