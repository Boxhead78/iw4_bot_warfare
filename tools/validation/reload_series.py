"""Audit isolated reload trials against the actual profile and attachment list.

The server supplies the ammunition changes. Match the first-person poses
on its game clock and the weapon countdown, then measure the rigid mesh.
Retain incomplete runs. Never override an observed failure with a retry.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
from validation import magazine_contact as contact


@dataclass(frozen=True)
class Fit:
    normal: str
    extended: str
    carry: tuple[tuple[int, int], tuple[int, int]]
    joint: str = "tag_clip"
    hand: str = "le"


# Only include a profile once its drop, pickup and seating phases have
# been identified on the linked model, including its extended magazine.
FITS = {"m4commando": Fit("tag_mag_standard", "tag_xmags", ((645, 1407), (668, 1434)))}


def combinations(key):
    info = arsenal_profiles.PROFILES[key]
    return {
        arsenal_profiles.weapon_name(key, options): options for options in arsenal_profiles.variants(info)
    }


@dataclass
class Trial:
    slot: str
    start: int
    name: str
    counts: list
    end: int | None = None
    final: tuple | None = None
    loaded: int | None = None


def trials(lines):
    current = None
    used = set()
    for line in lines:
        fields = line.split()
        if len(fields) < 3 or fields[0] != "QA":
            continue
        _, stamp, event, *args = fields
        if event == "readySlot":
            if current is not None or len(args) < 3 or args[0] in used:
                raise ValueError("Overlapping or repeated reload probe")
            used.add(args[0])
            current = Trial(args[0], int(stamp), args[-2], [], loaded=int(args[-1]))
        elif current is not None and event == "count":
            if len(args) != 3 or args[0] != current.name:
                raise ValueError("Weapon changed during reload probe")
            if current.counts and int(stamp) < current.counts[-1][0]:
                raise ValueError("Ammunition clock moved backwards")
            current.counts.append((int(stamp), int(args[1]), int(args[2])))
        elif event == "reloadend":
            if current is None or len(args) != 4 or args[:2] != [current.slot, current.name]:
                raise ValueError("Mismatched reload end")
            current.end = int(stamp)
            current.final = tuple(map(int, args[2:]))
            if current.end <= current.start or any(
                not current.start <= t <= current.end for t, *_ in current.counts
            ):
                raise ValueError("Invalid probe time")
            yield current
            current = None
    if current is not None:
        yield current


def classify(shot, poses, info, fit, capacity, surface):
    base = {"weapon": shot.name, "slot": shot.slot, "action": "unknown", "status": "incomplete"}
    if shot.end is None or not shot.counts:
        return base
    first = shot.counts[0][1]
    if first != shot.loaded:
        return {**base, "status": "ammunition"}
    empty = first == 1
    base["action"] = "empty" if empty else "partial"
    expected = (
        [(1, capacity * 2), (0, capacity * 2), (capacity, capacity)]
        if empty
        else [(capacity - 9, capacity * 2), (capacity, capacity * 2 - 9)]
    )
    if [pair[1:] for pair in shot.counts] != expected or shot.final != expected[-1]:
        return {**base, "status": "ammunition"}
    reloads = [row for row in poses if row[1] == shot.name and row[2] == 8]
    if not reloads:
        return base
    duration = info.empty if empty else info.reload
    finish = reloads[0][0] + reloads[0][3]
    begin = finish - duration
    a, b = fit.carry[int(empty)]
    if not 0 < a < b < duration:
        raise ValueError("Invalid fitted interval")
    credit = shot.counts[-1][0]
    if begin < shot.start - 55 or finish > shot.end:
        return base
    # The server may not credit the magazine while it is still carried
    # or after the gun has already returned to idle. The precise visual
    # and audible timing still needs a review of the rendered sequence.
    if not begin + b <= credit <= finish:
        return {**base, "status": "timing", "refill_ms": credit - begin}
    details = contact.inspect(
        poses, shot.name, begin + a, begin + b, surface, fit.joint, fit.hand, finish=finish
    )
    return {**base, **details, "refill_ms": credit - begin, "capacity": capacity}


def stream(segments, frames):
    # Keep one action in memory even on a large variant run. The server
    # prints readySlot just before the command is sent to the game.
    row = next(frames, None)
    previous = -1
    for shot in segments:
        if shot.start <= previous:
            raise ValueError("Reload clock reset or overlapping slots")
        window = []
        while row is not None and (shot.end is None or row[0] <= shot.end):
            if row[0] >= shot.start - 20:
                window.append(row)
            row = next(frames, None)
        previous = shot.end if shot.end is not None else shot.start
        yield shot, window


def summarize(expected, rows):
    required = {(name, act) for name in expected for act in ("partial", "empty")}
    complete = {}
    failed = []
    for row in rows:
        key = (row["weapon"], row["action"])
        if row["weapon"] not in expected or (row["status"] == "contact" and key not in required):
            raise ValueError("Unexpected weapon or action")
        if row["status"] == "contact":
            complete.setdefault(key, row)
        elif row["status"] != "incomplete" or row.get("lost"):
            failed.append(row)
    missing = sorted(required - complete.keys())
    return {
        "status": "failed" if failed else "incomplete" if missing or not required else "passed",
        "expected": len(required),
        "covered": len(complete),
        "samples": sum(r["samples"] for r in complete.values()),
        "peak": max((r["peak"] for r in complete.values()), default=None),
        "attempts": dict(Counter(r["status"] for r in rows)),
        "missing": missing,
        "failures": failed,
    }


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            value.update(chunk)
    return value.hexdigest()


def audit(key, model, runs, *, axes=False):
    fit = FITS[key]
    info = arsenal_profiles.PROFILES[key]
    variants = combinations(key)

    @lru_cache(maxsize=2)
    def mesh(part):
        return contact.mesh_triangles(model, part, fit.joint)

    results = []
    inputs = {}
    for run in runs:
        events = run.with_name(run.name + "_server") / "bw_uiqa.log"
        poses = run / "stdout.txt"
        if run.name in inputs:
            raise ValueError("Duplicate probe")
        inputs[run.name] = {"events": digest(events), "poses": digest(poses)}
        with events.open(encoding="latin1") as source:
            actions = list(trials(source))
        if not actions:
            raise ValueError("No reload probes")
        poses_for_run = contact.recording(poses, fit.joint, axes=axes)
        for shot, window in stream(actions, poses_for_run):
            if shot.name not in variants:
                raise ValueError("Unrecognized attachment combination")
            extended = "xmags" in variants[shot.name]
            count = info.magazine
            if extended:
                count = info.extended or int(count * 1.5)
            row = classify(shot, window, info, fit, count, mesh(fit.extended if extended else fit.normal))
            results.append({"run": run.name, **row})
    return {
        "profile": key,
        "source": digest(model),
        "inputs": inputs,
        **({"axes": "BWAXIS92"} if axes else {}),
        **summarize(variants, results),
        "details": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=sorted(FITS))
    parser.add_argument("model", type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--details", action="store_true")
    parser.add_argument(
        "--axes", action="store_true", help="require the live BWAXIS92 transform on every sample"
    )
    args = parser.parse_args()
    result = audit(args.profile, args.model, args.runs, axes=args.axes)
    if not args.details:
        del result["details"]
    print(json.dumps(result, sort_keys=True))
    return {"passed": 0, "failed": 1, "incomplete": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
