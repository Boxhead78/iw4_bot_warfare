"""Audit declared magazine carry phases against paired owner and animation traces.

Use a separate JSON plan per variant and build. Required keys are pins (the
archive SHA256 mapping from the approved build), weapon, hand, joint, parts,
model_sha256, tactical and empty. Each action declares clip, frames, duration_ms
and holds, a list of inclusive [first, last] source frame intervals in the
linked clip. Choose holds from the actual handling sequence before a run. Keep
ejections, free falls and approaches outside the grip test. Only use direct
rigid parts fixed to the tracked joint. The report retains interrupted and
incomplete attempts even if a subsequent reload succeeds.

An accepted run demonstrates sampled owner contact. It still needs visual
review and separate checks for ammunition transfer, sound and the outside view.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

import numpy as np

if __package__:
    from . import magazine_axes
else:
    import magazine_axes

contact = magazine_axes.contact
ACTIONS = {"tactical": (9, 13), "empty": (10, 14)}
MAX_STEP = 55


@dataclass(frozen=True)
class Sample:
    time: int
    weapon: str
    state: int
    sequence: int
    remaining: int
    clip: int
    reserve: int


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(plan, setup, model_hash):
    pins = plan["pins"]
    if (
        set(pins) != {"mod.ff", "bw_arsenal.iwd", "bw_assets.iwd"}
        or any(not re.fullmatch("[a-f0-9]{64}", s) for s in pins.values())
        or pins != setup["pins"]
    ):
        raise ValueError("Recording and expected archive hashes differ")
    if not re.fullmatch("[a-f0-9]{64}", model_hash) or model_hash != plan["model_sha256"]:
        raise ValueError("Unrecognised source mesh")
    if not re.fullmatch("[a-z0-9_]+_mp", plan["weapon"]):
        raise ValueError("Specify the complete weapon name")
    parts = plan["parts"]
    if not isinstance(parts, list) or not parts or len(set(parts)) != len(parts):
        raise ValueError("Expected distinct rigid body parts")
    if plan["hand"] not in ("le", "ri") or not all(
        re.fullmatch("[a-z0-9_]+", s) for s in [plan["joint"], *parts]
    ):
        raise ValueError("Invalid hand or joint")
    for action in ACTIONS:
        rule = plan[action]
        if (
            not re.fullmatch("[a-z0-9_]+", rule["clip"])
            or any(type(rule[k]) is not int or rule[k] <= 0 for k in ("frames", "duration_ms"))
            or not isinstance(rule["holds"], list)
            or not rule["holds"]
        ):
            raise ValueError("Missing or invalid action declaration")
        last = -1
        for a, b in rule["holds"]:
            if not (
                all(type(v) in (float, int) and math.isfinite(v) for v in (a, b))
                and 0 <= a and last < a < b <= rule["frames"]
                and round(b * rule["duration_ms"] / rule["frames"]) > round(a * rule["duration_ms"] / rule["frames"])
            ):
                raise ValueError("Invalid or overlapping carry intervals")
            last = b


def scan(log, plan):
    """Use actual runtime bindings. Refuse ambiguous metadata from joined logs."""
    slots, clips, samples, playing = {}, {}, [], {}
    owner = None
    wanted = {plan[k]["clip"] for k in ACTIONS}
    weapon = plan["weapon"]
    with log.open(encoding="latin1") as source:
        for line in source:
            if not line.startswith(("BWBIND ", "BWCLIP ", "BWTRACE ", "BWPLAY ")):
                continue
            fields = line.split()
            if len(fields) < 3 or (fields[0] == "BWPLAY" and len(fields) != 14):
                raise ValueError("Truncated animation record")
            tag, name = fields[:2]
            if tag == "BWBIND" and name == weapon:
                if slots:
                    raise ValueError("Duplicate weapon binding")
                for pair in fields[2:]:
                    index, clip = pair.split("=")
                    if int(index) in slots:
                        raise ValueError("Duplicate clip slot")
                    slots[int(index)] = clip
            elif tag == "BWCLIP" and name in wanted:
                if name in clips:
                    raise ValueError("Duplicate clip record")
                clips[name] = (int(fields[2]), fields[3:])
            elif tag == "BWTRACE":
                if len(fields) != 17:
                    raise ValueError("Truncated owner record")
                samples.append(Sample(int(fields[1]), fields[4], *map(int, fields[5:10])))
            elif tag == "BWPLAY" and fields[8] == weapon and int(fields[9]) == 8:
                client, actor, mode, rewind = map(int, fields[2:6])
                if owner is None:
                    owner = client
                if client != owner or actor != owner or mode or rewind:
                    raise ValueError("Expected one live owner throughout the reload trace")
                time = int(fields[1])
                if time in playing:
                    raise ValueError("Duplicate animation clock")
                playing[time] = int(fields[10]), int(fields[11])
    metadata = {}
    for key, (slot, _) in ACTIONS.items():
        name = slots.get(slot)
        if name != plan[key]["clip"] or name not in clips or clips[name][0] != plan[key]["frames"]:
            raise ValueError(f"{key} clip binding or length disagrees with plan")
        metadata[key] = {**plan[key], "slot": slot, "markers": clips[name][1]}
    return samples, playing, metadata


def inspect_action(sequence, next_sample, rule, plan, playing, poses, surface):
    first, last = sequence[0], sequence[-1]
    milliseconds = rule["duration_ms"]
    finish = first.time + milliseconds
    info = {
        "start": first.time,
        "end": last.time,
        "sequence": first.sequence,
        "duration_ms": first.remaining,
        "status": "incomplete",
        "holds": [],
    }
    for a, b in rule["holds"]:
        start = first.time + round(milliseconds * a / rule["frames"])
        end = first.time + round(milliseconds * b / rule["frames"])
        info["holds"].append({"frames": [a, b], "window": [start, end], "status": "incomplete"})
    times = [s.time for s in sequence]
    if (
        abs(first.remaining - milliseconds) > 1
        or any(t <= s for s, t in zip(times, times[1:]))
        or any(s.remaining < 0 or abs(s.time + s.remaining - finish) > MAX_STEP for s in sequence)
        or any(playing.get(s.time) != (s.remaining, s.sequence) for s in sequence)
    ):
        info["reason"] = "clock or animation sequence mismatch"
        return info
    if next_sample is None or not 0 < next_sample.time - last.time <= MAX_STEP:
        info["reason"] = "missing action exit"
        return info
    interrupted = last.remaining > MAX_STEP
    if interrupted:
        switched = (
            next_sample.weapon == first.weapon
            and next_sample.state == 4
            and (next_sample.sequence & 511) == (21 if first.clip == 0 else 19)
        )
        if switched and all(
            (s.clip, s.reserve) == (first.clip, first.reserve) for s in [*sequence, next_sample]
        ):
            info["status"] = "interrupted"
            info["switch"] = next_sample.time
            for hold in info["holds"]:
                hold["status"] = "interrupted"
        else:
            info["reason"] = "unverified interruption"
            return info
    elif next_sample.weapon != first.weapon or next_sample.state != 0:
        info["reason"] = "missing same-weapon idle transition"
        return info
    for hold in info["holds"]:
        start, end = hold["window"]
        if interrupted and end > last.time:
            # Preserve a partial hold as evidence. Never credit it as a full carry.
            if last.time > start:
                partial = contact.inspect(
                    poses, first.weapon, start, last.time, surface,
                    plan["joint"], plan["hand"], finish=finish,
                )
                hold["observed"] = partial
                if partial["lost"]:
                    hold["status"] = "detached"
                elif last.time - start >= 2 * MAX_STEP and partial["status"] == "incomplete":
                    hold["status"] = "incomplete"
            continue
        measurement = contact.inspect(
            poses, first.weapon, start, end, surface, plan["joint"], plan["hand"], finish=finish
        )
        hold.update(measurement)
    statuses = {m["status"] for m in info["holds"]}
    if "incomplete" in statuses:
        info["status"] = "incomplete"
    elif "detached" in statuses:
        info["status"] = "detached"
    elif not interrupted:
        info["status"] = "contact"
    return info


def analyse(plan, samples, playing, poses, surface):
    def group(sample):
        return sample.weapon, sample.state, sample.sequence

    attempts = []
    matched = set()
    for _, batch in groupby(enumerate(samples), key=lambda v: group(v[1])):
        segment = list(batch)
        first = segment[0][1]
        if first.weapon != plan["weapon"] or first.state != 8:
            continue
        sequence = [s for _, s in segment]
        action = next((k for k, (_, n) in ACTIONS.items() if n == (first.sequence & 511)), None)
        if action is None or (first.clip == 0) != (action == "empty"):
            raise ValueError("Unexpected reload sequence or ammunition state")
        if any(s.time in matched for s in sequence):
            raise ValueError("Repeated reload timestamp")
        matched.update(s.time for s in sequence)
        end = segment[-1][0] + 1
        following = samples[end] if end < len(samples) else None
        record = inspect_action(sequence, following, plan[action], plan, playing, poses, surface)
        attempts.append({"action": action, **record})
    if set(playing) - matched:
        raise ValueError("Unmatched reload animation records")
    passed = {x["action"] for x in attempts if x["status"] == "contact"}
    counts = Counter(x["status"] for x in attempts)
    return {
        "passed": passed == ACTIONS.keys() and set(counts) <= {"interrupted", "contact"},
        "attempts": attempts,
        "counts": dict(counts),
        "missing": sorted(ACTIONS.keys() - passed),
    }


def audit(log: Path, setup: Path, model: Path, plan_path: Path):
    plan = json.loads(plan_path.read_bytes())
    recording = json.loads(setup.read_bytes())
    validate(plan, recording, digest(model))
    samples, playing, metadata = scan(log, plan)
    surface = np.concatenate([contact.mesh_triangles(model, p, plan["joint"]) for p in plan["parts"]])
    poses = list(magazine_axes.trace(log, plan["joint"]))
    result = analyse(plan, samples, playing, poses, surface)
    return {
        **result,
        "build": recording["pins"],
        "scripts": recording.get("gsc_checkout"),
        "log_sha256": digest(log),
        "setup_sha256": digest(setup),
        "plan_sha256": digest(plan_path),
        "model_sha256": plan["model_sha256"],
        "weapon": plan["weapon"],
        "hand": plan["hand"],
        "joint": plan["joint"],
        "parts": plan["parts"],
        "actions": metadata,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("log", "setup", "model", "plan"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = audit(args.log, args.setup, args.model, args.plan)
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
