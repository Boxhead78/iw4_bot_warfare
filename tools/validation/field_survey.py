"""Verify isolated IW4x hound probes and write one row per approved map."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import field_maps
from run_matrix import waypoint_count


def samples(events: str, replies: list[dict]) -> list[dict]:
    chunks = re.split(r"(?m)(?=^QA [0-9]+ free )", events)[1:]
    if not replies or len(chunks) not in (len(replies), len(replies) + 1):
        raise ValueError("Incomplete map batch")
    result = []
    for block, item in zip(chunks, replies):
        name = item["map"]
        if (not re.fullmatch(r"mp_[a-z0-9_]+", name) or item["mode"] != "war"
                or item["max_bots"] != 4 or item["replies"] <= 0):
            raise ValueError("Wrong LAN population or test mode")
        located = re.search(rf"(?m)^QA \d+ free {name} (\d+) 1 1 (\d+)$", block)
        joint = re.search(rf"(?m)^QA \d+ map {name} head \(([-.\d]+), ([-.\d]+), ([-.\d]+)\)$", block)
        hit = re.search(rf"(?m)^QA \d+ target {name} 1$", block)
        if not (located and joint and hit and located.start() < joint.start() < hit.start()):
            raise ValueError(f"{name}: missing rig, free line or expected collision")
        node, size = map(int, located.groups())
        if node >= min(size, 50):
            raise ValueError(f"{name}: invalid waypoint")
        if any(abs(float(value) - target) >= .008
               for value, target in zip(joint.groups(), (16.0717, .0007, 34.4555))):
            raise ValueError(f"{name}: unexpected bind pose")
        result.append(dict(map=name, mode=item["mode"], bots=item["max_bots"], replies=item["replies"],
                           waypoints=size, test_node=node, head_x=joint[1], head_y=joint[2], head_z=joint[3],
                           hit_body=1))
    return result


def collect(batches: list[Path]) -> list[dict]:
    rows = []
    for folder in batches:
        events = (folder / "bw_hound_test.log").read_text(encoding="ascii")
        replies = [json.loads(s) for s in (folder / "rotation.jsonl").read_text().splitlines()]
        rows.extend(samples(events, replies))
    plans = field_maps.rotation()
    if len(rows) != len(plans) or {r["map"] for r in rows} != set(plans):
        raise ValueError("Repeated, extra or missing rotation entries")
    for row in rows:
        path = Path(__file__).resolve().parents[2] / "scriptdata/waypoints" / (row["map"] + "_wp.csv")
        if row["waypoints"] != waypoint_count(path):
            raise ValueError(f"{path.name}: unexpected runtime waypoint count")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("batches", nargs="+", type=Path)
    args = parser.parse_args()
    evidence = collect(args.batches)
    with args.out.open("x", encoding="ascii", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=evidence[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(evidence)
    print(len(evidence), "maps,", sum(r["waypoints"] for r in evidence), "waypoints,",
          sum(r["replies"] for r in evidence), "LAN replies")
