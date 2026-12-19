"""Bind private movement trials to their exact waypoint files and export anonymous totals."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median

from report import audit, complete_navigation, write_csv
from routes import Network


def position(field):
    values = tuple(map(float, field.strip("()").split(",")))
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        raise ValueError(f"Bad position {field}")
    return values


def check_target(event, points, limits):
    if not re.fullmatch(r"wp\d+", event[4]):
        raise ValueError("This is not a waypoint order")
    index = int(event[4][2:])
    if index >= len(points) or len(event) < 14:
        raise ValueError(f"Invalid order {index}")
    goal = position(event[13])
    if math.dist(goal, points[index].pos) > 1.8:
        raise ValueError(f"Order coordinates differ from waypoint {index}")
    gap = math.dist(position(event[12]), goal)
    if event[5] == "reached":
        if gap > limits[event[4]] + 0.1:
            raise ValueError(f"Target {index} marked reached outside tolerance")
    elif event[5] != "miss":
        raise ValueError(f"Unexpected movement outcome {event[5]}")
    return index, gap


def edge_rows(rows, points):
    """Only count measured departures and arrivals on the intended directed edge."""
    for r in rows:
        if r[3] != "link":
            continue
        a, b = map(int, r[5:7])
        if not (0 <= a < len(points) and 0 <= b < len(points) and b in points[a].links):
            continue
        start = position(r[9])
        if math.dist(start, points[a].pos) > 45:
            continue
        if r[7] != "ok":
            yield (a, b), False
        else:
            # On short edges the two endpoint tolerances can overlap. A
            # zero-time completion at the first point is not a crossing.
            end = position(r[10])
            if (int(r[8]) > 0 and math.dist(end, points[b].pos) <= 39
                    and math.dist(start, points[a].pos) < math.dist(start, points[b].pos)
                    and math.dist(end, points[b].pos) < math.dist(end, points[a].pos)):
                yield (a, b), True


def orders(text):
    limits = {}
    counts = Counter()
    for entry in text.split(";"):
        if not entry.strip():
            continue
        name, x, y, z, radius = entry.split()
        radius = int(radius)
        if radius not in range(1, 53) or limits.setdefault(name, radius) != radius:
            raise ValueError(f"Invalid or inconsistent radius for {name}")
        counts[name] += 1
    return limits, counts


def verify(path, first, repeats=()):
    network = Network(path)
    name = path.name.removesuffix("_wp.csv")
    fp = hashlib.sha256(path.read_bytes()).hexdigest()
    stats = network.summary()
    points = network.nodes
    n = len(points)
    if not n or stats["issues"] or network.connected() != (n, n):
        raise ValueError(f"Invalid navigation graph for {name}")
    goals = set(range(n))
    requested, hits, attempts = set(), set(), Counter()
    retries, deaths = Counter(), Counter()
    elapsed, final_gap = [], []
    traversed, stalled = Counter(), Counter()
    max_radius = 0
    count = 0
    visited = set()
    for phase, trials in enumerate((first, repeats)):
        for directory in trials:
            if directory.resolve() in visited:
                raise ValueError(f"Duplicate evidence at {directory}")
            visited.add(directory.resolve())
            data = json.loads((directory / "run.json").read_text())
            if (data["map"] != name or data["mode"] != "war" or not data["walking"]
                    or data["status"] != "walked" or data["expected_waypoints"] != n
                    or data["waypoint_sha256"] != fp):
                raise ValueError(f"Incorrect or incomplete build at {directory}")
            rows = audit(directory / "audit.log")
            limits, targets = orders((directory / "walk.txt").read_text(encoding="ascii"))
            events = [r for r in rows if r[3] == "walk"]
            if (not events or any(r[:2] != [name, "war"] for r in rows)
                    or not complete_navigation(rows, n) or targets != Counter(r[4] for r in events)
                    or not any(r[3:5] == ["walk_done", str(len(events))] for r in rows)):
                raise ValueError(f"Incomplete waypoint exercise at {directory}")
            count += 1
            max_radius = max(max_radius, max(limits.values()))
            for event in events:
                index, gap = check_target(event, points, limits)
                if phase == 0:
                    if index in requested:
                        raise ValueError(f"Duplicate first trial for {index}")
                    requested.add(index)
                else:
                    attempts[index] += 1
                if event[5] == "reached":
                    final_gap.append(gap)
                    elapsed.append(int(event[10]))
                    if phase:
                        retries[index] += 1
                    else:
                        hits.add(index)
            for edge, ok in edge_rows(rows, points):
                (traversed if ok else stalled)[edge] += 1
            for line in (directory / "bot_ai_test.log").read_text(errors="replace").splitlines():
                if "|action=death|" in line:
                    deaths[line.split("|state=")[-1].split("|")[0]] += 1
    if requested != goals or not hits:
        raise ValueError(f"Missing first-pass coverage for {name}")
    fields = ("points", "links", "forward", "reverse", "issues", "stand", "crouch", "camps",
              "prone", "climb", "jumps", "grenade", "tube", "claymore", "javelin")
    return dict(map=name, **{k: stats.get(k, 0) for k in fields}, sessions=count,
                first_reached=len(hits), first_missed=n - len(hits), retries=sum(attempts.values()),
                retry_reached=sum(retries.values()), distinct_reached=len(hits | set(retries)),
                unreachable=len(goals - hits - set(retries)), max_radius=max_radius,
                median_gap=round(median(final_gap), 2), median_ms=median(elapsed),
                directed_links_seen=len(traversed), transitions=sum(traversed.values()),
                interrupted=sum(stalled.values()), deaths=sum(deaths.values()),
                falls=deaths["MOD_FALLING"], hazards=deaths["MOD_TRIGGER_HURT"],
                waypoint_sha256=fp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("waypoints", type=Path)
    parser.add_argument("plan", type=Path, help="Local JSON mapping map IDs to first and retry directories")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    for name, spec in sorted(plan.items()):
        if not re.fullmatch(r"mp_[a-z0-9_]+", name):
            raise ValueError(f"Unexpected map ID {name}")
        groups = [[args.plan.parent / item for item in spec.get(key, [])] for key in ("first", "retry")]
        rows.append(verify(args.waypoints / f"{name}_wp.csv", *groups))
    write_csv(rows, args.output)
    if any(r["unreachable"] or r["falls"] or r["hazards"] for r in rows):
        raise SystemExit("Some movement trials require review")


if __name__ == "__main__":
    main()
