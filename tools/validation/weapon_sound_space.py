"""Check which IW4 sound channels the private weapon files actually use.

The sound prefix does not describe the listener. Compare both perspectives
against the weapon fields, then verify every take in the linked zone. The
optional private trace confirms the channel layout in the running engine.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_local

# Channel numbers come from the mounted IW4 sound table. One local animation
# can play several notes on separate channels. Never repurpose those notes.
WORLD = {3, 16, 21}
PLAYER = {17, 25, 27}
CHANNELS = {
    3: ("auto", 1),
    16: ("reload", 1),
    17: ("reload2d", 0),
    21: ("weapon", 1),
    25: ("local", 0),
    27: ("local3", 0),
}
NOTES = "notetrackSoundMap"
# These first-person markers have a dedicated layer in the combined pack.
# They are exceptions only as animation notes. Owner fields still require 2D.
LAYER = {
    "bw_cf_134": 3,
    "bw_cf_144": 3,
    "bw_cf_386": 3,
    "bw_cf_464": 3,
    "bw_cf_532": 16,
    "bw_cf_572": 3,
    "bw_cf_7113": 3,
    "bw_cf_8142": 3,
}
ALIAS = struct.Struct("<7i7fi4fii3fi")
HEADER = re.compile(b"\xff" * 8 + rb"([\x01-\x08])\x00\x00\x00(bw_[a-z0-9_]{1,48})\x00")


def bindings(arsenal):
    """Return each custom alias and the fields which reference it."""
    seen = set()
    uses = collections.defaultdict(set)
    with zipfile.ZipFile(arsenal) as archive:
        for record in archive.infolist():
            if record.is_dir() or not record.filename.startswith("weapons/mp/"):
                continue
            name = record.filename.casefold()
            parts = archive.read(record).decode("latin1").split("\\")
            if len(parts) % 2 == 0 and not parts[-1]:
                parts.pop()
            if name in seen or parts[0] != "WEAPONFILE" or len(parts) % 2 == 0:
                raise ValueError(f"Invalid or duplicate weapon {name}")
            seen.add(name)
            fields = {}
            for key, value in zip(parts[1::2], parts[2::2], strict=True):
                if not key or fields.setdefault(key, value) != value:
                    raise ValueError(f"Ambiguous {key} for {name}")
                if "sound" not in key.lower():
                    continue
                if key == NOTES:
                    cues = []
                    for pair in value.splitlines():
                        tokens = pair.split()
                        if len(tokens) != 2:
                            raise ValueError(f"Invalid sound marker in {name}")
                        cues.append(tokens[1])
                else:
                    cues = [value]
                for cue in cues:
                    if cue.startswith("bw_"):
                        if not re.fullmatch("bw_[a-z0-9_]{1,48}", cue):
                            raise ValueError(f"Unexpected sound in {name}.{key}")
                        uses[cue].add(key)
    if not uses:
        raise ValueError("No private weapon references")
    return dict(uses)


def groups(uses):
    world = {
        cue for cue, fields in uses.items() if any("Player" not in key and key != NOTES for key in fields)
    }
    player = {cue for cue, fields in uses.items() if any("Player" in key for key in fields)}
    notes = {cue for cue, fields in uses.items() if NOTES in fields}
    shared = world & (player | notes)
    if shared:
        raise ValueError(f"World effect shared with a local effect {min(shared)}")
    return world, player, notes


def records(data, uses):
    """One linear scan over the unencrypted, linked local archive."""
    found = {}
    for match in HEADER.finditer(data):
        name = match[2].decode("ascii")
        if name not in uses:
            continue
        count = match[1][0]
        if name in found or match.end() + count * ALIAS.size > len(data):
            raise ValueError(f"Ambiguous or truncated alias {name}")
        entries = []
        for i in range(count):
            start = match.end() + i * ALIAS.size
            row = ALIAS.unpack_from(data, start)
            if (
                row[0] >> 28 != 3
                or row[5] != -1
                or not 0 < row[7] <= row[8] <= 1
                or not 0 <= row[11] < row[12] <= 2500000
            ):
                raise ValueError(f"Invalid alias {name} take {i + 1}")
            entries.append((start, row))
        found[name] = entries
    missing = set(uses) - found.keys()
    if missing:
        raise ValueError(f"Missing linked sound {min(missing)}")
    return found


def runtime(lines):
    channels = {}
    aliases = {}
    for line in lines:
        if line.startswith("BWBUS92 "):
            _, number, name, spatial, *_ = line.split()
            item = name, int(spatial)
            if channels.setdefault(int(number), item) != item:
                raise ValueError(f"Channel changed during the trace {number}")
        elif line.startswith("BWCHANNEL bw_"):
            _, alias, count, bus, *_ = line.split()
            item = int(count), int(bus)
            if aliases.setdefault(alias, item) != item:
                raise ValueError(f"Inconsistent runtime alias {alias}")
    for idx, desc in CHANNELS.items():
        if channels.get(idx) != desc:
            raise ValueError(f"Missing or different sound channel {idx}")
    return aliases


def verify(uses, data, trace=None):
    world, player, notes = groups(uses)
    linked = records(data, uses)
    actual = runtime(trace) if trace is not None else None
    counts = collections.Counter()
    for name, rows in linked.items():
        for i, (_, row) in enumerate(rows):
            bus = (row[14] >> 9) & 63
            expected = WORLD if name in world else PLAYER
            # A few model-local notes deliberately use an independent spatial
            # layer. They are never the remote action channel of another gun.
            if name in notes and name not in player and name in LAYER:
                expected = PLAYER | {LAYER[name]}
            if bus not in expected:
                raise ValueError(f"Wrong channel {bus} for {name} take {i + 1} {sorted(uses[name])}")
            if actual is not None and actual.get(name) != (len(rows), bus):
                raise ValueError(f"Runtime mismatch for {name} take {i + 1}")
            counts[bus] += 1
    return {
        "aliases": len(linked),
        "world": len(world),
        "player": len(player),
        "notes": len(notes),
        "takes": sum(counts.values()),
        "channels": dict(counts),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weapons", type=Path)
    parser.add_argument("zone", type=Path)
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()
    traces = args.trace.read_text(encoding="latin1").splitlines() if args.trace else None
    print(
        json.dumps(
            verify(bindings(args.weapons), field_local.payload(args.zone.read_bytes()), traces), indent=2
        )
    )


if __name__ == "__main__":
    main()
