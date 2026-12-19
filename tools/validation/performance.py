"""Aggregate CPU, memory, A* and target timing or FFA respawn outcomes from private trials."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from report import audit, complete_navigation, spawn_exposure, write_csv


def summarize(phase, paths, *, dm=False):
    if not re.fullmatch(r"[a-z0-9_]+", phase):
        raise ValueError("Invalid phase")
    for folder in paths:
        info = json.loads((folder / "run.json").read_text())
        name, mode = info["map"], info["mode"]
        rows = [r for r in audit(folder / "audit.log") if r[:2] == [name, mode]]
        if (info["status"] != "rotated" or info.get("drill") or info.get("walking")
                or not complete_navigation(rows, info.get("expected_waypoints"))):
            raise ValueError(f"Incomplete combat result at {folder}")
        ends = [r for r in rows if r[3] == "end"]
        if not ends or any(int(r[4]) != info["bots"] for r in ends):
            raise ValueError(f"Bad roster at {folder}")
        row = dict(phase=phase, map=name, mode=mode, players=info["bots"], speed=info["speed"],
                   game_s=round((int(ends[-1][2]) - int(rows[0][2])) / 1000, 3))
        if dm:
            if mode != "dm":
                raise ValueError("Only FFA trials are supported")
            tally = spawn_exposure(rows)
            yield dict(row, **{k: tally[k] for k in (
                "respawns", "in_sight", "in_close_sight", "lost_in_4s", "lost_near_spawn")})
            continue
        row.update(wall_s=info["wall_s"], cpu_s=info["cpu_s"],
                   working_peak_mib=round(info["peak_working_set"] / 2**20, 2),
                   private_peak_mib=round(info["peak_private"] / 2**20, 2))
        for index, key in enumerate(("path", "target")):
            samples = [r for r in rows if r[3:5] == ["profile", str(index)]]
            if len(samples) != len(ends):
                raise ValueError(f"Incomplete script timing at {folder}")
            row[key + "_calls"] = sum(int(r[5]) for r in samples)
            row[key + "_ms"] = sum(int(r[6]) for r in samples)
            row[key + "_max_ms"] = max(int(r[7]) for r in samples)
            row[key + "_ge10ms"] = sum(int(r[8]) for r in samples)
        yield row


def paired(groups, dm=False):
    reference = None
    used = set()
    for name, paths in groups.items():
        blocks = Counter()
        for row in summarize(name, paths, dm=dm):
            block = row["map"], row["mode"], row["players"], row["speed"]
            blocks[block] += 1
            yield row
        for path in paths:
            record = path.resolve()
            if record in used:
                raise ValueError("Cannot reuse a match")
            used.add(record)
        if reference is not None and reference != blocks:
            raise ValueError("Unequal map, mode, player count, speed or number of trials")
        reference = blocks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="Local JSON mapping versions to lists of trial directories")
    parser.add_argument("output", type=Path)
    parser.add_argument("--dm", action="store_true", help="Export observed FFA respawns")
    args = parser.parse_args()
    groups = json.loads(args.index.read_text(encoding="utf-8"))
    trials = {key: [args.index.parent / p for p in paths] for key, paths in groups.items()}
    write_csv(list(paired(trials, args.dm)), args.output)
