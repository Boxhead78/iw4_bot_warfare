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
    "bomber": "stealth_airstrike", "emp": "emp", "emergency": "airdrop_mega",
    "harrier": "harrier_airstrike", "chopper": "helicopter_minigun", "nuke": "nuke",
}
FIELDS = {
    "hardpoint_watch": 5, "hardpoint_accepted": 8, "hardpoint_used": 8,
    "hardpoint_retained": 8, "hardpoint_deferred": 8,
    "arms": 10, "issue": 11, "variant": 12, "bw_equipped": 7, "bw_point": 7,
    "device": 7, "removed": 6, "stale_device": 7, "bw_remote": 7, "bw_deployed": 6, "bw_reward": 7,
    "bw_collected": 6, "bw_perk": 6, "meter": 8, "replay_begin": 6, "replay_exit": 9,
    "leftover": 10, "catalog": 8, "done": 6, "late_outcome": 7, "art": 7, "locked": 8,
    "pair_done": 6, "pair_ready": 12, "pair_reload": 12,
    "insert": 16, "insert_done": 6,
    "paint_secondary": 7, "paint_slot": 16, "paint_done": 8,
    "magazine": 12, "magazine_done": 6,
    "issue_ammo": 10, "bot_profile": 10, "draw_retry": 7, "profile_trigger": 10, "profile_burst": 7, "profile_cycle": 12, "profile_done": 6, "bw_profile": 6, "boundary": 14,
    "level_done": 6, "bad_level": 6, "editor": 10, "class_spawn": 8, "recall": 17, "draw": 11,
    "packet_start": 6, "packet": 9, "stat_variant": 10, "bw_stat_weapon": 7,
    "point_level": 9, "point_tier": 8, "point_checks": 7,
    "no_automatic": 8, "moab_wait": 7, "moab_ready": 7, "moab_done": 7, "moab_press": 7,
    "starter": 7, "strike_level": 10, "strike_done": 6,
    "issue_ready": 10, "issue_done": 13, "trail": 12,
    "calling": 6, "called": 8, "gunner": 7, "native": 9, "input": 10, "remote_exit": 11,
    "counterfire": 11, "blocked_site": 7, "stored": 8, "protected": 9, "allowance": 6,
    "air_kit": 6, "pilot": 14, "opponent_kill": 7, "bw_choice": 11,
    "socket_linked": 6, "socket_retained": 6, "replay_frame": 10,
    "crate_route": 8, "crate_unreachable": 6, "crate_walk": 13, "crate_strip": 8,
    "airspace": 14, "airspace_done": 6, "open_site": 6,
    "services": 12, "crate_empty": 6, "crate_flight": 7, "crate_landed": 7, "crate_claimed": 9, "flight": 11,
    "perk_start": 8, "perk_step": 9, "perk_return": 12,
    "library": 9, "reject": 6, "selected": 9, "restored": 8, "quick_profile": 8,
}


def check_airspace(rows, failures):
    """Retain roofs. A newly clear trace must terminate at the measured upper plane."""
    data, end = rows["airspace"], rows["airspace_done"]
    if (len(end) != 1 or end[0][4] != str(len(data)) or not end[0][5].isdigit() or
            not 1 <= len(data) <= 112 or len({r[4] for r in data}) != len(data)):
        failures["airspace_incomplete"] += 1
        return
    ceiling = int(end[0][5])
    for row in data:
        if (len(row) != 14 or row[12] not in ("0", "1") or row[13] not in ("0", "1", "3") or not row[4].isdigit() or
                not all(re.fullmatch(r"-?\d+", v) for v in row[5:7]) or
                any(bit not in ("0", "1") for bit in row[7:11])):
            failures["airspace_sample"] += 1
            continue
        direct, clear = row[7:9]
        base, hit = map(int, row[5:7])
        # GSC writes truncated integer coordinates, allow one unit of rounding.
        if direct != clear and (direct == "1" or not ceiling or row[11] != "default"
                                or abs(hit - ceiling) > 3 or hit - base < 799):
            failures["airspace_roof"] += 1
    if not any(r[8] == "1" for r in data):
        failures["no_drop_site"] += 1
    if not any(r[12] == "1" and r[13] != "0" for r in data):
        failures["no_bot_approach"] += 1
    if not any(r[10] == "1" for r in data):
        failures["no_reaper_sight"] += 1


