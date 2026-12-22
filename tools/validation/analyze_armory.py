"""Read the first map of each isolated equipment exercise. Export counts only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

KEY = re.compile(r"[a-z0-9_]{1,48}")
PACKAGES = {"assault", "support", "specialist"}
FIELDS = {
    "arms": 10, "issue": 11, "variant": 12, "bw_equipped": 7, "bw_point": 7,
    "device": 7, "removed": 6, "bw_remote": 7, "bw_deployed": 6, "bw_reward": 6,
    "bw_collected": 6, "bw_perk": 6, "meter": 8, "replay_begin": 6, "replay_exit": 9,
    "leftover": 9, "late_outcome": 7, "art": 7, "locked": 8,
}


def summarize(run, audit, *, require_match=False):
    """Keep all rounds of the requested map. Stop before the rotation sentinel."""
    name, mode = run["map"], run["mode"]
    if not re.fullmatch("mp_[a-z0-9_]+", name) or not KEY.fullmatch(mode):
        raise ValueError("Invalid trial identifiers")
    rows = defaultdict(list)
    failures = Counter()
    for line in audit:
        row = line.rstrip("\r\n").split("|")
        if not row[0]:
            continue
        if row[0] == run["sentinel"]:
            break
        if len(row) < 4 or row[:2] != [name, mode] or not row[2].isdigit():
            failures["bad_record"] += 1
            continue
        event = row[3]
        if len(row) < FIELDS.get(event, 4):
            failures["truncated_record"] += 1
            continue
        rows[event].append(row)
    if run["status"] != "rotated":
        failures["rotation"] += 1

    def labels(event):
        counts = Counter()
        for row in rows[event]:
            key = row[5]
            if KEY.fullmatch(key):
                counts[key] += 1
            else:
                failures["invalid_key"] += 1
        return dict(sorted(counts.items()))

    def paired(label, starts, ends):
        first, last = Counter(starts), Counter(ends)
        if first != last:
            failures[label] += sum((first - last).values()) + sum((last - first).values())

    def sessions(action):
        return [(r[4], r[6]) for r in rows["bw_remote"] if r[5] == action]

    def by_slot(event):
        return [r[4] for r in rows[event]]

    def by_device(event):
        return [(r[4], r[5]) for r in rows[event]]

    paired("device_lifecycle", by_device("device"), by_device("removed"))
    paired("remote_lifecycle", sessions("start"), sessions("release"))
    paired("camera_lifecycle", by_slot("replay_begin"), by_slot("replay_exit"))
    if require_match or rows["leftover"]:
        paired("missing_hud_sample", by_slot("replay_begin"), by_slot("leftover"))

    for row in rows["arms"]:
        if row[6] != "1" or row[8] != "1":
            failures["inventory"] += 1
    for row in rows["issue"]:
        if row[7] != row[8] or row[9:11] != ["1", "1"]:
            failures["class_issue"] += 1
    for row in rows["variant"]:
        if row[9] != "1" or row[10] in ("", "none", "non-player") or not row[11].isdigit() or int(row[11]) < 1:
            failures["variant"] += 1
    for row in rows["art"]:
        if not row[6]:
            failures["missing_icon"] += 1
    for row in rows["leftover"]:
        if any(value != "0" for value in row[5:]):
            failures["visible_at_replay"] += 1
    for row in rows["late_outcome"]:
        if row[6] != "0":
            failures["late_hud"] += 1
    for row in rows["replay_exit"]:
        if row[5:9] != ["0", "-1", "0", "-1"]:
            failures["camera_exit"] += 1

    players = set(by_slot("arms"))
    equipped = defaultdict(set)
    for row in rows["bw_equipped"]:
        if row[5] not in PACKAGES:
            failures["unknown_package"] += 1
        else:
            equipped[row[5]].add(row[4])
    if not players:
        failures["empty_inventory"] += 1
    if require_match:
        for event in ("winner", "replay_begin", "opponent_kill", "leftover"):
            if not rows[event]:
                failures["missing_" + event] += 1
        if len(players) != run["bots"]:
            failures["incomplete_roster"] += 1
        if not players.issubset(set(by_slot("replay_begin"))):
            failures["incomplete_replay"] += 1
    result = {
        "map": name, "mode": mode, "speed": int(run["speed"]),
        "rotated": run["status"] == "rotated", "players": len(players), "spawns": len(rows["arms"]),
        "kills": len(rows["opponent_kill"]), "round_results": len(rows["winner"]),
        "packages": {k: len(v) for k, v in sorted(equipped.items())},
        "points": labels("bw_point"), "rewards": labels("bw_reward"), "deployments": labels("bw_deployed"),
        "collections": labels("bw_collected"), "perk_events": len(rows["bw_perk"]),
        "devices": len(rows["device"]), "removed": len(rows["removed"]),
        "remotes": len(sessions("start")), "released": len(sessions("release")),
        "meter_updates": len(rows["meter"]), "hud_samples": len(rows["leftover"]),
        "late_samples": len(rows["late_outcome"]), "replays": len(rows["replay_begin"]),
        "exits": len(rows["replay_exit"]), "issues": len(rows["issue"]), "locked": len(rows["locked"]),
        "icons": len(rows["art"]), "unique_variants": len({r[8] for r in rows["variant"]}),
        "weapon_types": len({r[5] for r in rows["variant"]}),
        "failures": dict(sorted(failures.items())),
    }
    return result


def read_run(folder, *, require_match=False):
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    with (folder / "audit.log").open(encoding="utf-8", errors="replace") as log:
        return summarize(run, log, require_match=require_match)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path, nargs="+")
    parser.add_argument("--match", action="store_true", help="Require a complete playing roster and replay coverage")
    parser.add_argument("--output", type=Path, help="New public counts file (never overwritten)")
    args = parser.parse_args()
    reports = [read_run(p, require_match=args.match) for p in args.trials]
    text = json.dumps(reports, indent=2, ensure_ascii=True) + "\n"
    if args.output:
        with args.output.open("x", encoding="ascii", newline="\n") as out:
            out.write(text)
    else:
        sys.stdout.write(text)
    return int(any(r["failures"] for r in reports))


if __name__ == "__main__":
    sys.exit(main())
