"""Build the rotation from complete matches, separate objective drills and HQ circuits.

Pass an index of private result directories to the CLI. All exported rows omit
player names, network data, absolute paths and raw diagnostic text.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from proof import audit, checks, evaluate, radio_trial, required
from replays import inspect
from report import complete_navigation, write_csv
from run_matrix import VALID, waypoint_count


def review_rounds(directory):
    rows = inspect(directory)
    issues = set()
    for row in rows:
        issues.update(row["issues"].split())
        if row["skipped"] == "outside_buffer":
            issues.add("outside_buffer")
    return rows, issues


def confirm_repair(directory, pair):
    info = json.loads((directory / "run.json").read_text())
    if (not info["drill"] or info["status"] != "rotated" or
            (info["map"], info["mode"]) != pair):
        raise ValueError(f"Unmatched replay verification for {pair}")
    rounds, issues = review_rounds(directory)
    if issues or not any(r["starts"] and r["viewers"] == r["expected"] for r in rounds):
        raise ValueError(f"Unverified replay repair for {pair}")
    evidence = audit(directory / "audit.log")
    if not any(r[3] == "opponent_kill" and r[7:9] == ["MOD_EXPLOSIVE", "0"] for r in evidence):
        raise ValueError(f"Missing posthumous blast for {pair}")
    return rounds


def circuit(path, name):
    info = json.loads((path / "run.json").read_text())
    rows = [r for r in audit(path / "audit.log") if r[:2] == [name, "koth"]]
    result = radio_trial(rows)
    if not (info["status"] == "circuit" and info["map"] == name and info["mode"] == "koth"
            and complete_navigation(rows, info.get("expected_waypoints")) and result["hq_complete"]):
        raise ValueError(f"Missing full radio cycle on {name}")
    return result


def fields(info, names):
    return {key: info[key] for key in names.split()}


def validate_primary(row, mode):
    if row["drill"] or row["mode"] != mode:
        raise ValueError("A combat result is required")
    if row["issues"] or not row["rotation"] or not row["kills"] or not row["shots"]:
        raise ValueError(f"Invalid initial trial: {row['map']}/{mode} {row['issues']}")


def proof_for_pair(row, drill, radios):
    """Require each objective exercise in its own mode, even after a lucky live win."""
    issues, events = evaluate(row, [drill] if drill else [], radios)
    failures = set(issues.split())
    if row["mode"] not in ("war", "dm"):
        if not drill:
            failures.add("missing_drill")
        else:
            failures.update(required(row["mode"]) - set(drill["proof"].split()))
            if row["mode"] == "gtnw" and not drill["nuke_launched"]:
                failures.add("zone_nuke")
    return " ".join(sorted(failures)), events


def export(index, waypoints, output):
    spec = json.loads(index.read_text(encoding="utf-8"))
    maps, table, sample, view = [], [], [], []
    initial_games, exercises = [], []
    used = set()

    def source(relative):
        path = (index.parent / relative).resolve(strict=True)
        if not path.is_relative_to(index.parent.resolve()) or path in used:
            raise ValueError("Unexpected or reused source")
        used.add(path)
        return path

    for name, item in sorted(spec.items()):
        if not re.fullmatch(r"mp_[a-z0-9_]+", name) or item["kind"] not in ("stock", "port"):
            raise ValueError(f"Invalid map entry {name}")
        count = waypoint_count(waypoints / f"{name}_wp.csv")
        allowed = []
        if set(item["trials"]) != set(VALID):
            raise ValueError(f"Missing or unexpected modes on {name}")
        for mode in VALID:
            pair = name, mode
            spec_case = item["trials"][mode]
            initial = checks(source(spec_case["first"]))
            validate_primary(initial, mode)
            if initial["map"] != name:
                raise ValueError("Mismatched initial match")
            initial_games.append(fields(initial, "map mode first_mode ready players allies axis rounds "
                                        "waypoints spawns steps distance cells orders shots hits kills "
                                        "captures carries plants defuses score_allies score_axis score_players "
                                        "switched winners camera_done camera_skips errors rotation game_s speed "
                                        "mod_sha256 waypoint_sha256"))
            current = initial
            drill = checks(source(spec_case["drill"])) if "drill" in spec_case else None
            if drill:
                exercises.append(fields(drill, "map mode first_mode ready players allies axis rounds "
                                        "waypoints spawns steps distance captures carries plants defuses "
                                        "destroyed zone_taken nuke_launched switched winners errors rotation "
                                        "proof game_s speed mod_sha256 waypoint_sha256"))
            radio = circuit(source(spec_case["circuit"]), name) if mode == "koth" else None
            extra = spec_case.get("sample", [])
            for relative in extra:
                root = source(relative)
                current = checks(root)
                validate_primary(current, mode)
                if current["map"] != name or current["waypoints"] != count:
                    raise ValueError(f"Invalid current map or waypoint count for {pair}")
                rounds, faults = review_rounds(root)
                label = " ".join(sorted(faults))
                if faults and "repair" in spec_case:
                    # Only accept a targeted rerun for the known blast failure.
                    if faults - {"outside_buffer", "outside_window", "perspective"}:
                        raise ValueError(f"Unrelated replay faults: {pair} {faults}")
                    rerun = confirm_repair(source(spec_case["repair"]), pair)
                    view.extend(dict(r, series="blast_retest") for r in rerun)
                    label = "retested_blast"
                elif faults:
                    raise ValueError(f"Unresolved replay issue: {pair} {faults}")
                view.extend(dict(r, series="sample") for r in rounds)
                sample.append(dict(**fields(current, "map mode players allies axis rounds waypoints "
                    "spawns respawn_samples respawn_visible respawn_close respawn_lost_4s respawn_lost_nearby "
                    "distance cells orders replans stuck shots hits kills deaths headshots captures carries "
                    "plants defuses destroyed zone_taken nuke_launched score_allies score_axis score_players "
                    "camera_done camera_skips errors rotation game_s speed mod_sha256 waypoint_sha256"),
                    replay_review=label))
            issues, coverage = proof_for_pair(current, drill, radio)
            if not issues:
                allowed.append(mode)
            table.append(dict(**fields(current, "map mode first_mode ready players allies axis "
                "waypoints spawns steps distance cells replans stuck orders shots hits kills "
                "captures carries plants defuses score_allies score_axis score_players rounds "
                "switched winners camera_done errors rotation"),
                first_pass_rotation=initial["rotation"], sample_matches=len(extra),
                release_waypoints=count, combat_version="sample" if extra else "initial",
                drill_rounds=drill["rounds"] if drill else 0,
                drill_events=drill["proof"] if drill else "", nuke_zone_test=drill["nuke_launched"]
                if mode == "gtnw" and drill else 0, hq_cleared=radio["hq_cleared"] if radio else 0,
                confirmed=coverage, review=issues))
        if allowed:
            maps.append(dict(Map=name, Kind=item["kind"], Modes=" ".join(allowed)))
    if set(spec) != {r["map"] for r in sample} or set(VALID) != {r["mode"] for r in sample}:
        raise ValueError("The sample does not cover every map and mode")
    output.mkdir(parents=True, exist_ok=True)
    for filename, rows in (("matches", table), ("sample", sample), ("replays", view), ("bw_maps", maps),
                           ("initial", initial_games), ("drills", exercises)):
        write_csv(rows, output / f"{filename}.csv")
    blocked = [r for r in table if r["review"]]
    print("Pairs", len(table), "sample", len(sample), "radios", sum(r["hq_cleared"] for r in table),
          "blocked", len(blocked))
    if blocked:
        raise SystemExit("Some map and mode combinations still need review")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path, help="Local validation plan")
    parser.add_argument("waypoints", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export(args.index, args.waypoints, args.output)
