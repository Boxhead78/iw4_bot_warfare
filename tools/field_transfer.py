"""Import only the validated private IW5/T6 hand motions into a local build."""

from __future__ import annotations

import csv
import hashlib
import io
import re
import struct
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import field_bolt
import field_cadence
import field_contacts
import field_feed
import field_local
from field_classic_pose import Reel

ANIMATIONS = "a12f34a14c456e594d79340ae05ecb66453805c23c18816587c515c4e1544389"
BINDINGS = "84f6fcbe7f88e09998c6511f0fc58b3b875ccd79ef13d694f752fd2d4f0bbaf0"


def reviewed(folder: Path, name: str, expected: str) -> bytes:
    path = folder / name
    if path.resolve() != path.absolute() or not path.is_file() or path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError(f"Missing or redirected private animation input {name}")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unreviewed private animation input {name}")
    return data


def preflight(folder: Path) -> None:
    for name, digest in (
        ("motions.ff", ANIMATIONS),
        ("motions.csv", BINDINGS),
        (field_cadence.COMPILED, field_cadence.COMPILED_SHA),
    ):
        reviewed(folder, name, digest)


def incoming(folder: Path):
    # The only accepted input is the prepared IW4 motion archive. No
    # foreign game, executable, script or weapon definition is loaded.
    raw = field_local.payload(reviewed(folder, "motions.ff", ANIMATIONS))
    rows = list(csv.DictReader(io.StringIO(reviewed(folder, "motions.csv", BINDINGS).decode("utf-8-sig"))))
    n, refs, count, _ = struct.unpack_from("<4I", raw, 40)
    if not 0 < n < 65536 or refs != 0xFFFFFFFF or count != len(rows):
        raise ValueError("Unexpected local action table")
    slots = []
    end = 56 + 4 * n
    for (offset,) in struct.iter_unpack("<I", raw[56:end]):
        if not offset:
            slots.append("")
        else:
            p = raw.index(0, end)
            slots.append(raw[end:p].decode("ascii"))
            end = p + 1
    zone = SimpleNamespace(b=raw, slots=slots)
    offsets = {
        m[0][:-1].decode("ascii"): (raw[m.start() - 88 : m.start()], m.end())
        for m in re.finditer(rb"viewmodel_bw_h_[a-z0-9_]{2,90}\x00", raw)
    }
    if len(offsets) != count or set(offsets) != {row["target"] for row in rows}:
        raise ValueError("Invalid local overlay inventory")
    return zone, offsets, rows


def remap(destination, received, original, clip):
    if (
        original.frames != clip.frames
        or original.head[16] != clip.head[16]
        or original.head[40:48] != clip.head[40:48]
    ):
        raise ValueError("Transferred motion would change weapon timing")
    tags = {destination.slots[i]: i for i in original.rotations}
    if (
        len(tags) != len(original.rotations)
        or len(tags) != len(clip.rotations)
        or set(clip.positions) != set(clip.rotations)
        or set(original.positions) != set(original.rotations)
        or set(tags) != {received.slots[i] for i in clip.rotations}
    ):
        raise ValueError("Transferred motion would change weapon joints")

    def rewrite(tracks):
        return {tags[received.slots[i]]: v for i, v in tracks.items()}

    # Sound aliases are numbered by the selected local build. They can
    # move when another gun is added. Never use the donor's event table.
    return field_bolt.Clip(
        clip.head, clip.frames, original.notes, rewrite(clip.rotations), rewrite(clip.positions)
    )


def apply(reel, profiles, folder: Path, *, track=None):
    source, offsets, rows = incoming(folder)
    approved = {name: u for u, profile in profiles.items() for name in profile["clips"].values()}
    if not offsets.keys() <= approved.keys() or not offsets.keys() <= reel.actions.keys():
        raise ValueError("A required local target is missing")
    result = Reel()
    result.slots, result.lookup = reel.slots.copy(), reel.lookup.copy()
    timing, extra = {}, {}
    if track is not None:
        timing, extra = field_cadence.perform(folder, rows, profiles, track, reviewed)
    by_key = {}
    repeaters = {row["profile"] for row in rows if row["magazine"] == "tube"}
    for uid in sorted(repeaters):
        pieces = {
            r["action"]: r["target"] for r in rows if r["profile"] == uid and r["action"].startswith("reload")
        }
        if set(pieces) != {"reloadAnim", "reloadStartAnim", "reloadEndAnim"}:
            raise ValueError(f"{uid}: missing part of the shell-loading sequence")
        original, donor = {}, {}
        for stage, key in pieces.items():
            body = reel.actions[key]
            held = SimpleNamespace(b=body, slots=reel.slots)
            original[stage] = field_feed.Motion(held, field_bolt.decode(held, body[:88], 89 + len(key)))
            donor[stage] = field_feed.Motion(source, field_bolt.decode(source, *offsets[key]))
        adapted = field_contacts.three_part(donor, original, uid)
        by_key.update({pieces[k]: clip for k, clip in adapted.items()})
    fitted, cues = [], 0
    for row in rows:
        key, uid = row["target"], row["profile"]
        if approved[key] != uid:
            raise ValueError(f"Unexpected motion target {key}")
        data = reel.actions[key]
        target = SimpleNamespace(b=data, slots=reel.slots)
        old = field_bolt.decode(target, data[:88], 89 + len(key))
        clip = field_bolt.decode(source, *offsets[key])
        method = row["magazine"]
        if key in by_key:
            clip = by_key[key]
            fitted.append(key)
        elif field_contacts.addresses(uid, method):
            clip = field_contacts.fit(
                field_feed.Motion(source, clip),
                field_feed.Motion(target, old),
                uid,
                method,
                int(row["iw4_event"]),
            )
            fitted.append(key)
        replacement = remap(target, source, old, clip)
        if key in timing:
            retained = [(i, t) for i, t in replacement.notes if not reel.slots[i].startswith("bw_cf_")]
            events = retained + [(result.slot(code), t) for code, t in timing[key]]
            replacement = replace(replacement, notes=sorted(events, key=lambda pair: pair[1]))
        cues += sum(result.slots[i].startswith("bw_cf_") for i, _ in replacement.notes)
        result.store(key, replacement)
    added = set(result.slots[len(reel.slots) :])
    if result.slots[: len(reel.slots)] != reel.slots or not added <= {a for uid in extra for a in extra[uid]}:
        raise ValueError("Unexpected script name added by transfer")
    reel.slots, reel.lookup = result.slots, result.lookup
    reel.actions.update(result.actions)
    return {
        "profiles": len({r["profile"] for r in rows}),
        "actions": len(result.actions),
        "contact": fitted,
        "sounds": cues,
        "retimed": len(timing),
        "additional": extra,
    }
