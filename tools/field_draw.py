"""Resolve competing owner draw cues on six verified IW3 and IW5 profiles.

Run against private, fully bound weapons. Every draw animation must carry
its own lift before removing the shared fallback. The two empty IW3 quick
tracks get the matching regular lift with the exact same transform keys.
First-raise fields for a different listener are independent.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Lift:
    local: str
    remote: str
    marker: str
    regular: str
    quick: str = ""
    first: str = ""
    first_marker: str = ""
    tail: str = ""


PROFILES = {
    "m4classic": Lift("014", "013", "071", "5", "8", "7", "072"),
    "g36c": Lift("014", "013", "101", "5", "7"),
    "m60e4": Lift("014", "013", "137", "4"),
    "fad": Lift("568", "569", "7036", "03", first="05"),
    "fmg9": Lift("718", "719", "7048", "03", tail="7049"),
    "mp412": Lift("718", "719", "7111", "02", tail="7112"),
}
SLOTS = ("raiseAnim", "firstRaiseAnim", "quickRaiseAnim", "emptyRaiseAnim")


@lru_cache(maxsize=1)
def targets():
    from arsenal_profiles import PROFILES as guns
    from arsenal_profiles import variants, weapon_name

    return {
        "weapons/mp/" + weapon_name(key, options): key for key in PROFILES for options in variants(guns[key])
    }


def clips(key):
    item = PROFILES[key]
    return tuple(
        f"viewmodel_bw_h_{key}_{slot or item.regular}"
        for slot in (item.regular, item.first, item.quick, item.regular)
    )


def expected(key, slot):
    item = PROFILES[key]
    lead = (item.first_marker if slot == "firstRaiseAnim" else "") or item.marker
    return tuple("bw_cf_" + marker for marker in (lead, item.tail) if marker)


def update(path, data, events):
    """Apply only after every corresponding marker was read back from the zone."""
    key = targets().get(path)
    if key is None:
        return data
    parts = data.decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) % 2 != 1:
        raise ValueError(f"Malformed weapon {path}")
    fields = dict(zip(parts[1::2], parts[2::2], strict=True))
    if "" in fields or len(fields) != len(parts) // 2:
        raise ValueError(f"Duplicate or empty key on {path}")
    rows = fields.get("notetrackSoundMap", "").splitlines()
    lookup = dict(row.split() for row in rows)
    if len(lookup) != len(rows) or len(lookup) > 16:
        raise ValueError(f"Ambiguous cue map on {path}")
    item = PROFILES[key]
    for slot, clip in zip(SLOTS, clips(key), strict=True):
        if fields.get(slot) != clip or clip not in events:
            raise ValueError(f"Unexpected animation for {path}.{slot}")
        labels = tuple(events[clip])
        if labels != expected(key, slot) or any(lookup.get(name) != name for name in labels):
            raise ValueError(f"Unverified lift for {path}.{slot}")
    if (
        fields.get("raiseSoundPlayer") not in ("bw_cf_" + item.local, "")
        or fields.get("firstRaiseSoundPlayer")
        or fields.get("raiseSound") != "bw_cf_" + item.remote
        or fields.get("firstRaiseSound") != fields["raiseSound"]
    ):
        raise ValueError(f"Different draw sounds on {path}")
    parts[2 + 2 * parts[1::2].index("raiseSoundPlayer")] = ""
    return "\\".join(parts).encode("ascii")


def add_markers(bank, zone, read):
    """Keep weapon-specific IW3 lifts available during a fast switch."""
    from field_bolt import Clip

    for key, item in PROFILES.items():
        if not item.quick:
            continue
        normal, _, quick, _ = clips(key)
        source = read(zone, normal)
        clip = read(zone, quick)
        marker = "bw_cf_" + item.marker
        if (
            [(zone.slots[k], t) for k, t in source.notes] != [(marker, 0.0), ("end", 1.0)]
            or clip.frames != 23
            or [(zone.slots[k], t) for k, t in clip.notes] != [("end", 1.0)]
        ):
            raise ValueError(f"Unexpected regular or quick markers for {key}")

        def copy(tracks):
            return {bank.slot(zone.slots[k]): values for k, values in tracks.items()}

        notes = [(bank.slot(marker), 0.0), (bank.slot("end"), 1.0)]
        bank.store(quick, Clip(clip.head, clip.frames, notes, copy(clip.rotations), copy(clip.positions)))
