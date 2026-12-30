"""Check owner-side draw, stow and reload cues in one isolated gameplay trace.

Read the linked weapon fields, animation slots and resolved marker aliases.
Require a sound source for each observed action and match each start to
its timing. Count a sustained voice once. Review the final mix separately.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from itertools import pairwise
from math import isfinite
from pathlib import Path

# (predicted weapon state, requested animation): (clip slot, local sound slot, label)
ACTIONS = {
    (1, 11): (13, 19, "draw"),
    (1, 12): (14, 21, "first draw"),
    (1, 20): (19, 19, "quick draw"),
    (8, 13): (9, 11, "reload"),
    (8, 14): (10, 13, "empty reload"),
    (10, 15): (11, 15, "reload start"),
    (12, 16): (12, 17, "reload end"),
    (3, 10): (16, 23, "stow"),
    (4, 19): (20, 23, "quick stow"),
}
OWNER_CHANNELS = {3, 17, 27}
SILENT = {"viewmodel_small", "viewmodel_medium", "viewmodel_large", "end"}


@dataclass(frozen=True)
class Frame:
    time: int
    name: str
    state: int
    sequence: int
    remaining: int

    @property
    def action(self):
        return ACTIONS.get((self.state, self.sequence & 511))


@dataclass(frozen=True)
class Start:
    time: int
    name: str
    channel: int
    duration: int
    gain: float
    paused: bool


def mapping(fields):
    result = {}
    for pair in fields:
        name, value = pair.split("=", 1)
        if not name or not value or name in result:
            raise ValueError(f"Bad binding {pair!r}")
        result[name] = value
    return result


def read_trace(lines):
    live = {}
    voices = []
    frames = []
    tables = {"BWBIND": {}, "BWLOOK": {}, "BWCLIP": {}, "BWFIELD": {}}
    prefixes = ("BWTRACE ", "BWCUE78 ", "BWSTOP78 ", "BWCLIP ", "BWLOOK ", "BWBIND ", "BWFIELD ")
    for line in lines:
        if not line.startswith(prefixes):
            continue
        row, *fields = line.split()
        if row == "BWTRACE":
            if len(fields) != 16:
                raise ValueError("Incomplete weapon frame")
            frame = Frame(int(fields[0]), fields[3], int(fields[4]), int(fields[5]), int(fields[6]))
            if frames and frame.time < frames[-1].time:
                raise ValueError("Use a single monotonic gameplay segment")
            frames.append(frame)
        elif row == "BWSTOP78":
            stamp, slot, voice = fields
            live.pop((slot, voice), None)
        elif row == "BWCUE78":
            stamp, slot, voice, alias, bus, pause, _, duration, gain, _, _, _ = fields
            key = slot, voice
            if key in live:
                if live[key] != alias:
                    raise ValueError("Voice identity changed before stop")
                continue
            live[key] = alias
            voices.append(Start(int(stamp), alias, int(bus), int(duration), float(gain), bool(int(pause))))
        else:
            name, *data = fields
            if row == "BWCLIP":
                notes = []
                for item in data[1:]:
                    label, fraction = item.split("=", 1)
                    value = float(fraction)
                    if not label or not 0 <= value <= 1:
                        raise ValueError(f"Invalid timing for {name}")
                    if label not in SILENT:
                        notes.append((label, value))
                record = None if data[0] == "missing" else notes
            elif row == "BWFIELD":
                if len(data) != 27:
                    raise ValueError(f"Incomplete sound fields for {name}")
                record = data
            else:
                record = mapping(data if row == "BWBIND" else data[data.index("|") + 1 :])
            if tables[row].setdefault(name, record) != record:
                raise ValueError(f"Binding changed during playback for {name}")
    return frames, voices, tables


def plan(frame, tables):
    clip_slot, field, _ = frame.action
    name = frame.name
    if any(name not in tables[k] for k in ("BWBIND", "BWLOOK", "BWFIELD")):
        raise ValueError(f"Incomplete active weapon data for {name}")
    slots = tables["BWBIND"][name]
    clip = slots.get(str(clip_slot))
    if not clip and clip_slot in (10, 14):
        clip = slots.get(str(clip_slot - 1))
    markers = tables["BWCLIP"].get(clip)
    if markers is None:
        raise ValueError(f"Missing clip for {name} in slot {clip_slot}")
    sound = tables["BWFIELD"][name][field]
    alias = tables["BWLOOK"][name]
    cues = [] if sound == "-" else [(frame.time, sound)]
    for label, fraction in markers:
        if label not in alias and not label.startswith("weap_"):
            raise ValueError(f"Unresolved sound marker {label} on {clip}")
        key = alias.get(label, label)
        cues.append((frame.time + round(frame.remaining * fraction), key))
    if len(cues) != len(set(cues)):
        raise ValueError(f"Duplicate sound binding on {clip}")
    if clip_slot in (13, 14, 19) and sound != "-" and any(t == 0 for _, t in markers):
        raise ValueError(f"Competing owner lift at the start of {clip}")
    return clip, sorted(cues)


def spans(frames):
    begin = 0
    while begin < len(frames):
        first = frames[begin]
        end = begin + 1
        while end < len(frames):
            f = frames[end]
            if (f.name, f.state, f.sequence) != (first.name, first.state, first.sequence):
                break
            end += 1
        if first.action:
            yield frames[begin:end], frames[end] if end < len(frames) else None
        begin = end


def check(frames, following, starts, tables, tolerance):
    first, last = frames[0], frames[-1]
    clip, cues = plan(first, tables)
    nominal = first.time + first.remaining
    # The predicted timer may still be positive on a frame beyond the
    # initial estimate. Accept a marker actually seen on that active
    # frame, with the original due time and tolerance. No idle frames.
    active_end = max(nominal, last.time + 1) if last.remaining > 0 else nominal
    boundary = min(active_end, following.time) if following else active_end
    result = {
        "weapon": first.name,
        "action": first.action[2],
        "clip": clip,
        "start": first.time,
        "stop": boundary,
        "matched": [],
        "cancelled": [],
        "issues": [],
    }
    issues = result["issues"]
    if not cues:
        issues.append("no owner cue in field or animation")
    if following is None:
        issues.append("incomplete action at trace end")
    if following and nominal - boundary > tolerance and first.name == following.name and following.state == 0:
        issues.append("premature return to idle")
    if last.remaining > 0 and last.time - nominal > tolerance:
        issues.append("action timer exceeded observation tolerance")
    if first.remaining <= 0 or boundary <= first.time:
        issues.append("invalid timer")
    if any(b.time - a.time > 2 * tolerance for a, b in pairwise(frames)):
        issues.append("missing frames")
    if boundary - last.time > 2 * tolerance:
        issues.append("incomplete action")
    # Bus 3 also carries nearby weapon changes. Native world aliases like
    # weap_raise must not count as a local draw or mask a missing player cue.
    available = [
        v
        for v in starts
        if first.time <= v.time < boundary
        and v.channel in OWNER_CHANNELS
        and (v.name.startswith("bw_") or v.name.endswith("_plr") or any(v.name == name for _, name in cues))
    ]
    for due, name in cues:
        if due >= boundary and boundary < nominal:
            result["cancelled"].append((due, name))
            continue
        options = [v for v in available if v.name == name]
        if not options:
            issues.append(f"missing {name} at {due}")
            continue
        event = min(options, key=lambda v: abs(v.time - due))
        available.remove(event)
        delta = event.time - due
        result["matched"].append(dict(expected=due, delta=delta, **asdict(event)))
        if not isfinite(event.gain) or event.gain <= 0 or event.paused or event.duration <= 0:
            issues.append(f"inactive {name}")
        if abs(delta) > tolerance:
            issues.append(f"{'late' if delta > 0 else 'early'} {name} by {abs(delta)} ms")
    for event in available:
        already_seen = any(item["name"] == event.name for item in result["matched"])
        reason = "duplicate" if already_seen else "unexpected"
        issues.append(f"{reason} {event.name} at {event.time}")
    return result


def audit(lines, names, tolerance=65, *, require=()):
    """Use a single controlled owner sequence without competing local effects."""
    if not 1 <= tolerance <= 125:
        raise ValueError("Invalid millisecond tolerance")
    required = set(require)
    if not required <= {a[2] for a in ACTIONS.values()}:
        raise ValueError("Unrecognized action")
    selected = set(names)
    if not selected:
        raise ValueError("Specify each tested weapon")
    frames, voices, tables = read_trace(lines)
    results = []
    pending = []
    for group, following in spans(frames):
        first = group[0]
        if first.name not in selected:
            continue
        result = check(group, following, voices, tables, tolerance)
        pending.extend((result, name, due, first.time + first.remaining) for due, name in result["cancelled"])
        results.append(result)
    # A legitimate redraw can play the same alias again. Reserve all matched
    # starts before looking for delayed audio from a cancelled action.
    used = {(v["time"], v["name"]) for row in results for v in row["matched"]}
    for row, name, due, end in pending:
        if frames[-1].time < end:
            row["issues"].append(f"unobserved cancellation window for {name}")
        for later in results:
            if (
                later["start"] >= row["stop"]
                and later["weapon"] == row["weapon"]
                and "draw" in later["action"]
            ):
                end = max(end, later["stop"])
                # If only the old phase's marker arrived and its time is
                # indistinguishable from a nearby new draw, do not claim a pass.
                for event in later["matched"]:
                    if event["name"] == name and abs(event["time"] - due) < abs(event["delta"]):
                        later["issues"].append(f"ambiguous redraw {name} at {event['time']}")
                break
        for v in voices:
            if (
                v.name == name
                and row["stop"] <= v.time < end
                and v.channel in OWNER_CHANNELS
                and (v.time, name) not in used
            ):
                row["issues"].append(f"after cancellation {name} at {v.time}")
    absent = sorted(selected - {r["weapon"] for r in results})
    wanted = {(name, action) for name in selected for action in required}
    missing = sorted(wanted - {(r["weapon"], r["action"]) for r in results})
    result = {
        "passed": not absent and not missing and all(not r["issues"] for r in results),
        "absent": absent,
        "actions": results,
    }
    if required:
        result["unobserved"] = missing
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("weapons", nargs="+")
    parser.add_argument("--tolerance", type=int, default=65, metavar="MS")
    parser.add_argument(
        "--require",
        action="append",
        default=[],
        choices=sorted(a[2] for a in ACTIONS.values()),
        help="Require this action on every selected weapon. May be repeated.",
    )
    args = parser.parse_args()
    with args.trace.open(encoding="utf-8", errors="replace") as stream:
        result = audit(stream, args.weapons, args.tolerance, require=args.require)
    print(json.dumps(result, indent=2))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