def check_air_support(rows, exercise, failures, require_route=False, walk=False):
    """Distinguish a registered reward from a flown sortie or a recovered crate."""
    from arsenal_menu import catalog
    gates = rows["services"]
    if ([r[4] for r in gates] != ["0", "1"] or any(
            r[5] != str(len(catalog()[4])) or r[6] not in ("0", "1") or r[7:] != ["1", "1", "1", "1", ""] for r in gates)):
        failures["map_services"] += 1
    if exercise == ["scan"]:
        check_airspace(rows, failures)
        if rows["calling"] or rows["flight"] or rows["crate_flight"]:
            failures["unexpected_reward"] += 1
        return
    if exercise in (["airdrop"], ["sentry"], ["airdrop", "sentry"]):
        expected = Counter((str(i), NATIVE[key]) for i, key in enumerate(exercise))
        claims = rows["crate_claimed"]
        taken = Counter((r[4], r[5]) for r in claims if r[6] == r[8] and KEY.fullmatch(r[6])
                        and r[6] != "none" and (r[5] != NATIVE["sentry"] or r[6] == "sentry"))
        bodies = Counter(tuple(r[5:8]) for r in claims)
        if require_route or rows["crate_route"] or rows["crate_unreachable"]:
            checks = Counter((r[4], r[5]) for r in rows["crate_route"] if
                             r[6:] in ([["1", "0"], ["1", "1"]] if r[0] == "mp_bo2yemen" else [["0", "0"]]))
            if (rows["crate_unreachable"] or len(rows["crate_route"]) != len(exercise)
                    or checks != Counter((r[4], r[7]) for r in claims)):
                failures["crate_route"] += 1
        if walk or rows["crate_walk"]:
            paths = Counter()
            for row in rows["crate_walk"]:
                if len(row) != 13 or not all(v.isdigit() for v in row[5:]):
                    continue
                start, reach, steps, peak, use, selected, arrived = map(int, row[6:])
                if (start >= 100 and reach <= 82 and steps >= 3 and 0 < peak <= 40 and
                        steps * (peak + 1) >= start - reach and use >= 8 and selected == arrived == 1):
                    paths[row[4], row[5]] += 1
            if (len(rows["crate_walk"]) != len(exercise) or
                    paths != Counter((r[4], r[7]) for r in claims)):
                failures["crate_walk"] += 1
        empty = Counter((r[4], r[5]) for r in rows["crate_empty"])
        if empty != Counter((r[4], r[7]) for r in claims if r[6] == "ammo"):
            failures["crate_ammo"] += 1
        if (taken != expected or len(claims) != len(exercise) or
                any(Counter(tuple(r[4:7]) for r in rows[event]) != bodies
                    for event in ("crate_flight", "crate_landed"))):
            failures["crate_delivery"] += 1
        return
    if exercise == ["emergency"]:
        falling = {r[6]: r for r in rows["crate_flight"]}
        landed = {r[6]: r for r in rows["crate_landed"]}
        if (len(falling) != 4 or falling.keys() != landed.keys()
                or len(rows["crate_flight"]) != 4 or len(rows["crate_landed"]) != 4
                or any(not item.isdigit() or flight[4] != NATIVE["emergency"]
                       or not KEY.fullmatch(flight[5]) or flight[5] == "none"
                       or landed[item][4:] != flight[4:] or int(flight[2]) >= int(landed[item][2])
                       for item, flight in falling.items())):
            failures["emergency_delivery"] += 1
        if require_route or rows["crate_strip"]:
            strip = rows["crate_strip"]
            if (len(strip) != 4 or len({r[6] for r in strip}) != 4 or any(
                    r[7] != "1" or r[6] not in landed or r[4:7] != landed[r[6]][4:]
                    or int(r[2]) < int(landed[r[6]][2]) for r in strip)):
                failures["emergency_route"] += 1
        return
    if exercise == ["escort", "reaper"]:
        places = [r[4] for r in rows["open_site"] if r[5].isdigit()]
        pilot = [r[6] for r in rows["bw_air"] if r[4:6] == ["0", "escort"]]
        cargo = [r[6] for r in rows["bw_air"] if r[4:6] == ["0", "cargo"]]
        supplies = [r for r in rows["device"] if r[4:6] == ["0", "supply"]]
        launches = [r for r in rows["bw_remote"] if r[4:6] == ["1", "missile"]]
        impacts = [r for r in rows["bw_remote"] if r[4:6] == ["1", "impact"]]
        if "0" not in places or len(places) < 2 or len(set(places)) != len(places):
            failures["open_field"] += 1
        if (len(pilot) != 1 or not 1 <= len(cargo) <= 5 or set(pilot) != set(cargo)
                or len(cargo) != len(supplies)):
            failures["escort_delivery"] += 1
        if (not 1 <= len(launches) <= 12 or len(impacts) != len(launches)
                or any(int(a[2]) >= int(b[2]) for a, b in zip(launches, impacts))
                or [r[6] for r in launches] != [str(11-i) for i in range(len(launches))]):
            failures["reaper_hits"] += 1
        return
    if exercise not in (["heli"], ["pave"], ["osprey"]):
        failures["air_exercise"] += 1
        return
    samples = rows["flight"]
    if (len(samples) < 12 or any(r[4] != exercise[0]
            or not all(re.fullmatch(r"-?\d+", v) for v in r[5:8])
            or not r[8].isdigit() or r[9] not in ("0", "1") or r[10] not in ("0", "1") for r in samples)):
        failures["flight_sample"] += 1
        return
    x0, y0 = (int(v) for v in samples[0][5:7])
    distance = max((int(row[5]) - x0)**2 + (int(row[6]) - y0)**2 for row in samples)
    if distance < 1500**2 or not any(int(row[8]) > 0 for row in samples):
        failures["flight_path"] += 1
    if exercise == ["pave"] and not any(row[10] == "1" for row in samples):
        failures["pave_turrets"] += 1
    if exercise == ["osprey"]:
        drops = [row for row in rows["bw_air"] if row[4:6] == ["0", "cargo"]]
        if not any(row[9] == "1" for row in samples) or not 1 <= len(drops) <= 4:
            failures["gunner_delivery"] += 1


def check_pilot(rows, exercise, bots, failures):
    """The last kill of this short round must come from an unmanned gun."""
    types = {("heli",): ["script_vehicle", "cobra_20mm_mp"],
             ("pave",): ["misc_turret", "pavelow_minigun_mp"]}
    identity = types.get(tuple(exercise or ()))
    pilots = rows["pilot"]
    if (identity is None or rows["pilot_unknown"] or len(pilots) != 1
            or [r[4:] for r in rows["air_kit"]] != [["0", "assault"]]):
        failures["pilot_actor"] += 1
        return
    row = pilots[0]
    when, victim, owner = row[2], row[4], row[5]
    if (owner != "0" or victim == owner or row[6:8] != identity or not row[8].isdigit()
            or row[8] != row[9] or row[10] != "0"
            or [(r[2], *r[4:7]) for r in rows["opponent_kill"]] != [(when, owner, victim, identity[1])]
            or [(r[2], *r[4:]) for r in rows["bw_point"]] != [(when, owner, "streak", "1")]):
        failures["pilot_credit"] += 1
    roster = Counter(map(str, range(bots)))
    if (row[11:13] != ["1", "1"] or not row[13].isdigit() or len(rows["winner"]) != 1
            or victim not in roster or any(Counter(r[4] for r in rows[k]) != roster
                                           for k in ("replay_begin", "leftover", "replay_exit"))):
        failures["pilot_replay"] += 1


