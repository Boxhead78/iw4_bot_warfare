"""Read the first map of each isolated equipment exercise. Export counts only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

KEY = re.compile(r"[a-z0-9_]{1,48}")
PACKAGES = {"assault", "support", "specialist"}
NATIVE = {
    "uav": "uav", "radar": "uav", "counter": "counter_uav", "airdrop": "airdrop",
    "predator": "predator_missile", "sentry": "airdrop_sentry_minigun", "precision": "precision_airstrike",
    "heli": "helicopter", "ac130": "ac130", "pave": "helicopter_flares", "osprey": "helicopter_minigun",
    "bomber": "stealth_airstrike", "emp": "emp",
}
FIELDS = {
    "arms": 10, "issue": 11, "variant": 12, "bw_equipped": 7, "bw_point": 7,
    "device": 7, "removed": 6, "bw_remote": 7, "bw_deployed": 6, "bw_reward": 7,
    "bw_collected": 6, "bw_perk": 6, "meter": 8, "replay_begin": 6, "replay_exit": 9,
    "leftover": 10, "catalog": 8, "done": 6, "late_outcome": 7, "art": 7, "locked": 8,
    "profile_cycle": 12, "profile_done": 6, "bw_profile": 6, "boundary": 14,
    "level_done": 6, "bad_level": 6, "editor": 10, "class_spawn": 8,
    "packet_start": 6, "packet": 9, "stat_variant": 10, "bw_stat_weapon": 7,
    "starter": 7, "strike_level": 10, "strike_done": 6,
    "calling": 6, "called": 8, "gunner": 7, "native": 9, "input": 10, "remote_exit": 11,
    "counterfire": 11, "blocked_site": 7, "stored": 8, "protected": 9, "allowance": 6,
    "perk_start": 8, "perk_step": 9, "perk_return": 12,
    "library": 9, "reject": 6, "selected": 9, "restored": 8,
}


def check_exercise(probe, bots, rows, failures):
    """Match the scripted drill's outcomes and slot ownership, even if a thread exits early."""
    packages = ("assault", "support", "specialist")

    def expect(event, values, start=4):
        actual = Counter(tuple(r[start:]) for r in rows[event])
        wanted = Counter(tuple(map(str, v)) for v in values)
        if actual != wanted:
            failures[event + "_result"] += 1

    def fixed(event, count, *values):
        expect(event, ((slot, *values) for slot in range(count)))

    if probe == 2:
        from arsenal_menu import SECONDARY, catalog
        groups = list(catalog()[0].items())
        known = Counter((str(i), title, weapon) for i in range(bots)
                        for title, items in [groups[i % len(groups)]] for weapon in items)
        if known != Counter(tuple(r[4:7]) for r in rows["library"]):
            failures["quick_library"] += 1
        for r in rows["library"]:
            if r[7] != str(int(r[6] in SECONDARY)) or r[8] not in ("0", "1"):
                failures["quick_slot"] += 1
        fixed("reject", bots, "home")
        primary = [groups[i % len(groups)][1][0] for i in range(bots)]
        expect("selected", ((i, gun, gun, "none", "none") for i, gun in enumerate(primary)))
        original = Counter(r[4] for r in rows["restored"] if r[5] == "1" and r[6] == r[7])
        if len(rows["restored"]) != bots or original != Counter(map(str, range(bots))):
            failures["quick_restore"] += 1
    elif probe == 19:
        roster = Counter(map(str, range(bots)))
        if any(Counter(r[4] for r in rows[k]) != roster for k in ("perk_start", "perk_return")):
            failures["specialist_roster"] += 1
        valid_slots = set(map(str, range(15)))
        expected = []
        for r in rows["perk_start"]:
            slot, bits, discount = r[4:7]
            if (not re.fullmatch("[01]{10}", bits) or bits.count("1") > 3 or r[7] not in valid_slots
                    or discount not in ("0", "1") or (slot.isdigit() and int(slot) % 2 and discount != "1")):
                failures["specialist_initial"] += 1
                continue
            # The starter set prioritizes Sleight of Hand, Marathon and Steady Aim.
            # Skip owned perks, then consider the others in registration order.
            order = (0, 3, 2, 1, 4, 5, 6, 7, 8, 9)
            remaining = [i for i in order if bits[i] == "0"]
            for score in range(1, 9):
                tier = min(8, score + int(discount))
                count = len(remaining) if tier == 8 else tier // 2
                current = "".join("1" if i in remaining[:count] else bit for i, bit in enumerate(bits))
                expected.append((slot, score, current, count, tier - int(discount)))
        expect("perk_step", expected)
        for r in rows["perk_return"]:
            if (r[6:10] != ["0", "0", "0", "1"] or not re.fullmatch("[01]{10}", r[5])
                    or r[5] != r[11] or r[5].count("1") > 3 or r[10] not in valid_slots):
                failures["specialist_reset"] += 1
    elif probe == 3:
        if bots < 3:
            failures["incomplete_package_test"] += 1
        kinds = [packages[i % 3] for i in range(bots)]
        expect("kit", ((i, k, k, 0) for i, k in enumerate(kinds)))
        expect("reset", ((i, k, 2 if k == "support" else 0, 0) for i, k in enumerate(kinds)))
        # Specialist stops at its full bonus, even though personal kills
        # continue to count for a M.O.A.B. Hardline moves both thresholds.
        if rows["allowance"]:
            if (Counter(r[4] for r in rows["allowance"] if r[5] in ("0", "1"))
                    != Counter(map(str, range(bots)))):
                failures["allowance_coverage"] += 1
            discounts = {r[4] for r in rows["allowance"] if r[5] == "1"}
        else:
            # Older fixtures have an independent threshold only for slot 2.
            discounts = {r[4] for r in rows["bw_reward"] if r[5:7] == ["moab", "24"]}
        expect("tally", ((i, 10 if k == "support" else 8 - int(k == "specialist" and str(i) in discounts), 8)
                         for i, k in enumerate(kinds)))
        costs = [r[6] for r in rows["bw_reward"] if r[4:6] == ["2", "moab"]]
        if costs != ["24" if "2" in discounts else "25"]:
            failures["moab_threshold"] += 1
        # The bonus must fire and EMP the opponents without ending the match.
        expect("moab_ready", [(2, 25, 1)])
        expect("moab_press", [(2, 1, 0)])
        expect("moab_done", [(2, 0, 1)])
    elif probe in (4, 5, 10):
        calls = Counter((r[4], r[5]) for r in rows["calling"])
        completed = Counter((r[4], r[5]) for r in rows["called"]
                            if r[6].isdigit() and int(r[6]) < 12 and r[7] == "0")
        completed.update((r[4], r[5]) for r in rows["gunner"] if r[6] == "1")
        completed.update((r[4], r[5]) for r in rows["native"]
                         if NATIVE.get(r[5]) == r[6] and r[7].isdigit() and int(r[7]) < 160 and r[8] == "0")
        if not calls or calls != completed:
            failures["deployment_result"] += 1
        if probe == 5:
            keys = Counter((r[4], r[5]) for r in rows["input"] if r[6:8] == ["0", "0"])
            restored = Counter((r[4], r[5]) for r in rows["remote_exit"]
                               if r[6] not in ("", "none") and r[7:10] == ["0", "0", "playing"])
            if not calls or keys != calls or restored != calls:
                failures["remote_input"] += 1
        elif probe == 10:
            denied = Counter((r[4], r[5]) for r in rows["blocked_site"])
            if any(not calls[k] or k[1] != "sam" for k in denied) or any(r[6] != "1" for r in rows["blocked_site"]):
                failures["blocked_inventory"] += 1
            targets = rows["counterfire"]
            shooters = {r[10] for r in targets}
            eligible = set(map(str, range(sum(calls.values()), bots)))
            destroyed = Counter((r[4], r[5]) for r in targets
                                if r[6].isdigit() and r[8].isdigit() and 0 < int(r[8]) <= int(r[6])
                                and r[7] == "0" and r[9] == "0")
            if not calls or destroyed != calls or len(shooters) != len(targets) or not shooters <= eligible:
                failures["counterfire_result"] += 1
    elif probe == 6:
        players = min(3, bots)
        fixed("queue", players, 4, "counter_uav")
        fixed("reorder", players, "uav", "counter_uav")
        fixed("stale", players, 1, "vest", 2)
    elif probe == 7:
        players = min(3, bots)
        if Counter(r[4] for r in rows["stored"] if r[6:8] == ["1", "1"]) != Counter(map(str, range(players))):
            failures["store_result"] += 1
        fixed("recalled", players, "support", "ak47classic")
        fixed("forget", players, 1, 0, 0)
    elif probe == 12:
        for event, points, extra in (("hardline", 1, 0), ("bombs", 2, 0), ("half", 2, 1),
                                     ("pair", 3, 0), ("previous", 3, 0), ("chain", 3, 0),
                                     ("before_bonus", 23, 0), ("bonus", 24, 1)):
            expect(event, ((i, packages[i % 3], points + int(event == "chain" and i % 3 == 0), extra)
                           for i in range(6)))
    elif probe == 13:
        gear = (("vest", 50), ("jugger", 550), ("reconarmor", 425))
        expect("bypass", ((i, gear[i % 3][0], 50, 50, 50, 1) for i in range(6)))
        start = Counter((str(i), gear[i % 3][0], str(gear[i % 3][1])) for i in range(6))
        shielded = [r for r in rows["protected"] if all(s.isdigit() for s in r[6:9])
                    and 0 < int(r[7]) < int(r[6]) and 0 < int(r[8]) < 50]
        if Counter(tuple(r[4:7]) for r in shielded) != start:
            failures["armor_absorption"] += 1
        expect("depleted", ((r[4], r[5], r[7], 1000 - int(r[7]), 0) for r in shielded))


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
    # Accept both current run manifests and older evidence with only the
    # audit events. Explicit probe IDs prevent a missing probe from passing.
    probe = int(run.get("equipment", 0))
    check_exercise(probe, run["bots"], rows, failures)
    if probe in (4, 5, 10, 11) and "exercise" in run:
        # A misspelled ID does not emit a calling event. Check the original
        # slot assignments, including any repeated rewards on different slots.
        requested = Counter((str(i), key) for i, key in enumerate(run["exercise"]))
        event = "bw_reward" if probe == 11 else "calling"
        seen = Counter(by_device(event))
        if not requested or requested - seen or (probe != 11 and requested != seen):
            failures["missing_exercise"] += 1
    if probe in (8, 9):
        from arsenal_menu import SECONDARY, catalog
        _, names, _, _, choices, _ = catalog()
        if Counter(r[5] for r in rows["catalog"]) != Counter(names.keys()):
            failures["catalog_coverage"] += 1
        for row in rows["catalog"]:
            if row[6] != str(int(row[5] in SECONDARY)) or not row[7]:
                failures["catalog_slot"] += 1
        if Counter(r[5] for r in rows["art"]) != Counter([*choices, "moab"]):
            failures["badge_coverage"] += 1
        if len(set(by_slot("done"))) != run["bots"] or len(rows["done"]) != run["bots"]:
            failures["catalog_incomplete"] += 1
        if probe == 8:
            if {r[5] for r in rows["issue"] + rows["locked"]} != set(names):
                failures["class_coverage"] += 1
        else:
            from arsenal_profiles import PROFILES, weapon_files
            if Counter(r[5] for r in rows["variant"] if r[6:8] == ["none", "none"]) != Counter(names.keys()):
                failures["base_coverage"] += 1
            if len({r[8] for r in rows["variant"]}) != len(rows["variant"]):
                failures["duplicate_variant"] += 1
            variants = Counter(r[8] for r in rows["variant"] if r[5] in PROFILES)
            if variants != Counter(p.rsplit("/", 1)[-1] for p in weapon_files()):
                failures["variant_coverage"] += 1
    if probe == 9:
        paired("missing_stat_variant", [r[8] for r in rows["variant"]], [r[5] for r in rows["stat_variant"]])
    for row in rows["stat_variant"] + rows["bw_stat_weapon"]:
        weapon, normal = row[5:7]
        parts = weapon.split("_")
        if len(parts) == 5 and parts[3].startswith("bw"):
            expected = "_".join([parts[0], *(a for a in parts[1:3] if a != "none"), "mp"])
        else:
            expected = weapon
        if normal != expected:
            failures["stat_weapon"] += 1
        if row[3] == "stat_variant":
            mounts = expected.split("_")[1:-1]
            if row[7:10] != [str(max(1, len(mounts))), *(mounts + ["none"] * (2 - len(mounts)))]:
                failures["stat_attachments"] += 1
    if probe == 14 or rows["profile_cycle"]:
        from arsenal_profiles import weapon_files
        tested = {r[5] for r in rows["profile_cycle"]}
        expected = {p.split("/")[-1] for p in weapon_files()}
        if tested != expected or len(tested) != len(rows["profile_cycle"]):
            failures["profile_coverage"] += 1
        for row in rows["profile_cycle"]:
            if (row[6:10] != ["1"] * 4 or not row[10].isdigit() or int(row[10]) < 1 or row[11] != "1"):
                failures["profile_handling"] += 1
        if len(set(by_slot("profile_done"))) != run["bots"]:
            failures["profile_incomplete"] += 1
    if probe == 15 or rows["boundary"] or rows["bad_level"]:
        from arsenal_menu import catalog
        from arsenal_profiles import PROFILES
        _, names, _, levels, _, _ = catalog()
        tested = {r[5] for r in rows["boundary"]}
        if tested != set(names) or len(tested) != len(rows["boundary"]) or rows["bad_level"]:
            failures["level_coverage"] += 1
        for row in rows["boundary"]:
            idx = row[5]
            if (not row[6].isdigit() or not 1 <= int(row[6]) <= 70 or row[6] != row[7]
                    or row[8:12] != ["0", "1", "1", "0"]):
                failures["level_gate"] += 1
            if idx in PROFILES and (row[6] != str(levels[idx]) or row[12] != "1"
                                    or not row[13].isdigit() or int(row[13]) < 1):
                failures["profile_issue"] += 1
        if len(set(by_slot("level_done"))) != run["bots"]:
            failures["level_incomplete"] += 1
    if probe == 16 or rows["editor"]:
        standard = ["scar30", "deserteaglegold", "support"]
        empty = ["none", "none", "classic"]
        values = {k: standard for k in ("chosen", "reject", "partial", "overflow", "order")}
        values.update(assault=["m4", "usp", "assault"], specialist=["famasauto", "none", "specialist"],
                      clear=empty, under=empty)
        expected = Counter({k: 8 if k == "reject" else 1 for k in values})
        per_player = defaultdict(Counter)
        for row in rows["editor"]:
            per_player[row[4]][row[5]] += 1
            if values.get(row[5]) != row[6:9] or row[9] != "1":
                failures["editor_transaction"] += 1
        if len(per_player) != run["bots"] or any(count != expected for count in per_player.values()):
            failures["editor_coverage"] += 1
        paired("missing_editor_spawn", per_player.keys(), by_slot("class_spawn"))
        for row in rows["class_spawn"]:
            if row[5:8] != ["scar_none_none_bwscar30_mp", "deserteaglegold_mp", "scar_none_none_bwscar30_mp"]:
                failures["editor_spawn"] += 1
    if probe == 17 or rows["packet"] or rows["packet_start"]:
        tests = ["complete", "duplicate", "incomplete", "misdirected", "empty", "next"]
        phases = defaultdict(list)
        for row in rows["packet"]:
            phases[row[4]].append(row[5])
            expected = ["scar30", "radar", "0"] if row[5] == "next" else ["famasauto", "uav", "0"]
            if row[6:9] != expected:
                failures["packet_result"] += 1
        if len(phases) != run["bots"] or any(seq != tests for seq in phases.values()):
            failures["packet_coverage"] += 1
        paired("packet_roster", by_slot("packet_start"), phases.keys())
    if probe == 18 or rows["strike_level"] or rows["starter"]:
        from arsenal_menu import catalog
        choices = catalog()[4]
        tested = Counter(row[5] for row in rows["strike_level"])
        if tested != Counter(choices.keys()) or len(set(by_slot("strike_done"))) != run["bots"]:
            failures["strike_coverage"] += 1
        paired("starter_coverage", [(slot, kind) for slot in by_slot("strike_done") for kind in PACKAGES],
               by_device("starter"))
        for row in rows["starter"]:
            if row[6] != "1":
                failures["starter_locked"] += 1
        for row in rows["strike_level"]:
            choice = choices.get(row[5])
            if not choice or row[6] != str(choice.unlock) or row[7:10] != ["0", "1", "0"]:
                failures["strike_gate"] += 1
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
        "native_actions": labels("native"),
        "collections": labels("bw_collected"), "perk_events": len(rows["bw_perk"]),
        "devices": len(rows["device"]), "removed": len(rows["removed"]),
        "remotes": len(sessions("start")), "released": len(sessions("release")),
        "meter_updates": len(rows["meter"]), "hud_samples": len(rows["leftover"]),
        "late_samples": len(rows["late_outcome"]), "replays": len(rows["replay_begin"]),
        "exits": len(rows["replay_exit"]), "issues": len(rows["issue"]), "locked": len(rows["locked"]),
        "icons": len(rows["art"]), "unique_variants": len({r[8] for r in rows["variant"]}),
        "weapon_types": len({r[5] for r in rows["variant"]}),
        "stat_variants": len(rows["stat_variant"]), "profile_kills": len(rows["bw_stat_weapon"]),
        "profiles": labels("bw_profile"), "handling": len(rows["profile_cycle"]),
        "level_boundaries": len(rows["boundary"]), "class_editor": len(rows["editor"]),
        "class_transfers": len(rows["packet"]),
        "strike_boundaries": len(rows["strike_level"]),
        "specialist_steps": len(rows["perk_step"]), "specialist_respawns": len(rows["perk_return"]),
        "quick_resets": len(rows["restored"]), "blocked_sites": len(rows["blocked_site"]),
        "device_hits": sum(int(r[8]) for r in rows["counterfire"] if r[8].isdigit()),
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
