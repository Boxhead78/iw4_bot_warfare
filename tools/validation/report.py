"""Summarize private validation sessions without publishing player data or raw logs."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import median

MODE_EVENTS = {"koth": ("hq",), "dd": ("dem",), "ctf": ("ctf", "cap")}
SITES = dict(dom=3, ctf=2, oneflag=1, sd=2, dd=2, sab=2, arena=1, koth=1, gtnw=1)
ERROR = re.compile(
    r"script (?:runtime |compile )?error|unknown function|script stack overflow|"
    r"exceeded maximum|infinite loop|unhandled exception|fatal error|couldn't load map|"
    r"could not find zone|invalid opcode|script link error|server crashed|out of memory", re.I)


def audit(path: Path) -> list[list[str]]:
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="ascii", errors="ignore").splitlines():
        p = line.split("|")
        if len(p) >= 5 and p[2].isdecimal():
            rows.append(p)
    return rows


SNAPSHOT_FIELDS = (
    "alive weapon clip stock stance ads target trace lost goal next_wp second_wp route_seed "
    "route_style team_tactic tactic_phase reload sprint priority_obj fire_profile fire_mode "
    "fire_down weapon_personality archetype combat_class situation skill skill9_roll "
    "skill9_profile aim_time reaction_time aim_profile visible_bone target_bone "
    "actual_aim_bone acquisition_left mantle_active mantle_move life_active_ms fast_travel "
    "turret turret_fire nav_failed"
).split()


def check_snapshots(path: Path) -> Counter:
    """Audit completed diagnostic runs without retaining names or the whole file.

    This is stricter than the regular reader, which accepts partial evidence
    from older builds. Missing or interleaved writes must fail this check.
    """
    totals = Counter()
    with path.open("rb") as stream:
        for i, line in enumerate(stream, start=1):
            if line.startswith(b"#") or not line.strip():
                continue
            fields = line.rstrip(b"\r\n").split(b"|")
            if (not line.endswith(b"\n") or len(fields) != 13 or fields[:2] != [b"BOTAI", b"v=1"]
                    or not fields[11].startswith(b"detail=") or not fields[12].startswith(b"pos=")):
                raise ValueError(f"Incomplete diagnostic row {i}")
            totals["rows"] += 1
            if fields[8] != b"kind=snapshot":
                continue
            keys = [field.partition(b"=") for field in re.split(rb",(?=[a-z0-9_]+=)", fields[11][7:])]
            if ([k.decode("ascii") for k, _, _ in keys] != SNAPSHOT_FIELDS
                    or any(not sep or not value for _, sep, value in keys)):
                raise ValueError(f"Incomplete snapshot at row {i}")
            totals["snapshots"] += 1
            totals["longest"] = max(totals["longest"], len(line.rstrip(b"\r\n")))
    return totals


def events(path: Path, name: str, mode: str, *, with_team=False):
    """Bot names are never decoded. Ignore the next map even when it has the same mode."""
    if not path.exists():
        return
    prefix = f"|map={name}|mode={mode}|".encode("ascii")
    with path.open("rb", buffering=1024 * 512) as stream:
        for line in stream:
            if prefix not in line or not line.startswith(b"BOTAI|v=1|t="):
                continue
            p = line.rstrip().split(b"|")
            if len(p) != 13:
                continue
            try:
                event = (int(p[2][2:]), int(p[5][3:]), p[8][5:].decode("ascii"),
                         p[9][7:].decode("ascii"), p[10][6:].decode("ascii"),
                         p[11][7:].decode("ascii", "ignore"), p[12][4:].decode("ascii", "ignore"))
                yield event + (p[7][5:].decode("ascii", "ignore"),) if with_team else event
            except ValueError:
                continue


def details(data: str) -> dict[str, str]:
    return dict(p.split("=", 1) for p in data.split(",") if "=" in p)


def gameplay(path: Path, name: str, mode: str) -> tuple[Counter, list, Counter, Counter]:
    stat, camera, skills = Counter(), Counter(), Counter()
    reaction = []
    previous, first, spawned, sheltering = {}, {}, {}, {}
    visits = set()
    roles = set()
    sites = set()
    objective = MODE_EVENTS.get(mode, (mode,))
    for t, bot, kind, action, state, data, pos in events(path, name, mode):
        if kind == "lifecycle":
            sheltering.pop(bot, None)
            first.pop(bot, None)
            previous.pop(bot, None)
            if action == "connect":
                skills[details(data).get("skill9_profile", "unknown")] += 1
            if action == "spawn":
                spawned[bot] = t
                sites.add(pos)
            elif action == "death":
                stat["deaths"] += 1
                if 0 <= t - spawned.get(bot, -99999) < 4000:
                    stat["early_deaths"] += 1
                spawned.pop(bot, None)
        elif kind == "combat":
            if action == "kill":
                if details(data).get("victim") == str(bot):
                    stat["self_kills"] += 1
                else:
                    stat["kills"] += 1
                    stat["headshots"] += int(state == "MOD_HEAD_SHOT")
            if action == "target" and state == "changed":
                p = details(data)
                a, b = int(p["old"]), int(p["new"])
                if 0 <= a < 18 and 0 <= b < 18:
                    stat["switches"] += 1
                    pt, pa, pb = previous.get(bot, (-1, -1, -1))
                    if a == pb and b == pa and 0 < t - pt <= 250:
                        stat["returns_250ms"] += 1
                    previous[bot] = (t, a, b)
                else:
                    previous.pop(bot, None)
                if 0 <= b < 18:
                    first[bot] = (t, b)
                else:
                    first.pop(bot, None)
            if action == "kill_confirmed":
                previous.pop(bot, None)
                first.pop(bot, None)
            if action == "fire" and state in ("start", "tap") and bot in first:
                p = details(data)
                started, target = first[bot]
                if p.get("target") == str(target):
                    if 0 <= t - started <= 3000 and p.get("blind", "0") == "0":
                        reaction.append(t - started)
                    first.pop(bot, None)
            if action == "reward_ready":
                stat["rewards"] += 1
                if state == "nuke":
                    stat["nuke_ready"] += 1
            if action == "fire" and state in ("start", "tap"):
                mode_name = details(data).get("mode", "unknown")
                stat["fire_" + mode_name] += 1
        elif kind == "movement":
            if action == "goal" and state == "reached":
                stat["goals"] += 1
            if action == "navigation_failure":
                stat["replans"] += 1
            if action == "mantle_assist":
                stat["mantle_" + state] += 1
                stat["alignment_timeout"] += int(data == "alignment_timeout")
        elif kind in ("role", "event"):
            if kind == "event" and action == "air_cover":
                if state == "start":
                    sheltering[bot] = t
                elif state == "stop" and bot in sheltering:
                    elapsed = t - sheltering.pop(bot)
                    stat["sheltered"] += 1
                    stat["shelter_ms"] += elapsed
                    stat["longest_shelter_ms"] = max(elapsed, stat["longest_shelter_ms"])
            if action in objective:
                stat["orders"] += 1
                roles.add((action, state, data.split(",")[0] if kind == "event" else ""))
            if action == "stuck":
                stat["stuck"] += 1
        elif kind == "snapshot":
            try:
                xyz = tuple(float(v) for v in pos.split(","))
                if len(xyz) == 3 and "alive=1" in data:
                    visits.add(tuple(int(v // sz) for v, sz in zip(xyz, (256, 256, 128))))
            except ValueError:
                pass
        elif action == "final_killcam" and kind == "server":
            camera[state] += 1
        elif action == "streak_specialist" and state == "selected":
            stat["specialists"] += 1
    stat.update(dict(role_types=len(roles), spawn_positions=len(sites), cells=len(visits)))
    return stat, reaction, skills, camera


def approach_times(rows):
    """Keep side-swapped rounds separate so an opening advantage cannot cancel itself."""
    rounds = []
    current = None
    for row in rows:
        if row[3] == "init":
            current = {"allies": [], "axis": []}
            rounds.append(current)
        elif row[3] == "end":
            current = None
        elif current is not None and row[3:5] == ["scenario", "arrival"]:
            current[row[5]].append(int(row[7]))
    for teams in rounds:
        times = [int(median(group)) if group else None for group in teams.values()]
        counts = [len(group) for group in teams.values()]
        yield times, counts, abs(times[0] - times[1]) if None not in times else None


def spawn_exposure(rows):
    """Track actual respawns separately from staggered initial arrivals."""
    starts = set()
    seen = set()
    counts = Counter()
    for row in rows:
        if row[3] == "init":
            seen.clear()
            starts.clear()
        if row[3] == "exposure" and len(row) >= 12:
            player, start = row[4], row[6]
            if player in seen:
                starts.add((player, start))
                counts["respawns"] += 1
                if int(row[10]) > 0:
                    counts["in_sight"] += 1
                    if 0 <= int(row[11]) < 450:
                        counts["in_close_sight"] += 1
            seen.add(player)
        if row[3] == "lifetime" and len(row) >= 9 and (row[4], row[5]) in starts:
            if 0 <= int(row[6]) < 4000:
                counts["lost_in_4s"] += 1
                if int(row[8]) < 160:
                    counts["lost_near_spawn"] += 1
    return counts


def complete_navigation(rows, expected=None):
    counts = set()
    for r in rows:
        if len(r) < 4 or r[3] not in ("tick", "end"):
            continue
        if len(r) <= 8 or not r[8].isdigit():
            return False
        total = base = int(r[8])
        if len(r) > 18:
            if (r[1] not in ("sd", "dd", "sab") or len(r) != 20
                    or not r[18].isdigit() or not r[19].isdigit()):
                return False
            base, turns = int(r[18]), int(r[19])
            if base + turns != total:
                return False
        if base <= 0:
            return False
        counts.add((base, total, len(r) == 20))
    if len(counts) != 1:
        return False
    return expected is None or next(iter(counts))[0] == expected


def check_run(folder: Path) -> tuple[dict, list, Counter]:
    config = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    name, mode = config["map"], config["mode"]
    raw = audit(folder / "audit.log")
    rows = [r for r in raw if r[:2] == [name, mode]]
    seen = defaultdict(list)
    for r in rows:
        seen[r[3]].append(r)
    samples = [r for r in rows if r[3] in ("tick", "end") and len(r) >= 18]
    ends = [r for r in samples if r[3] == "end"]
    stat, times, skills, camera = gameplay(folder / "bot_ai_test.log", name, mode)
    states = defaultdict(list)
    for r in seen["state"]:
        if len(r) >= 6:
            states[r[4]].append(r[5])
    errors = 0
    for log in ["stdout.txt", "stderr.txt", "console_mp.log"]:
        file = folder / log
        if file.is_file():
            errors += len(ERROR.findall(file.read_text(encoding="ascii", errors="ignore")))

    def peak(i: int):
        return max((int(row[i]) for row in samples), default=0)

    def total(i: int):
        return sum(int(row[i]) for row in ends)

    team = {"axis", "allies"}
    changed = set(states["switched"]) >= {"yes", "no"}
    team_flags = states["flag_allies"] + states["flag_axis"]
    carries = team_flags if mode in ("ctf", "oneflag") else states["bomb"]
    armed = False
    loose_bombs = 0
    for r in rows:
        if r[3] == "init" or r[3] == "bomb_defused":
            armed = False
        elif r[3] == "bomb_planted":
            armed = True
        elif r[3:5] == ["state", "planted"] and len(r) >= 6:
            armed = r[5] == "yes"
        elif r[3:6] == ["state", "bomb", "dropped"] and not armed:
            loose_bombs += 1
    control = [set(states[k]) & team for k in ("dom_a", "dom_b", "dom_c")]
    taken = sum(bool(c) for c in control)
    recaptured = sum(c == team for c in control)
    keys = {r[4] for r in seen["site"]}
    ended = len(ends)
    obs = sum(r[5] == "captured" for r in seen["objective"] if len(r) >= 6)
    winners = [r[4] for r in seen["winner"]]
    drill = config.get("drill", False)
    trial = Counter(r[4] for r in seen["scenario"])
    exposure = spawn_exposure(rows)
    # DM also runs the callback for spawn previews. These are decisions,
    # not a count of physical spawns. Exposure above is measured in play.
    reviews = [r for r in seen["spawn_review"] if len(r) >= 6]
    result = dict(map=name, mode=mode, first_mode=raw[0][1] if raw else "-", drill=int(drill),
                  status=config["status"], ready=len(seen["ready"]), players=peak(4),
                  requested=config["bots"], allies=peak(6), axis=peak(7), waypoints=peak(8),
                  spawns=total(9), spawn_positions=stat["spawn_positions"], early_deaths=stat["early_deaths"],
                  respawn_samples=exposure["respawns"], respawn_visible=exposure["in_sight"],
                  respawn_close=exposure["in_close_sight"], respawn_lost_4s=exposure["lost_in_4s"],
                  respawn_lost_nearby=exposure["lost_near_spawn"],
                  dm_checks=sum(int(r[4]) for r in reviews), dm_reselections=sum(int(r[5]) for r in reviews),
                  steps=total(10), distance=total(11), cells=stat["cells"], goals=stat["goals"],
                  replans=stat["replans"], stuck=stat["stuck"], orders=stat["orders"],
                  role_types=stat["role_types"], sites=len(keys), captures=obs,
                  dom_held=taken, dom_retake=recaptured,
                  radios=len(set(states["radio_origin"])), radio_taken=len(team & set(states["radio"])),
                  carries=carries.count("carried"), drops=team_flags.count("dropped") + loose_bombs,
                  pickup_orders=trial["pickup_order"], scripted_drop=trial["drop_test"],
                  flag_return=trial["returned"], flag_transport=trial["transport"],
                  radio_removed=trial["radio_removed"], radio_next=trial["radio_next"],
                  all_flags=trial["all_flags"],
                  holds=sum(r[5] == "1" for r in seen["hold"] if len(r) >= 6),
                  plants=max(states["planted"].count("yes"), len(seen["bomb_planted"])),
                  defuses=max(states["defused"].count("yes"), len(seen["bomb_defused"])),
                  destroyed=sum(v.count("yes") for k, v in states.items() if k.endswith("_destroyed")),
                  # Arena ends as soon as the capture completes. Some rounds
                  # have no remaining state poll after the objective event.
                  arena_taken=int(mode == "arena" and (obs > 0 or bool(team & set(states["arena"])))),
                  zone_taken=int(bool(team & set(states["zone"]))),
                  score_allies=peak(15), score_axis=peak(16), score_players=peak(17),
                  rounds=ended, winners=" ".join(winners), switched=int(changed),
                  camera_started=camera["client_started"], camera_done=camera["finished"],
                  camera_skips=camera["skipped"], camera_buffer=camera["buffer_limited"],
                  camera_pending=camera["pending"], errors=errors,
                  kills=stat["kills"], deaths=stat["deaths"], headshots=stat["headshots"],
                  shots=total(12), hits=total(13), best=peak(14), specialists=stat["specialists"],
                  nuke_ready=stat["nuke_ready"], nuke_launched=len(seen["nuke"]),
                  switches=stat["switches"], returns_250ms=stat["returns_250ms"],
                  reaction_n=len(times), reaction_median_ms=median(times) if times else "",
                  mantles=stat["mantle_start"], mantle_success=stat["mantle_success"],
                  alignment_timeouts=stat["alignment_timeout"], game_s=round(max((int(r[2]) for r in ends), default=0) / 1000, 3),
                  speed=config.get("speed", 0), wall_s=config["wall_s"], cpu_s=config["cpu_s"],
                  working_mib=round(config["peak_working_set"] / 2**20, 2) if config["peak_working_set"] else None,
                  private_mib=round(config["peak_private"] / 2**20, 2) if config["peak_private"] else None,
                  mod_sha256=config.get("mod_sha256", ""), waypoint_sha256=config.get("waypoint_sha256", ""))
    rotated = any(r[:2] == [config["sentinel"], "war"] and r[3] == "ready" for r in raw)
    result["rotation"] = int(rotated and config["status"] == "rotated")
    problems = []
    for check, key in [
        (raw and raw[0][:2] == [name, mode] and seen["ready"], "init"),
        (peak(4) == config["bots"] and (mode == "dm" or (peak(6) and peak(7))), "roster"),
        (complete_navigation(samples, config.get("expected_waypoints")), "waypoints"),
        (total(10) > 20 and total(11) > 500, "movement"),
        (len(keys) >= SITES.get(mode, 0), "entities"),
        (mode not in SITES or stat["orders"] or (drill and trial["start"]), "roles"),
        (ended > 0, "end"), (result["rotation"], "transition"), (not errors, "script"),
        (mode not in ("dd", "sd", "arena", "oneflag") or changed, "sides"),
        (not camera["started"] or camera["finished"] >= camera["started"], "unfinished_camera"),
    ]:
        if not check:
            problems.append(key)
    result["issues"] = " ".join(problems)
    return result, times, skills


def write_csv(rows: list[dict], output: Path):
    if not rows:
        raise ValueError("No complete sessions")
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--csv", type=Path, required=True)
    opt = parser.parse_args()
    rows = []
    for folder in opt.folders:
        for path in sorted(folder.rglob("run.json")):
            row, _, _ = check_run(path.parent)
            rows.append(row)
            if row["issues"]:
                print(row["map"], row["mode"], row["issues"])
    write_csv(rows, opt.csv)
    print("Runs", len(rows), "with issues", sum(bool(r["issues"]) for r in rows))


if __name__ == "__main__":
    main()
