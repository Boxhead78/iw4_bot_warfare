"""Resolve the shepherd from an installed IW4x map without repacking map assets.

The game reads base map references through the mod search path. For a user
map it reads the adjacent arena file directly, outside the mod. Limit that
edit to the exact approved port metadata and let deploy.py back it up.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import zipfile

from stage_ports import digest, read_catalog, rotation

BASE = "mp/basemaps.arena"
TABLE = "mp/bw_hounds.csv"
ZONE = "zone/iw4x/x86/dlc/mp_nuked.ff"
ZONE_DIGEST = "8b3a4f094dd4359e04de49fc37bfe7d510a3564bd2090c48fb6cd6d8706d04ce"
LOCAL = {"mp_nuked", "mp_firingrange"}
# A distinct zone key is essential. With a bare mp_nuked, IW4x may
# retain the dependency (whose world is suppressed) on the very next
# rotation to Nuketown. The relative spelling resolves the same local
# file, but allows the engine to load its playable world independently.
ROW = b'\tdependency   "./mp_nuked"\r\n'
HEADER = b"map,dependency\n"


def read_base(archives: list[Path], zone: Path) -> bytes:
    if not zone.is_file() or digest(zone) != ZONE_DIGEST:
        raise ValueError("Check the installed IW4x DLC zone before enabling the shepherd")
    found = set()
    for path in archives:
        if path.is_file():
            with zipfile.ZipFile(path) as archive:
                if archive.namelist().count(BASE) != 1:
                    raise ValueError(f"Missing or ambiguous map catalogue in {path}")
                found.add(archive.read(BASE))
    if len(found) != 1:
        raise ValueError("Inconsistent local map catalogues")
    return found.pop()


def port(data: bytes, name: str, expected: str, *, compact=False) -> bytes:
    # A second deployment can only accept an exact instance of our first edit.
    original = data.replace(ROW + b"}", b"}", 1)
    if (hashlib.sha256(original).hexdigest() != expected or original.count(b"{") != 1
            or original.count(b"}") != 1 or b"dependency" in original.lower()
            or re.findall(rb'(?mi)^\s*map\s+"(\w+)"\s*$', original) != [name.encode("ascii")]):
        raise ValueError(f"Protecting unrecognized map metadata for {name}")
    updated = original.replace(b"}", ROW + b"}")
    if data not in (original, updated):
        raise ValueError(f"Ambiguous dependency for {name}")
    return original if compact else updated


def rel(name: str) -> str:
    return f"usermaps/{name}/{name}.arena"


def files(base: bytes | None = None, *, compact=False, recordings=False) -> dict[str, bytes]:
    if recordings and not compact:
        raise ValueError("Private sound events require the local zone")
    if compact:
        if base is not None:
            raise ValueError("A local character package needs no map dependency")
        # No shared metadata or full map load. The local zone supplies
        # differently named animations even on maps that have the dog.
        header = "map,dependency,armor" + (",audio" if recordings else "")
        suffix = ",bw_sound" if recordings else ""
        table = header + "\n" + "".join(
            f"{name},bw_patrol,so_takeover_estate{suffix}\n" for name in sorted(rotation())
        )
        return {TABLE: table.encode("ascii")}
    if base is None:
        return {TABLE: HEADER}
    plans = rotation()
    stock = {name for name, row in plans.items() if row[0] == "stock"}
    if stock | set(read_catalog()) != set(plans) or not LOCAL <= stock or b"dependency" in base.lower():
        raise ValueError("Review native map dependencies against this rotation")
    pattern = rb'\bmap\s+"(mp_\w+)"'
    names = [name.decode("ascii") for name in re.findall(pattern, base)]
    if not stock <= set(names) or len(names) != len(set(names)):
        raise ValueError("Missing or repeated stock map")

    def attach(match: re.Match) -> bytes:
        if match[1].decode("ascii") in stock - LOCAL:
            return match[0] + b'\n    dependency  "./mp_nuked"'
        return match[0]

    text = re.sub(pattern, attach, base)
    if len(text) >= 32768:
        raise ValueError("Expanded base map catalogue is too large")
    table = HEADER + "".join(f"{name},mp_nuked\n" for name in sorted(set(plans) - LOCAL)).encode("ascii")
    return {BASE: text, TABLE: table}
