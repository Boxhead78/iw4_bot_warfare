"""Verify game events separately from bot intent, compile a publishable map/mode table."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from report import SITES, audit, check_run, write_csv
from run_matrix import VALID

TEAMS = {"allies", "axis"}
SIDES = {"ctf", "oneflag", "arena", "sd", "dd"}
RESPAWN = {"war", "dm", "ctf", "oneflag", "dom", "gtnw", "koth", "sab", "dd"}


def rounds(rows):
    current = []
    for row in rows:
        if row[3] == "init" and current:
            yield current
            current = []
        current.append(row)
    if current:
        yield current


def confirmed(rows, mode):
    """Keep distinct physical targets and order of events, never just count commands."""
    proof = set()
    observed = Counter()
    held = defaultdict(set)
    plants, blown, bases, actors = set(), set(), set(), set()
    good_sites = None
    overtime = False
    switched = set()
    for current in rounds(rows):
        sites = {}
        attempts = {}
        dropped, waiting = set(), set()
        carried = False
        scoring = False
        entered_overtime = False
        initial_score = None
        armed = False
        for r in current:
            tag, key = r[3:5]
            value = r[5] if len(r) >= 6 else None
            if tag == "site":
                sites[key] = value
                if key.startswith("base_"):
                    bases.add(value)
            elif tag == "state":
                if key in ("flag_axis", "flag_allies", "bomb"):
                    if value == "carried":
                        proof.add("pickup")
                        carried = True
                        if key in waiting:
                            proof.add("recovery")
                        if len(r) > 6:
                            actors.add(r[6])
                    elif value == "dropped" and not (key == "bomb" and armed):
                        proof.add("drop")
                        dropped.add(key)
                        waiting.add(key)
                    elif value == "home" and key in dropped:
                        proof.add("return")
                        dropped.discard(key)
                        waiting.discard(key)
                if key == "planted":
                    armed = value == "yes"
                if key == "switched":
                    switched.add(value)
                if key in ("dom_a", "dom_b", "dom_c") and value in TEAMS:
                    held[key].add(value)
                if key in ("zone", "radio") and value in TEAMS:
                    proof.add("control")
                if key.endswith("_destroyed") and value == "yes" and key[:-10] in sites:
                    blown.add(sites[key[:-10]])
            elif tag == "scenario":
                if key == "use_order" and len(r) >= 8 and r[6] == "0":
                    attempts[value] = r[7]
                if key == "pickup":
                    observed["pickups"] += 1
                    if waiting:
                        proof.add("recovery")
                if key == "returned" and waiting:
                    proof.add("return")
                if key == "radio_next":
                    proof.add("next")
                if key == "radio_removed":
                    proof.add("removed")
                if key == "dropped":
                    proof.add("drop")
                    waiting.add("item")
            elif tag == "bomb_planted":
                # The carry object is also detached during a plant. This is
                # not a lost bomb, nor is a defuser picking one up a recovery.
                armed = True
                waiting.clear()
                dropped.clear()
                observed["plant"] += 1
                if key in attempts:
                    plants.add(attempts[key])
            elif tag == "bomb_defused":
                armed = False
                observed["defuse"] += 1
                proof.add("defuse")
            elif tag == "objective" and value == "captured":
                observed["capture"] += 1
                proof.add("capture")
                if carried:
                    proof.add("delivery")
            elif tag == "rounds" and max(int(key), int(value)) > 0:
                proof.add("score")
            elif tag == "winner" and key == "overtime":
                entered_overtime = True
            elif tag in ("ready", "tick", "end") and len(r) >= 18:
                score = int(r[15]) + int(r[16])
                if initial_score is None:
                    initial_score = score
                if tag == "end":
                    scoring = score > initial_score
                if score > 0 or (mode == "dm" and int(r[17]) > 0):
                    proof.add("score")
        if sites and mode in SITES:
            # One-Flag has one target per team over two rounds. HQ markers
            # change with the active radio. Demolition's spawn states and
            # win condition require exactly two distinct active sites.
            valid = len(sites) == len(set(sites.values())) and len(sites) >= SITES[mode]
            if mode in ("dom", "sd", "dd", "ctf", "sab"):
                valid &= len(sites) == SITES[mode]
            good_sites = valid if good_sites is None else valid and good_sites
        # A CTF score-limit win can end the script before the objective
        # notification. In overtime a mere pickup can win. Never count that
        # as a delivery. Demand an observed carry in this scoring half.
        if mode == "ctf" and carried and scoring and not overtime:
            proof.add("delivery")
        overtime |= entered_overtime
    if switched >= {"yes", "no"}:
        proof.add("sides")
    if len(held) == 3 and all(owners == TEAMS for owners in held.values()):
        proof.add("retake")
    if len(plants) >= 2:
        proof.add("both_sites")
    if len(blown) >= 2:
        proof.add("both_destroyed")
    if good_sites or mode not in SITES:
        proof.add("objects")
    return proof, dict(observed, locations=len(plants), destroyed=len(blown),
                       carriers=len(actors), bases=len(bases),
                       flags=len(held), retaken=sum(len(teams) == 2 for teams in held.values()))


def required(mode):
    checks = {"score", "objects"}
    if mode in SIDES:
        checks.add("sides")
    by_mode = {
        "dom": {"retake"},
        "arena": {"capture"},
        "ctf": {"pickup", "drop", "return", "delivery"},
        "oneflag": {"pickup", "drop", "return", "delivery"},
        "sd": {"pickup", "drop", "recovery", "both_sites", "defuse"},
        "sab": {"pickup", "drop", "recovery", "both_sites", "defuse"},
        "dd": {"both_sites", "defuse", "both_destroyed"},
        "koth": {"control", "next", "removed"},
        "gtnw": {"control"},
    }
    return checks | by_mode.get(mode, set())


def radio_trial(rows):
    expected = 0
    opened, taken, cleared = set(), set(), set()
    final = False
    for row in rows:
        if row[3] != "scenario" or len(row) < 6:
            continue
        event, position = row[4:6]
        if event == "radio_count":
            expected = int(position)
        if event == "radio_open":
            opened.add(position)
        if event == "radio_captured" and row[-1] in TEAMS:
            taken.add(position)
        if event == "radio_stopped" and row[-1] == "team":
            cleared.add(position)
        if event == "radio_cycle_end":
            final = True
    complete = final and expected > 0 and expected == len(opened) and opened == taken == cleared
    return dict(hq_total=expected, hq_active=len(opened), hq_taken=len(taken),
                hq_cleared=len(cleared), hq_complete=int(complete))


def checks(path: Path):
    info, _, _ = check_run(path)
    name, mode = info["map"], info["mode"]
    rows = [r for r in audit(path / "audit.log") if r[:2] == [name, mode]]
    proof, facts = confirmed(rows, mode)
    result = dict(info, proof=" ".join(sorted(proof)), **{"action_" + k: v for k, v in facts.items()})
    return result


def evaluate(combat, drills=(), circuit=None):
    """Combat is mandatory. A drill is supplementary and never supplies combat metrics."""
    name, mode = combat["map"], combat["mode"]
    if combat["drill"]:
        raise ValueError("A scripted exercise is not a combat result")
    evidence = set(combat["proof"].split())
    issues = set(combat["issues"].split())
    if not combat["camera_done"]:
        issues.add("camera")
    if not combat["kills"] or not combat["shots"]:
        issues.add("combat")
    if mode in RESPAWN and combat["spawns"] <= combat["requested"]:
        issues.add("respawn")
    if mode in SITES and not combat["orders"]:
        issues.add("roles")
    if "objects" not in evidence:
        issues.add("objects")
    for item in drills:
        if not item["drill"] or item["map"] != name or item["mode"] != mode:
            raise ValueError("Incorrect supporting drill")
        if item["issues"]:
            issues.add("drill")
        evidence.update(item["proof"].split())
    if mode == "koth":
        if not circuit or not circuit.get("hq_complete"):
            issues.add("hq_cycle")
        else:
            evidence.update({"next", "removed", "control"})
    issues |= required(mode) - evidence
    return " ".join(sorted(issues)), " ".join(sorted(evidence))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combat", type=Path, required=True)
    parser.add_argument("--drills", type=Path, nargs="*", default=[])
    parser.add_argument("--radios", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = []
    for folder in sorted(p for p in args.combat.iterdir() if p.is_dir()):
        name = folder.name
        for mode in VALID:
            combat = folder / mode
            if not (combat / "run.json").is_file():
                raise ValueError(f"Missing {name}/{mode}")
            row = checks(combat)
            if row["map"] != name or row["mode"] != mode:
                raise ValueError(f"Unexpected result at {combat}")
            drill = [checks(path / name / mode) for path in args.drills
                     if (path / name / mode / "run.json").is_file()]
            circuit = radio_trial([])
            if args.radios and mode == "koth":
                circuit = radio_trial(audit(args.radios / name / mode / "audit.log"))
            issues, coverage = evaluate(row, drill, circuit)
            output.append(dict(row, **circuit, drills=len(drill), confirmed=coverage, review=issues))
    write_csv(output, args.output)
    if any(row["review"] for row in output):
        raise SystemExit("Some combinations still need review")


if __name__ == "__main__":
    main()
