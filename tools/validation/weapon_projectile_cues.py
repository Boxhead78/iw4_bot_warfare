"""Check linked flight sounds for custom grenade weapons, including delayed bolts.

IW4 submits the sound on every active frame. A one-shot starts another voice
each frame. An optional single-shot trace checks actual voice starts. It
measures engine events only. Review the audible mix separately.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zipfile
from math import isfinite
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_local
from validation.weapon_action_cues import read_trace

ALIAS = struct.Struct("<7i7fi4fii3fi")
LOOP = 1


def takes(payload: bytes, name: str) -> int:
    """Check all variants of an inline IW4 alias list in the local armory."""
    if not re.fullmatch(r"bw_[a-z0-9_]{1,48}", name):
        raise ValueError(f"Unexpected flight alias {name}")
    label = name.encode("ascii") + b"\0"
    pos = payload.find(label)
    if pos < 12 or payload.find(label, pos + 1) != -1:
        raise ValueError(f"Missing or ambiguous flight alias {name}")
    text, entries, count = struct.unpack_from("<iii", payload, pos - 12)
    start = pos + len(label)
    if (text, entries) != (-1, -1) or not 1 <= count <= 8 or start + count * ALIAS.size > len(payload):
        raise ValueError(f"Invalid flight list {name}")
    for index in range(count):
        fields = ALIAS.unpack_from(payload, start + ALIAS.size * index)
        if fields[0] >> 28 != 3 or fields[5] != -1 or not 0 < fields[8] <= 1:
            raise ValueError(f"Unsupported sound header {name} take {index + 1}")
        if not fields[14] & LOOP:
            raise ValueError(f"Repeated one-shot {name} take {index + 1}")
    return count


def records(arsenal) -> dict[str, dict]:
    """Collect custom grenade flights and the corresponding first-person shots."""
    found = {}
    seen = set()
    with zipfile.ZipFile(arsenal) as archive:
        for record in archive.infolist():
            if record.is_dir() or not record.filename.startswith("weapons/mp/"):
                continue
            name = record.filename.removeprefix("weapons/mp/")
            data = archive.read(record).decode("latin1").split("\\")
            if len(data) % 2 == 0 and not data[-1]:
                data.pop()
            if name in seen or data[0] != "WEAPONFILE" or len(data) % 2 == 0:
                raise ValueError(f"Invalid or duplicate weapon {name}")
            seen.add(name)
            fields = {}
            for key, value in zip(data[1::2], data[2::2], strict=True):
                if fields.setdefault(key, value) != value:
                    raise ValueError(f"Ambiguous {key} for {name}")
            flight = fields.get("projectileSound", "")
            if fields.get("weaponType") == "grenade" and flight.startswith("bw_"):
                shots = {fields.get(key, "") for key in ("fireSoundPlayer", "lastShotSoundPlayer")}
                found[name] = {"flight": flight, "shots": sorted(shots - {""})}
    return found


def single_shot(lines, weapon: dict) -> dict[str, int]:
    """Require one owner shot and one sustained flight in a dedicated isolated scene."""
    flight = weapon["flight"]
    cues = [line for line in lines if line.startswith(("BWCUE78 ", "BWSTOP78 "))]
    _, events, _ = read_trace(cues)
    starts = [event for event in events if event.name == flight]
    launches = [event for event in events if event.name in weapon["shots"]]
    if len(launches) != 1 or len(starts) != 1:
        raise ValueError(f"{flight} expected one shot and flight, got {len(launches)} and {len(starts)}")
    shot, voice = launches[0], starts[0]
    if any(v.paused or not isfinite(v.gain) or v.gain <= 0 for v in (shot, voice)):
        raise ValueError(f"Inactive sound for {flight}")
    if shot.time > voice.time or voice.duration != 0:
        raise ValueError(f"Not an active flight after launch for {flight}")
    active = None
    for line in cues:
        kind, stamp, slot, playback, *data = line.split()
        if kind == "BWCUE78" and data[0] == flight:
            active = (slot, playback)
        if kind == "BWSTOP78" and active == (slot, playback):
            duration = int(stamp) - voice.time
            if duration > 0:
                return {"delay_ms": voice.time - shot.time, "lifetime_ms": duration}
            break
    raise ValueError(f"No recorded end of flight for {flight}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arsenal", type=Path)
    parser.add_argument("zone", type=Path)
    parser.add_argument("--trace", nargs=2, metavar=("WEAPON", "LOG"), action="append", default=[])
    args = parser.parse_args()
    weapons = records(args.arsenal)
    payload = field_local.payload(args.zone.read_bytes())
    for item in weapons.values():
        item["takes"] = takes(payload, item["flight"])
    for name, trace in args.trace:
        if name not in weapons:
            parser.error(f"No custom grenade sound for {name}")
        with Path(trace).open(encoding="utf-8", errors="replace") as stream:
            observed = single_shot(stream, weapons[name])
        weapons[name].setdefault("flights", []).append(observed)
    print(json.dumps(weapons, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