def check_ordnance(rows, failures):
    """Check stock, ADS, every fired round and the returned inventory."""
    from strike_weapons import BELT, LAUNCHER

    spec = {"deathmachine": (BELT, 150, 0), "warmachine": (LAUNCHER, 6, 6)}
    expected = Counter((r[4], r[5]) for r in rows["calling"] if r[5] in spec)
    ready = Counter((r[4], r[5]) for r in rows["issue_ready"] if r[5] in spec and
                    r[6:] == [str(v) for v in spec[r[5]]] + ["1"])
    done = Counter((r[4], r[5]) for r in rows["issue_done"] if r[5] in spec and
                   r[6:11] == [str(sum(spec[r[5]][1:])), str(int(bool(spec[r[5]][2]))), "1", "1", "1"]
                   and r[11] not in ("", "none", BELT, LAUNCHER) and r[11] == r[12])
    if (expected != ready or expected != done or
            len(rows["issue_ready"]) != sum(expected.values()) or len(rows["issue_done"]) != sum(expected.values())):
        failures["temporary_weapon"] += 1


def check_cluster(rows, calls, failures):
    """The last simulated impact must be visible before the pilot gets control back."""
    for (slot, kind), count in calls.items():
        if kind != "hellstorm":
            continue
        events = [r for r in rows["bw_remote"] if r[4] == slot]

        def times(action):
            return [int(r[2]) for r in events if r[5] == action]

        start, split, impacts, release = map(times, ("start", "cluster", "bomblet", "release"))
        if (count != 1 or len(start) != 1 or len(split) != 1 or len(impacts) != 6 or len(release) != 1
                or not all(r[6] == "6" for r in events if r[5] == "cluster")):
            failures["cluster_coverage"] += 1
            continue
        if not (start[0] + 700 <= split[0] < min(impacts) and max(impacts) + 850 <= release[0]):
            failures["cluster_timing"] += 1


def check_remote_replay(rows, bots, failures):
    """Treat a new map load during the requested replay as an aborted test."""
    links = rows["socket_linked"]
    if len(rows["init"]) != 1 or rows["socket_restart"]:
        failures["remote_restart"] += 1
    if len(links) != 1 or [v[4:6] for v in rows["socket_retained"]] != [v[4:6] for v in links]:
        failures["remote_socket"] += 1
        return
    owner, socket = links[0][4:6]
    actions = [v for v in rows["bw_remote"] if v[4] == owner]
    if (not socket.isdigit() or not 18 <= int(socket) < 2046 or
            [(r[5], r[6]) for r in actions] != [("start", "rcxd"), ("impact", "1"), ("release", "rcxd")]):
        failures["remote_sequence"] += 1
        return
    if not any(r[2] == actions[1][2] and r[4] == owner for r in rows["opponent_kill"]):
        failures["remote_kill"] += 1
    starts = Counter(r[4] for r in rows["replay_begin"])
    samples = Counter(r[4] for r in rows["replay_frame"] if r[5] == "spectator" and r[6] == owner)
    if (len(starts) != bots or any(n != 1 for n in starts.values()) or set(samples) != set(starts)
            or any(n < 19 for n in samples.values()) or starts != Counter(r[4] for r in rows["replay_exit"])
            or any(int(r[2]) <= int(actions[-1][2]) for r in rows["replay_begin"])):
        failures["remote_replay"] += 1


