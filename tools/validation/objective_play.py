"""Measure objective play during unscripted matches, without storing player names."""
from __future__ import annotations

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from proof import confirmed, rounds, TEAMS
from report import audit, events, write_csv


def _position(value):
    point = tuple(map(float, value.strip("()").split(",")))
    if len(point) != 3 or not all(math.isfinite(x) for x in point):
        raise ValueError("Invalid snapshot position")
    return point


def _nearby(samples, team, actor, when, origin):
    """Only use samples within 1.1 s. Never project a player through death or respawn."""
    for other, track in samples.items():
        if other == actor:
            continue
        i = bisect_left(track, (when,))
        # Prefer the nearest valid pose, including at the beginning of a life.
        nearby = track[max(i - 1, 0):i + 1]
        if not nearby:
            continue
        t, side, point = min(nearby, key=lambda x: abs(x[0] - when))
        if abs(when - t) > 1100 or side != team or point is None:
            continue
        if abs(origin[2] - point[2]) <= 110 and math.dist(origin, point) <= 460:
            return True
    return False


def measure(rows, log):
    """Combine authoritative state changes with approximate position samples."""
    name, mode = rows[0][:2]
    if any(r[3] == "scenario" or r[:2] != [name, mode] for r in rows):
        raise ValueError("Objective behavior requires a single unscripted game")
    tally = Counter(matches=1)
    tracks = defaultdict(list)
    assigned = defaultdict(list)
    for t, bot, kind, action, state, data, pos, team in log:
        if kind == "lifecycle" and action in ("death", "spawn", "disconnect"):
            tracks[bot].append((t, team, None))
        elif kind == "snapshot" and "alive=1" in data and team in TEAMS:
            tracks[bot].append((t, team, _position(pos)))
        elif kind == "support":
            if state in ("escort", "backup", "split", "reinforce", "phase", "cover_defuse"):
                tally[state + "_orders"] += 1
            if state == "escort":
                assigned[team].append((t, bot))
        elif kind == "role" and action == mode:
            tally["role_" + state] += 1
        elif kind == "event" and action in (mode, "cap", "hq", "dem"):
            if state == "start" and data in ("cap", "their_flag", "bomb", "defuse", "plant"):
                tally["attempt_" + data] += 1
    for track in tracks.values():
        track.sort(key=lambda r: r[0])
    proof, counts = confirmed(rows, mode)
    for key in ("capture", "plant", "defuse", "retaken", "flags", "carriers"):
        tally[key] = counts.get(key, 0)
    for key in ("delivery", "recovery", "control", "drop", "return", "capture", "defuse", "retake"):
        tally["match_" + key] = int(key in proof)
    for group in rounds(rows):
        if not group or not any(r[3] == "end" for r in group):
            raise ValueError("Missing complete round")
        first = int(group[0][2])
        end = next(int(r[2]) for r in group if r[3] == "end")
        tally["rounds"] += 1
        tally["duration_ms"] += end - first
        intervals = {}
        trips = []
        last_holder = ""
        active = first
        positions = {}
        for r in group:
            event, key = r[3:5]
            now = int(r[2])
            if now > end:
                break
            if event == "site" and key.startswith("base_"):
                positions[key[5:]] = _position(r[5])
            if event == "state" and key in ("bomb", "flag_allies", "flag_axis"):
                if key in intervals:
                    trips.append((*intervals.pop(key), now))
                if r[5] == "carried" and len(r) > 6:
                    intervals[key] = (int(r[6]), now)
            if event == "bomb_planted" and "bomb" in intervals:
                trips.append((*intervals.pop("bomb"), now))
            if event == "state" and key == "zone":
                if last_holder in TEAMS:
                    tally["control_ms"] += now - active
                last_holder, active = r[5], now
                if last_holder in TEAMS:
                    tally["control_changes"] += 1
            if event == "state" and key == "radio" and r[5] in TEAMS:
                tally["radio_owners"] += 1
            if event == "state" and key in ("dom_a", "dom_b", "dom_c") and r[5] in TEAMS:
                tally["flag_changes"] += 1
        if last_holder in TEAMS:
            tally["control_ms"] += end - active
        trips.extend((*span, end) for span in intervals.values())
        for bot, start, stop in trips:
            tally["trips"] += 1
            tally["carried_ms"] += stop - start
            track = [(t, side, pos) for t, side, pos in tracks[bot]
                     if start <= t < stop and pos is not None]
            if not track:
                continue
            tally["sampled_trips"] += 1
            start_point = track[0][2]
            side = track[0][1]
            progress = max(math.dist(start_point, p) for t, s, p in track if s == side)
            if progress >= 300:
                tally["moved_trips"] += 1
            if side in positions and min(math.dist(p, positions[side]) for t, s, p in track if s == side) < 225:
                tally["near_base_trips"] += 1
            if any(start <= t < stop and ally != bot for t, ally in assigned[side]):
                tally["assigned_trips"] += 1
            supported = 0
            for t, team, p in track:
                tally["carrier_samples"] += 1
                if _nearby(tracks, team, bot, t, p):
                    tally["nearby_samples"] += 1
                    supported += 1
            if supported:
                tally["accompanied_trips"] += 1
    return tally


def collect(folder):
    run = json.loads((folder / "run.json").read_text())
    if run["status"] != "rotated" or run["drill"] or run.get("walking"):
        raise ValueError("A completed combat trial is required")
    name, mode = run["map"], run["mode"]
    rows = [r for r in audit(folder / "audit.log") if r[:2] == [name, mode]]
    records = events(folder / "bot_ai_test.log", name, mode, with_team=True)
    return name, mode, measure(rows, records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    items = []
    for root in args.folders:
        for path in sorted(root.glob("*/*/run.json")):
            name, mode, stats = collect(path.parent)
            items.append(dict(trial=root.name, map=name, mode=mode, **stats))
    fields = sorted(set().union(*(row.keys() for row in items)) - {"map", "mode", "trial"})
    write_csv([dict(trial=r["trial"], map=r["map"], mode=r["mode"],
                    **{k: r.get(k, 0) for k in fields}) for r in items], args.csv)


if __name__ == "__main__":
    main()