def check_exercise(probe, bots, rows, failures, *, extended=True, field_sha256=None):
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
        from arsenal_profiles import PROFILES
        allowed = {(r[4], r[6]) for r in rows["library"] if r[8] == "1"}
        picks = [next((g for g in groups[i % len(groups)][1][:8] if (str(i), g) in allowed), "")
                 for i in range(bots)]
        if not all(picks):
            failures["quick_eligible"] += 1
        expect("selected", ((i, gun, gun, "none", "none") for i, gun in enumerate(picks)))
        expect("quick_profile", ((i, int(gun in SECONDARY), gun,
                                  PROFILES[gun].platform if gun in PROFILES else gun)
                                 for i, gun in enumerate(picks)))
        original = Counter(r[4] for r in rows["restored"] if r[5] == "1" and r[6] == r[7])
        if len(rows["restored"]) != bots or original != Counter(map(str, range(bots))):
            failures["quick_restore"] += 1
    elif probe == 32:
        from arsenal_profiles import PROFILES, definition, variants, weapon_name
        shots = []
        info = PROFILES["ksg"]
        for attachments in variants(info, extended=extended):
            gun = weapon_name("ksg", attachments)
            damage = definition(info, attachments)["playerDamage"]
            shots.extend((0, gun, ads, 1, 1, 1, damage) for ads in (1, 0))
        expect("slug", shots)
        expect("slug_done", [(0, len(shots) // 2)])
    elif probe == 31:
        from arsenal_profiles import PROFILES, definition, weapon_name
        import field_bindings
        import field_local

        import field_handling

        handling = field_local.is_handling(field_sha256)
        local = field_bindings.load(PROFILES) if handling or field_sha256 == field_local.LOCAL_CLASSIC_SHA else {}
        revised = field_handling.load(PROFILES.keys() - local.keys())["profiles"] if handling else {}
        magazines = {}
        for key, spec in PROFILES.items():
            w = definition(spec, ())
            if key in local:
                field_bindings.apply(w, local[key], ())
            elif key in revised:
                w["reloadAddTime"] = revised[key]["main"]["reloadAddTime"]
            if not w.get("segmentedReload"):
                magazines[weapon_name(key, ())] = (w["clipSize"], round(1000 * w["reloadAddTime"]))
        fixed("magazine_done", bots, len(magazines))
        expected = Counter((name, str(fast), str(loaded)) for name in magazines
                           for fast in (0, 1) for loaded in (0, 1))
        if not expected or Counter(tuple(r[5:8]) for r in rows["magazine"]) != expected:
            failures["magazine_coverage"] += 1
        for row in rows["magazine"]:
            if tuple(row[5:8]) not in expected:
                continue
            size, insertion = magazines[row[5]]
            if row[8:11] != ["1", str(size), row[7]]:
                failures["magazine_transfer"] += 1
            # IW4 runs at 20 Hz. Round the event up to its simulation frame,
            # then allow one tick each for the bot command and script readback.
            interval = 100 if row[6] == "1" else 50
            frame = (insertion + interval - 1) // interval * 50
            if not row[11].isdigit() or not frame <= int(row[11]) <= frame + 100:
                failures["magazine_timing"] += 1
    elif probe == 30:
        from arsenal_profiles import PROFILES, definition, variants, weapon_name
        supplies = []
        for key, spec in PROFILES.items():
            for attachments in variants(spec, extended=extended):
                name = weapon_name(key, attachments)
                weapon = definition(spec, attachments)
                loaded = weapon["clipSize"]
                supplies.append((name, 0, 1, loaded, weapon["startAmmo"] - loaded))
                supplies.append((name, 1, 1, loaded, weapon["maxAmmo"]))
        fixed("profile_done", bots, len(supplies) // 2)
        expect("issue_ammo", supplies, 5)
    elif probe == 29:
        from arsenal_profiles import PROFILES, definition
        sizes = {(key, option): definition(info, () if option == "none" else (option,))["clipSize"]
                 for key, info in PROFILES.items() if definition(info, ()).get("segmentedReload")
                 for option in ("none", "xmags")}
        fixed("insert_done", bots, len(sizes))
        required = Counter((k, o, str(stop)) for k, o in sizes for stop in (0, 1))
        if not sizes or Counter(tuple(r[5:8]) for r in rows["insert"]) != required:
            failures["insert_coverage"] += 1
        for row in rows["insert"]:
            if not all(token.isdigit() for token in row[7:]):
                failures["insert_fields"] += 1
                continue
            stop, size, count, shot, clip, reserve, valid, first, elapsed = map(int, row[7:])
            if (size != sizes.get(tuple(row[5:7])) or valid != 1 or shot != stop or
                    not 0 < first < elapsed <= 10000 + max(0, size - 16) * 600 or clip != 1 + count - shot or
                    reserve != 2 * size - count or
                    (not stop and count != size - 1) or (stop and not 0 < count < size - 1)):
                failures["insert_handling"] += 1
    elif probe == 28:
        from arsenal_finishes import TARGETS
        from arsenal_menu import SECONDARY
        from arsenal_profiles import PROFILES, models
        primary = {k: models(p) for k, p in PROFILES.items() if k not in SECONDARY}
        # The scripts and Python may enumerate in different orders.
        # Each weapon and every case must be present exactly once.
        expect("paint_secondary", ((key, 0) for key in PROFILES if key in SECONDARY), 5)
        expect("paint_slot", (
            (k, n, gate, 1, 1, n, spec["worldModel" + (str(n+1) if n else "")], 1, 1, 1, 1)
            for k, spec in primary.items() for n, gate in enumerate(TARGETS)
        ), 5)
        fixed("paint_done", bots, len(PROFILES), 6, 2)
    elif probe == 27:
        from arsenal_profiles import PROFILES, variants, weapon_name
        available = defaultdict(set)
        for key, spec in PROFILES.items():
            for attachments in variants(spec, extended=extended):
                name = weapon_name(key, attachments)
                available[name.split("_bw")[0]].add(key)
        expected = {base + "_bw" + key + "_mp" for base, keys in available.items() for key in keys}
        fixed("profile_done", bots, len(expected))
        if Counter(r[5] for r in rows["bot_profile"]) != Counter(expected):
            failures["bot_coverage"] += 1
        for row in rows["bot_profile"]:
            possible = available[row[5].split("_bw")[0]]
            if row[6] != "1" or row[7] not in possible or row[8:] != [str(len(possible)), "1", "1"]:
                failures["bot_selection"] += 1
    elif probe == 26:
        fixed("specialty_team", 1, 1, 0)
        fixed("specialty_read", 1, 1, 1)
        fixed("specialty_gate", 1, 1, 0)
        fixed("specialty_paint", 1, 0, 3500, 1, 0)
        fixed("specialty_marksman", 1, 0, 1, 1, 0, 0, 0)
        fixed("specialty_expiry", 1, 1, 1)
        fixed("specialty_clean", 1, 0, 0, 0)
    elif probe == 25:
        from career import POINTS
        expect("point_level", ((0, rank, count, count, 1) for rank in range(1, 101)
                               for count in (sum(rank >= gate for gate in POINTS),)))
        expect("point_tier", ((0, tier, 1, 0) for tier in range(11)))
        expect("point_checks", [(0, 0, len(POINTS))])
    elif probe == 24:
        from arsenal_menu import SECONDARY
        from arsenal_profiles import PROFILES, profile_options
        from arsenal_reload import ammunition

        def inventory(key, option):
            def magazine(gun):
                return PROFILES[gun].capacity(option == "xmags")
            main, side = ("famasauto", key) if key in SECONDARY else (key, "mp932")
            a, b = magazine(main), magazine(side)
            reserve = a + 7 if a > 56 else 47
            # The engine caps loose stock independently of the extended clip.
            main_stock = min(reserve, 3 * a, ammunition(PROFILES[main])[1])
            side_stock = min(59, 3 * b, ammunition(PROFILES[side])[1])
            return ["1", *map(str, (main_stock, side_stock, min(9, a - 2), min(11, b - 2)))]
        pairs = {(gun, option) for gun, spec in PROFILES.items() if gun != "mp932"
                 for option in ("none", "xmags") if option == "none" or option in profile_options(spec)}
        fixed("pair_done", bots, len(pairs))
        valid = {(str(i), key, option) for i in range(bots) for key, option in pairs}
        ready = [tuple(row[4:7]) for row in rows["pair_ready"]]
        if (Counter(r[1:] for r in ready) != Counter(pairs) or not set(ready) <= valid or
                any(r[7:] != inventory(r[5], r[6]) for r in rows["pair_ready"])):
            failures["paired_loadout"] += 1
        expect("pair_reload", ((*r, slot, 1, 1, 1, 1) for r in ready for slot in (0, 1)))
    elif probe == 22:
        from arsenal_menu import catalog
        rewards = catalog()[4]
        desired = Counter((str(slot), str(rank), kind, str(turn)) for slot in range(bots)
                          for rank in (3, 4, 8, 14, 30, 70, 94, 95, 100) for kind in packages for turn in range(8))
        if Counter(tuple(row[4:8]) for row in rows["draw"]) != desired:
            failures["draw_coverage"] += 1
        for row in rows["draw"]:
            slot, rank, kind, turn = row[4:8]
            if (slot, rank, kind, turn) not in desired:
                continue
            picks = row[8:]
            if int(rank) < 4:
                if picks != ["none"] * 3:
                    failures["draw_locked"] += 1
                continue
            if (len(picks) != 3 or len(set(picks)) != 3 or
                    any(k not in rewards or rewards[k].kind != kind or rewards[k].unlock > int(rank) for k in picks)):
                failures["draw_kit"] += 1
                continue
            costs = [rewards[k].cost for k in picks]
            if kind != "specialist" and len(set(costs)) != 3:
                failures["draw_cost"] += 1
            if kind == "assault" and int(rank) < 15 and max(costs) > 9:
                failures["draw_tier"] += 1
    elif probe == 21:
        # The baseline survives all reads. Only a deliberately unknown token
        # makes restoreOne itself fail. Rejected live frames are inspected
        # via the unchanged, still valid selection.
        rifle = ("scar30", "reflex", "none")
        bling = ("scar30", "reflex", "silencer")
        side = ("deserteaglegold", "none", "none")
        support = ("radar", "counter", "emp")
        # A lower level cannot take a different trio from the class file.
        none = ("none",) * 3
        phases = {
            "bling": bling + side + support,
            "switch": rifle + none + support,
            "reserved": rifle + none + support,
            "blocked": rifle + none + support,
            "ordinary": rifle + side + support,
            "pair": rifle + side + support,
            "replaced": none + side + support,
            "invalid": none + side + support,
            "demoted": rifle + none + none,
            "starter": none + none + none,
            "again": bling + side + support,
        }
        if not extended:
            reverse = ("scar30", "silencer", "reflex") + side + support
            phases.update(retired=rifle + side + support, reverse=reverse, denied=reverse)
        expect("recall", ((slot, phase, int(phase != "invalid"), 1, *contents)
                          for slot in range(bots) for phase, contents in phases.items()))
    elif probe == 19:
        from arsenal_menu import catalog, starter_lists
        perks = [k for k, r in catalog()[4].items() if r.kind == "specialist"]
        width = len(perks)
        mask = "[01]{" + str(width) + "}"
        roster = Counter(map(str, range(bots)))
        if any(Counter(r[4] for r in rows[k]) != roster for k in ("perk_start", "perk_return")):
            failures["specialist_roster"] += 1
        valid_slots = set(map(str, range(15)))
        expected = []
        for r in rows["perk_start"]:
            slot, bits, discount = r[4:7]
            if (not re.fullmatch(mask, bits) or bits.count("1") > 3 or r[7] not in valid_slots
                    or discount not in ("0", "1") or (slot.isdigit() and int(slot) % 2 and discount != "1")):
                failures["specialist_initial"] += 1
                continue
            # The starter set prioritizes Sleight of Hand, Marathon and Steady Aim.
            # Skip owned perks, then consider the others in registration order.
            first = starter_lists()["specialist"]
            order = [perks.index(k) for k in first] + [n for n, k in enumerate(perks) if k not in first]
            remaining = [i for i in order if bits[i] == "0"]
            for score in range(1, 9):
                tier = min(8, score + int(discount))
                count = len(remaining) if tier == 8 else tier // 2
                current = "".join("1" if i in remaining[:count] else bit for i, bit in enumerate(bits))
                expected.append((slot, score, current, count, tier - int(discount)))
        expect("perk_step", expected)
        for r in rows["perk_return"]:
            if (r[6:10] != ["0", "0", "0", "1"] or not re.fullmatch(mask, r[5])
                    or r[5] != r[11] or r[5].count("1") > 3 or r[10] not in valid_slots):
                failures["specialist_reset"] += 1
    elif probe == 3:
        if bots < 3:
            failures["incomplete_package_test"] += 1
        kinds = [packages[i % 3] for i in range(bots)]
        expect("kit", ((i, k, k, 0) for i, k in enumerate(kinds)))
        expect("reset", ((i, k, 2 if k == "support" else 0, 0) for i, k in enumerate(kinds)))
        # Only the selected Support package may earn the M.O.A.B. Two
        # objective points survive death. Hardline moves the trigger by one.
        if (Counter(r[4] for r in rows["allowance"] if r[5] in ("0", "1"))
                != Counter(map(str, range(bots)))):
            failures["allowance_coverage"] += 1
        discounts = {r[4] for r in rows["allowance"] if r[5] == "1"}
        expect("tally", ((i, 10 if k == "support" else 8 - int(k == "specialist" and str(i) in discounts), 8)
                         for i, k in enumerate(kinds)))
        threshold = 24 if "1" in discounts else 25
        costs = [r[4:7] for r in rows["bw_reward"] if r[5] == "moab"]
        # The reward event reports its catalogue cost, including the
        # Hardline credit. The two surrounding samples count actual points.
        if costs != [["1", "moab", "25"]]:
            failures["moab_threshold"] += 1
        expect("no_automatic", [(0, "assault", 25, 0), (2, "specialist", 25, 0)])
        expect("moab_wait", [(1, threshold - 1, 0)])
        expect("moab_ready", [(1, threshold - 2, 1)])
        expect("moab_press", [(1, 1, 0)])
        expect("moab_done", [(1, 0, 1)])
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
            check_cluster(rows, calls, failures)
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
        # The class weapon was invalidated. Its package must stay available.
        fixed("forget", players, 1, 0, 1)
        fixed("rotated_package", players, "support", "radar/counter/emp")
    elif probe == 12:
        for event, points, extra in (("hardline", 1, 0), ("bombs", 2, 0), ("half", 2, 1),
                                     ("pair", 3, 0), ("previous", 3, 0), ("chain", 3, 0),
                                     ("before_bonus", 23, 0), ("bonus", 24, 0)):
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


def nuke_receipts(log):
    """Use actual native kill events. Round-end threads can miss nuke_death."""
    receipts = []
    active = False
    for line in log:
        event = line.strip().split(maxsplit=1)
        if len(event) != 2:
            continue
        if event[1].startswith("InitGame"):
            if active:
                break
            active = True
        if active and event[1].startswith("ShutdownGame"):
            break
        parts = event[1].split(";")
        if (active and len(parts) == 13 and parts[0] == "K" and parts[9] == "nuke_mp"
                and parts[11] == "MOD_EXPLOSIVE"):
            receipts.append((parts[2], parts[6], parts[7]))
    return receipts


def bot_nuke_receipts(events):
    """Match both actor callbacks on builds which omit bot records in games_mp."""
    from report import details

    kills, deaths = [], []
    for tick, actor, kind, event, cause, detail, _, side in events:
        if cause != "MOD_EXPLOSIVE":
            continue
        fields = details(detail)
        if fields.get("weapon") != "nuke_mp":
            continue
        if (kind, event) == ("combat", "kill"):
            kills.append((str(tick), fields.get("victim"), str(actor), side))
        if (kind, event) == ("lifecycle", "death"):
            deaths.append((str(tick), str(actor), fields.get("attacker")))
    return kills if Counter(r[:3] for r in kills) == Counter(deaths) else []


def capture_result(run, rows, failures, require_match):
    """Match the native objective credit to the receiving package and actor."""
    agenda = defaultdict(list)
    for row in rows["scenario"]:
        if len(row) >= 6:
            agenda[row[4]].append(row)
    expected = Counter((r[2], r[5]) for r in agenda["capture_xp"])
    actual = Counter((r[2], r[5]) for r in agenda["credit"]
                     if len(r) == 9 and r[6] == "capture" and r[7].isdigit() and r[8] == "0")
    eligible = Counter(r[5] for r in agenda["eligible"])
    if (require_match or not run.get("drill") or run["mode"] not in ("koth", "gtnw")
            or run.get("equipment") or len(rows["winner"]) != 1):
        failures["capture_run"] += 1
    if eligible != Counter(map(str, range(run["bots"]))) or any(slot not in eligible for _, slot in expected):
        failures["capture_roster"] += 1
    if (not expected or max(expected.values()) != 1 or expected != actual
            or sum(actual.values()) != len(agenda["credit"])):
        failures["capture_credit"] += 1
    hits = Counter(run.get("nuke_receipts", []))
    if run["mode"] == "koth":
        stages = agenda["hq_captured"] + agenda["hq_destroyed"]
        if (not agenda["hq_captured"] or not agenda["hq_destroyed"]
                or Counter(r[2] for r in stages) != Counter(r[2] for r in agenda["capture_xp"])):
            failures["hq_cycle"] += 1
    else:
        call = agenda["nuke_start"]
        if "bot_receipts" in run:
            bot_hits = Counter(r[1:] for r in run["bot_receipts"])
            if ("nuke_receipts" in run and bot_hits != hits or
                    any(len(rows["winner"]) != 1 or r[0] != rows["winner"][0][2] for r in run["bot_receipts"])):
                failures["nuke_callbacks"] += 1
            hits = bot_hits
        if (len({t for t, _ in expected}) != 1 or len(call) != 1 or len(call[0]) != 7
                or call[0][5] not in ("allies", "axis") or call[0][6] not in eligible
                or not any(actor == call[0][6] for _, actor in expected)
                or not any(len(w) > 4 and w[4] == call[0][5] for w in rows["winner"])
                or hits != Counter((slot, call[0][6], call[0][5]) for slot in eligible)):
            failures["nuke_finish"] += 1
    return dict(map=run["map"], mode=run["mode"], speed=run["speed"], players=len(eligible),
                rotated=run["status"] == "rotated", capture_awards=sum(expected.values()),
                package_points=sum(actual.values()), hq_captured=len(agenda["hq_captured"]),
                hq_destroyed=len(agenda["hq_destroyed"]), nukes=len(agenda["nuke_start"]),
                nuke_kills=sum(hits.values()),
                failures=dict(sorted(failures.items())))


def accepted_calls(rows, failures):
    """Match the native return value, original package, actor and exact ticket."""
    expected = len(set(NATIVE.values()))
    observed = rows["hardpoint_watch"]
    for row in observed:
        if row[4] != str(expected):
            failures["native_handler_count"] += 1
    receipts = Counter()
    consumed = Counter()
    actors = {r[4] for r in rows["arms"]}
    used = Counter()
    deferred = Counter()
    for event in ("hardpoint_accepted", "hardpoint_used", "hardpoint_retained", "hardpoint_deferred"):
        for row in rows[event]:
            slot, reward, action, ticket = row[4:8]
            if (not observed or NATIVE.get(reward) != action or not slot.isdigit() or not ticket.isdigit()
                    or slot not in actors):
                failures["native_ticket"] += 1
                continue
            key = slot, reward, ticket
            if event == "hardpoint_accepted":
                receipts[key] += 1
            elif event == "hardpoint_used":
                consumed[key] += 1
                used[reward] += 1
            elif event == "hardpoint_deferred":
                deferred[reward] += 1
            else:
                failures["accepted_but_retained"] += 1
    if receipts != consumed:
        failures["native_consumption"] += 1
    earned = Counter((r[4], r[5]) for r in rows["bw_reward"])
    charged = Counter((slot, reward) for (slot, reward, _) in receipts.elements())
    if charged - earned:
        failures["unearned_call"] += 1
    return {"native_watchers": len(observed), "native_uses": dict(sorted(used.items())),
            "native_retries": dict(sorted(deferred.items()))}


def reward_activity(timeline, bot_log=()):
    """Match issued and consumed tickets per player. Observations do not prove causation."""
    from report import details

    earned, used, picks_by_id, perks, unmatched = (Counter() for _ in range(5))
    queue = defaultdict(list)
    choices = {}
    end = None
    for row in timeline:
        kind, stamp = row[3], int(row[2])
        if kind == "end":
            end = stamp
            break
        if kind == "bw_choice":
            if row[5] in PACKAGES and all(KEY.fullmatch(x) for x in row[8:11]):
                choices.setdefault(row[4], (row[5], row[8:11]))
            continue
        if kind not in {"bw_reward", "bw_deployed", "hardpoint_used", "bw_perk"} or not KEY.fullmatch(row[5]):
            continue
        slot, item = row[4:6]
        pending = queue[slot, item]
        if kind == "bw_perk":
            perks[item] += 1
        elif kind == "bw_reward":
            pending.append(stamp)
            earned[item] += 1
        elif pending and pending[0] <= stamp:
            used[item] += 1
            pending.pop(0)
        else:
            unmatched[item] += 1

    waiting = []
    by_slot = defaultdict(list)
    if end is not None and any(queue.values()):
        for tick, actor, kind, action, state, detail, _ in bot_log:
            if tick > end:
                break
            by_slot[str(actor)].append((tick, kind, action, state, detail))
    for (slot, item), times in sorted(queue.items()):
        for start in times:
            context = Counter()
            for tick, kind, action, state, detail in by_slot[slot]:
                if tick < start:
                    continue
                if kind == "snapshot":
                    fields = details(detail)
                    context["samples"] += 1
                    if fields.get("target", "-1") != "-1":
                        context["has_target"] += 1
                    if fields.get("alive") == "0":
                        context["dead"] += 1
                elif kind == "event":
                    if (action, state) == ("killstreak", "camp") and detail == item:
                        context["seeking_cover"] += 1
                    if (action, state) == ("crate_cap", "go"):
                        context["pursuing_drop"] += 1
                    if (action, state) == ("killcam", "start"):
                        context["entered_killcam"] += 1
            waiting.append({"reward": item, "remaining_ms": None if end is None else end - start,
                            "observations": dict(context)})

    for package, picks in choices.values():
        if package != "specialist":
            picks_by_id.update(picks)
    return dict(first_packages=dict(Counter(kind for kind, _ in choices.values())),
                selected_rewards=dict(picks_by_id), issued=dict(earned), used=dict(used),
                unmatched_use=dict(unmatched), pending=waiting, perks=dict(perks))


def summarize(run, audit, *, require_match=False):
    """Isolate one map. Only probe 7 reads its explicit next-map receipt."""
    name, mode = run["map"], run["mode"]
    if not re.fullmatch("mp_[a-z0-9_]+", name) or not KEY.fullmatch(mode):
        raise ValueError("Invalid trial identifiers")
    rows = defaultdict(list)
    timeline = []
    failures = Counter()
    rotated = False
    for line in audit:
        row = line.rstrip("\r\n").split("|")
        if not row[0]:
            continue
        if row[0] == run["sentinel"]:
            if run.get("equipment") != 7:
                break
            rotated = True
            if len(row) >= 4 and row[3] == "map_package" and row[2].isdigit():
                rows["rotated_package"].append(row)
            continue
        if rotated:
            break
        if len(row) < 4 or row[:2] != [name, mode] or not row[2].isdigit():
            failures["bad_record"] += 1
            continue
        event = row[3]
        if len(row) < FIELDS.get(event, 4):
            failures["truncated_record"] += 1
            continue
        rows[event].append(row)
        if run.get("equipment") == 1:
            timeline.append(row)
    if run["status"] != "rotated":
        failures["rotation"] += 1
    if run.get("zone_errors"):
        failures["asset_zone"] += run["zone_errors"]

    if run.get("capture_check"):
        return capture_result(run, rows, failures, require_match)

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
    if rows["stale_device"]:
        failures["stale_device"] += len(rows["stale_device"])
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
    controlled = probe == 23 or (probe == 20 and run.get("exercise") != ["scan"])
    if probe == 4:
        check_ordnance(rows, failures)
    if probe == 33:
        check_remote_replay(rows, run["bots"], failures)
    if probe == 23:
        check_pilot(rows, run.get("exercise"), run["bots"], failures)
    if probe == 20:
        check_air_support(rows, run.get("exercise"), failures, run.get("require_route", False),
                          run.get("walk_crates", False))
    extended = run.get("inventory", "expanded") == "expanded"
    check_exercise(4 if controlled else probe, run["bots"], rows, failures, extended=extended,
                   field_sha256=run.get("field_sha256"))
    if (probe in (4, 5, 10, 11) or controlled) and "exercise" in run:
        # A misspelled ID does not emit a calling event. Check the original
        # slot assignments, including any repeated rewards on different slots.
        requested = Counter((str(i), reward) for i, key in enumerate(run["exercise"])
                            for reward in (key.split(".") if probe == 11 else [key]))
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
        if Counter(r[5] for r in rows["art"]) != Counter(choices.keys()):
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
            if variants != Counter(p.rsplit("/", 1)[-1] for p in weapon_files(extended=extended)):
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
    if probe == 14 or rows["profile_cycle"] or rows["profile_trigger"] or rows["profile_burst"]:
        from arsenal_profiles import PROFILES, variants, weapon_name, definition, weapon_files
        bursts = {}
        triggers = {}
        for key, info in PROFILES.items():
            for attachments in variants(info, extended=extended):
                spec = definition(info, attachments)
                auto = "1" if spec["fireType"] == "Full Auto" else "0"
                family = {"rifle": "burst_rifle" if info.burst else "assault_rifle" if auto == "1" else "semi_auto",
                          "smg": "smg", "pistol": "pistol", "mg": "lmg",
                          "spread": "shotgun", "sniper": "sniper"}[spec["weaponClass"]]
                triggers[weapon_name(key, attachments)] = ([auto, auto, family], float(spec["fireTime"]))
                if info.burst:
                    bursts[weapon_name(key, attachments)] = str(info.burst)
        if Counter((r[5], r[6]) for r in rows["profile_burst"]) != Counter(bursts.items()):
            failures["burst_coverage"] += 1
        seen = {r[5] for r in rows["profile_trigger"]}
        if seen != set(triggers) or len(seen) != len(rows["profile_trigger"]):
            failures["trigger_coverage"] += 1
        for row in rows["profile_trigger"]:
            values, interval = triggers.get(row[5], ([], 0))
            try:
                match = abs(float(row[9]) - interval) < 0.00051
            except ValueError:
                match = False
            if row[6:9] != values or not match:
                failures["trigger_mode"] += 1
        tested = {r[5] for r in rows["profile_cycle"]}
        expected = {p.split("/")[-1] for p in weapon_files(extended=extended)}
        if tested != expected or len(tested) != len(rows["profile_cycle"]):
            failures["profile_coverage"] += 1
        for row in rows["profile_cycle"]:
            if row[5] in bursts and row[10] != bursts[row[5]]:
                failures["burst_size"] += 1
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
            if (not row[6].isdigit() or not 1 <= int(row[6]) <= 100 or row[6] != row[7]
                    or row[8:12] != ["0", "1", "1", "0"]):
                failures["level_gate"] += 1
            if idx in PROFILES and (row[6] != str(levels[idx]) or row[12] != "1"
                                    or not row[13].isdigit() or int(row[13]) < 1):
                failures["profile_issue"] += 1
        if len(set(by_slot("level_done"))) != run["bots"]:
            failures["level_incomplete"] += 1
    if probe == 16 or rows["editor"]:
        standard = ["scar30", "deserteaglegold", "support"]
        # Restoring the original class weapons preserves the player package.
        empty = ["none", "none", "specialist"]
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
        if (tested != Counter(choices.keys()) or len(set(by_slot("strike_done"))) != run["bots"]
                or any(row[5] != str(len(choices)) for row in rows["strike_done"])):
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
        "native_actions": labels("native"), "temporary_weapons": labels("issue_done"),
        **accepted_calls(rows, failures),
        **({"activity": reward_activity(timeline, run.get("activity_log", ()))} if timeline else {}),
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
        "burst_modes": len(rows["profile_burst"]), "trigger_modes": len(rows["profile_trigger"]), "bot_choices": len(rows["bot_profile"]),
        "slug_shots": len(rows["slug"]),
        "magazines": len(rows["magazine"]), "issue_ammo": len(rows["issue_ammo"]),
        "camo_models": len(rows["paint_slot"]),
        "reload_sequences": len(rows["insert"]),
        "level_boundaries": len(rows["boundary"]), "class_editor": len(rows["editor"]),
        "class_transfers": len(rows["packet"]), "preset_checks": len(rows["recall"]),
        "paired_loadouts": len(rows["pair_ready"]), "paired_reloads": len(rows["pair_reload"]),
        "reward_draws": len(rows["draw"]), "vehicle_kills": len(rows["pilot"]),
        "strike_boundaries": len(rows["strike_level"]),
        "specialist_steps": len(rows["perk_step"]), "specialist_respawns": len(rows["perk_return"]),
        "quick_resets": len(rows["restored"]), "blocked_sites": len(rows["blocked_site"]),
        "air_samples": len(rows["airspace"]), "clear_sites": sum(r[8] == "1" for r in rows["airspace"]),
        "reaper_sight": sum(r[10] == "1" for r in rows["airspace"]),
        "service_checks": len(rows["services"]), "native_pickups": len(rows["crate_claimed"]),
        "crate_approaches": len(rows["crate_walk"]),
        "flight_samples": len(rows["flight"]), "flight_sight": sum(r[8] != "0" for r in rows["flight"]),
        "cargo": sum(r[5] == "cargo" for r in rows["bw_air"] if len(r) > 5),
        "device_hits": sum(int(r[8]) for r in rows["counterfire"] if r[8].isdigit()),
        "failures": dict(sorted(failures.items())),
    }
    return result


def read_run(folder, *, require_match=False):
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    # A match can rotate normally even if an IW4x asset conversion failed.
    errors = set()
    for name in ("stdout.txt", "console_mp.log"):
        console = folder / name
        if not console.is_file():
            continue
        for line in console.read_text(encoding="utf-8", errors="replace").splitlines():
            if re.search(r"not loading the mod's fastfile|mod\.ff.*could not be converted|"
                         r"(?:couldn't load|missing|failed to load).*bw_badge_", line, re.I):
                errors.add(line.strip())
    run["zone_errors"] = len(errors)
    if run.get("capture_check") and run["mode"] == "gtnw":
        games = folder / "games_mp.log"
        if games.is_file():
            lines = games.read_text(encoding="utf-8", errors="replace").split("ShutdownGame:", 1)[0].splitlines()
            if any(re.match(r"\s*\d+:\d+\s+[JDK];", line) for line in lines):
                run["nuke_receipts"] = nuke_receipts(lines)
        bot_log = folder / "bot_ai_test.log"
        if bot_log.is_file():
            from report import events
            run["bot_receipts"] = bot_nuke_receipts(events(bot_log, run["map"], "gtnw", with_team=True))
    if run.get("equipment") == 1:
        from report import events
        run["activity_log"] = events(folder / "bot_ai_test.log", run["map"], run["mode"])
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
