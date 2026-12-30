"""Run real IW4x bot matches on prepared, isolated Windows server copies.

Requires Python 3.10+ and psutil. The copies need the maps, navigation CSVs, a
dedicated copy of the test package built with --probe objectives --probe profile,
and synthetic bot names. No network download, RCON or player profiles are needed.
This runner never operates on the client's or the live server's configuration.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import zipfile

import psutil

MODES = ("war", "dm", "dom", "koth", "sab", "sd", "dd", "arena", "oneflag", "ctf")
VALID = MODES + ("gtnw",)
LOGS = ("scriptdata/audit.log", "scriptdata/bot_ai_test.log",
        "logs/console_mp.log", "logs/games_mp.log")
# Shortened test rounds. Never write these values to serverbots.cfg.
LIMITS = {
    "war": dict(scorelimit=1600, timelimit=2),
    "dm": dict(scorelimit=650, timelimit=1.5),
    "dom": dict(scorelimit=42, timelimit=2),
    "koth": dict(scorelimit=30, timelimit=2.5),
    "sd": dict(timelimit=1.5, roundlimit=2, winlimit=2, roundswitch=1,
               bombtimer=25, planttime=3, defusetime=3),
    "dd": dict(timelimit=1, roundlimit=2, roundswitch=1, bombtimer=20,
               planttime=3, defusetime=3),
    "sab": dict(timelimit=2, bombtimer=25, playerrespawndelay=6, planttime=3, defusetime=3),
    "ctf": dict(timelimit=2, scorelimit=2, halftime=1, playerrespawndelay=3,
                waverespawndelay=6, returntime=17),
    "oneflag": dict(timelimit=1.5, roundlimit=2, roundswitch=1, winlimit=2,
                    playerrespawndelay=6),
    "arena": dict(timelimit=1.5, roundlimit=2, winlimit=2, roundswitch=1),
    "gtnw": dict(timelimit=2, scorelimit=40),
}


def scenario_settings(drop: bool = True) -> dict:
    """Isolate objective interactions from combat. Never include these runs in skill metrics."""
    return {
        "bw_scenario": 1, "bw_drop_test": int(drop),
        "bots_play_fire": 0, "bots_play_nade": 0, "bots_play_knife": 0,
        "bots_play_killstreak": 0, "bots_play_turrets": 0, "bots_play_obj": 0,
        "bots_play_camp": 0, "bots_play_target_other": 0, "bots_play_take_carepackages": 0,
        "bots_play_airstreak_avoidance": 0, "bots_play_jumpdrop": 0,
        "scr_ctf_scorelimit": 2, "scr_ctf_timelimit": 4, "scr_ctf_returntime": 20,
        "scr_ctf_halftime": 1, "scr_oneflag_timelimit": 2, "scr_oneflag_returntime": 20,
        "scr_sd_timelimit": 2, "scr_sd_bombtimer": 46, "scr_sd_planttime": 2,
        "scr_sd_defusetime": 2, "scr_sd_multibomb": 0,
        # A non-zero Sabotage score limit enables proximity scoring. A team
        # could win before either side actually finishes a plant.
        "scr_sab_timelimit": 3, "scr_sab_bombtimer": 32, "scr_sab_scorelimit": 0,
        "scr_sab_defusetime": 2, "scr_sab_planttime": 2,
        "scr_dd_timelimit": 1.5, "scr_dd_bombtimer": 32, "scr_dd_defusetime": 2,
        "scr_dd_planttime": 2, "scr_dd_addtime": 0.5, "scr_dd_winlimit": 2,
        "scr_dom_timelimit": 4, "scr_dom_scorelimit": 175,
        "scr_koth_timelimit": 2.5, "scr_koth_scorelimit": 90, "koth_delayPlayer": 1,
        "koth_autodestroytime": 90, "koth_captureTime": 5, "koth_destroyTime": 5,
        "koth_delaySpawn": 2, "koth_delayBeforeCapture": 2,
    }


def capture_settings():
    """Play the full GTNW objective and a radio handoff with eligible classes."""
    return dict(bw_capture_check=1, bots_loadout_rank=45, bots_loadout_allow_op=1,
                scr_game_perks=1, scr_game_hardpoints=1, scr_gtnw_scorelimit=101,
                scr_gtnw_timelimit=4, scr_nuketimer=8, scr_koth_scorelimit=65,
                scr_koth_timelimit=2.5)


def latest(file: Path, previous: int):
    """Keep enough overlap for records split between two reads of a growing log."""
    with file.open("rb") as stream:
        if file.stat().st_size >= previous:
            stream.seek(max(0, previous - 4096))
        lines = stream.read().decode("ascii", "ignore")
        return stream.tell(), lines


def waypoint_count(path: Path):
    with path.open(encoding="utf-8-sig") as src:
        count = int(src.readline())
    # The unmodified Wet Work file includes five disconnected exterior points.
    # The runtime filter is restricted to that exact layout.
    if path.name == "mp_cargoship_wp.csv" and count == 328:
        return 323
    if path.name == "mp_subbase_wp.csv" and count == 347:
        # Keep the original file in the editor. The passage exists only at run time.
        points = path.read_text(encoding="utf-8-sig").splitlines()[1:]
        expected = {133: (363, 482, 32), 153: (281, 1046, 32),
                    281: (92, 874, 33), 282: (86, 733, 33)}
        if len(points) == count and all(
                sum((float(a) - b) ** 2 for a, b in zip(points[i].split(",")[0].split(), p, strict=True)) <= 9
                for i, p in expected.items()):
            return 348
    return count


def check_lab(root: Path, drill: bool = False, walking: bool = False, equipment: bool = False) -> None:
    if drill and walking:
        raise ValueError("Select exactly one non-combat probe")
    if (root / "Start-Server.ps1").exists() or not (root / "ready.txt").is_file():
        raise ValueError(f"Expected a marked private server copy: {root}")
    if not (root / "iw4x.exe").is_file():
        raise FileNotFoundError(root / "iw4x.exe")
    package = root / "mods/mp_bots/z_svr_bots.iwd"
    with zipfile.ZipFile(package) as archive:
        if "scripts/mp/bw_observer.gsc" not in archive.namelist():
            raise ValueError("Missing validation observer")
        if ("scripts/mp/bw_traverse.gsc" in archive.namelist()) != walking:
            raise ValueError("Walk-only and combat packages cannot be interchanged")
        if ("scripts/mp/bw_scenario.gsc" in archive.namelist()) != drill:
            raise ValueError("Scenario and combat packages cannot be interchanged")
        if equipment and "scripts/mp/bw_equipment.gsc" not in archive.namelist():
            raise ValueError("Use a package built with --probe equipment")
    if equipment:
        with zipfile.ZipFile(root / "mods/mp_bots/bw_arsenal.iwd") as menu:
            if "ui_mp/scriptmenus/bw_arsenal.menu" not in menu.namelist():
                raise ValueError("Missing the shared arsenal menu")


def equipment_settings(test, ids="", chance=None):
    """Keep simulated inputs separate from observations of unassisted combat."""
    if test not in range(1, 34):
        raise ValueError("Choose an equipment probe from 1 to 33")
    if test == 20 and ids not in ("scan", "heli", "pave", "osprey", "airdrop", "sentry", "airdrop,sentry",
                                  "emergency", "escort,reaper"):
        raise ValueError("Choose scan, one helicopter, a native delivery test or escort,reaper")
    if test == 23 and ids not in ("heli", "pave"):
        raise ValueError("Choose heli or pave to check owner credit and the final replay")
    fields = {4, 5, 10, 11, 20, 23}
    if test in fields:
        item = r"[a-z0-9_]+(?:\.[a-z0-9_]+)?" if test == 11 else r"[a-z0-9_]+"
        if not re.fullmatch(item + "(?:," + item + "){0,17}", ids):
            raise ValueError("Supply the comma-separated reward IDs for the exercise")
    elif ids:
        raise ValueError("Only a field exercise takes reward IDs")
    values = {"bw_arsenal_test": test, "developer": 1}
    if test not in (1, 11):
        values.update(bots_pointstreak_chance=0, bots_play_killstreak=0, bots_loadout_rank=125,
                      bots_play_fire=0, bots_play_knife=0, bots_play_nade=0,
                      bots_loadout_allow_op=1, bots_play_take_carepackages=0)
    if test in (14, 15, 16, 17, 18, 19, 21, 22, 24, 25, 26, 28, 29, 31, 32):
        values.update(bots_play_aim=0, bots_play_move=0, bots_play_ads=0, bots_weapon_profile_chance=0)
    if test in (20, 23):
        values.update(scr_game_perks=1, scr_game_hardpoints=1)
    # The native class builder drops the second attachment without perks.
    if test in (31, 32):
        values.update(scr_game_perks=1)
    if test == 33:
        values.update(bots_play_move=0, bots_play_aim=0, bots_weapon_profile_chance=0,
                      scr_game_hardpoints=1, scr_finalkillcam_addon=1, scr_finalkillcam_time=5,
                      scr_war_scorelimit=20000, scr_war_timelimit=.8, bw_hud_test=1, bots_matchmaking=0)
    if test == 23:
        values.update(scr_war_scorelimit=100, scr_war_timelimit=1.5, bw_hud_test=1)
    if test in (27, 30):
        values.update(bots_play_move=0, bots_play_aim=0, bots_play_ads=0, bots_loadout_iw4x=1,
                      bots_weapon_profile_chance=100, bots_play_adaptive_loadouts=0, scr_game_perks=1)
    if test == 22:
        values.update(bots_loadout_reasonable=0)
    if test in (19, 21, 22, 26):
        values.update(bots_play_adaptive_loadouts=0, scr_game_perks=1)
    if ids:
        values["bw_exercise"] = ids
    if chance is not None:
        if not 0 <= chance <= 100 or test not in (1, 11):
            raise ValueError("Choose a package percentage from 0 to 100 for combat only")
        values["bots_pointstreak_chance"] = chance
    return values


def worker_cpus(selection, allowed):
    """Optional logical processor list for this disposable server only."""
    if not selection:
        return []
    if not re.fullmatch(r"[0-9]+(,[0-9]+)*", selection):
        raise ValueError("BW_TEST_CPUS must be a comma-separated list of logical processors")
    requested = sorted(set(map(int, selection.split(","))))
    if not set(requested).issubset(allowed):
        raise ValueError("Requested processors are not available to this worker")
    return requested


def write_config(file: Path, values: dict) -> None:
    body = []
    for key, value in values.items():
        if not re.fullmatch(r"[a-zA-Z0-9_]+", key) or any(c in str(value) for c in '"\r\n;'):
            raise ValueError(f"Invalid DVAR: {key}")
        body.append(f'set {key} "{value}"\n')
    with file.open("x", encoding="ascii") as output:
        output.writelines(body)


def rotation_speed(root: Path, name: str, requested: int) -> int:
    """Use the ordinary launcher path on Yemen with the shared zone loaded."""
    if name != "mp_bo2yemen" or requested == 1:
        return requested
    path = root / "usermaps" / name / (name + ".arena")
    if path.is_file() and re.search(rb'(?mi)^\s*dependency\s+"[^"]+"', path.read_bytes()):
        # Both dedicated builds can exit on devmap -> devmap even at
        # timescale 1. Match the real map_rotate path for this transition.
        return 1
    return requested


def play(root: Path, port: int, name: str, mode: str, dest: Path, *,
         bots: int = 12, speed: int = 4, limit: int = 480,
         config: dict | None = None, overrides: dict | None = None) -> dict:
    if mode not in VALID or not re.fullmatch("mp_[a-z0-9_]+", name):
        raise ValueError("Unknown mode or invalid map identifier")
    if not 1 <= speed <= 6 or not 2 <= bots <= 18:
        raise ValueError("Invalid test speed or roster size")
    drill = bool(int((overrides or {}).get("bw_scenario", 0)))
    walking = bool(int((overrides or {}).get("bw_walk_test", 0)))
    equipment = bool(int((overrides or {}).get("bw_arsenal_test", 0)))
    if equipment and (drill or walking):
        raise ValueError("Equipment exercises require a separate combat package")
    check_lab(root, drill, walking, equipment)
    requested = speed
    speed = rotation_speed(root, name, requested)
    if speed != requested:
        print(f"{name}: using normal map rotation at 1x for mounted zones (requested {requested}x)")
    selection = os.environ.get("BW_TEST_CPUS")
    cpus = worker_cpus(selection, psutil.Process().cpu_affinity()) if selection else []
    dest.mkdir(parents=True, exist_ok=False)
    mod = root / "mods/mp_bots"
    for suffix in LOGS:
        path = mod / suffix
        if path.exists():
            if path.is_symlink() or path.stat().st_nlink != 1:
                raise ValueError("Lab logs must not be shared with another installation")
            path.rename(dest / ("previous_" + path.name))
    sentinel = "mp_terminal" if name == "mp_rust" else "mp_rust"
    values = {k.lower(): v for k, v in (config or {}).items() if
              k.lower().startswith(("scr_", "bots_", "bg_"))
              and not re.search("password|guid|token|key", k, re.I)}
    values.update({"scr_" + mode + "_" + k: v for k, v in LIMITS[mode].items()})
    values.update({k.lower(): v for k, v in (overrides or {}).items()})
    values.update(
        sv_hostname="Private test", sv_lanonly=1, g_log="logs/games_mp.log", logfile=2,
        g_logsync=1, com_logfilter=0, sv_randommaprotation=0, party_enable=0,
        g_allowvote=0, sv_voice=0, sv_randombotnames=0, sv_maxclients=18, party_maxplayers=18,
        bots_manage_fill=bots, bots_manage_fill_mode=0, bots_manage_fill_watchplayers=0,
        bots_main_waitforhosttime=0, bots_test_mode=1, bots_test_log_reset=0,
        bots_main_chat=0, bots_test_log_interval=2, bots_skill=9, sv_pure=0,
        scr_game_matchstarttime=3, scr_game_roundstarttime=2, scr_finalkillcam_addon=1,
        g_gametype=mode, ui_gametype=mode, sv_maprotation=f"gametype war map {sentinel}",
    )
    if speed == 1:
        values["sv_maprotation"] = f"gametype {mode} map {name} " + values["sv_maprotation"]
        launch = ["+map_rotate"]
    else:
        launch = ["+devmap", name, "+wait", "10", "+timescale", str(speed)]
    cfg = root / "userraw/bw_validation.cfg"
    write_config(cfg, values)
    cmd = [str(root / "iw4x.exe"), "-dedicated", "-stdout", "+set", "net_ip", "127.0.0.1",
           "+set", "net_port", str(port), "+set", "sv_lanonly", "1",
           "+set", "fs_game", "mods/mp_bots", "+exec", cfg.name,
           "+set", "ui_gametype", mode, "+set", "g_gametype", mode, *launch]
    report = dict(map=name, mode=mode, bots=bots, speed=speed, sentinel=sentinel, drill=drill,
                  mod_sha256=sha256((mod / "z_svr_bots.iwd").read_bytes()).hexdigest(),
                  start=time.time(), port=port, cpu_s=0, peak_working_set=0, peak_private=0,
                  status="time_limit", samples=0, walking=walking)
    report.update(requested_speed=requested, launch_command=launch[0])
    if drill and values.get("bw_capture_check"):
        report["capture_check"] = True
    if equipment:
        report["equipment"] = int(overrides["bw_arsenal_test"])
        if report["equipment"] in (4, 5, 10, 11, 20, 23) and values.get("bw_exercise"):
            report["exercise"] = values["bw_exercise"].split(",")
        if report["equipment"] == 20 and set(report.get("exercise", [])) & {"airdrop", "sentry", "emergency"}:
            report["require_route"] = True
            if values.get("bw_walk_crates"):
                report["walk_crates"] = True
        report["arsenal_sha256"] = sha256((mod / "bw_arsenal.iwd").read_bytes()).hexdigest()
        if report["equipment"] == 31 and (mod / "mod.ff").is_file():
            # Record the loaded release before any timing measurements.
            # Clip insertion frames may differ between the two motion sets.
            report["field_sha256"] = sha256((mod / "mod.ff").read_bytes()).hexdigest()
        with zipfile.ZipFile(mod / "bw_arsenal.iwd") as archive:
            if "mp/bw_bling.csv" in archive.namelist():
                header = archive.read("mp/bw_bling.csv").splitlines()[0]
                report["inventory"] = {b"mode,standard": "standard", b"mode,expanded": "expanded"}[header]
    wp = mod / f"scriptdata/waypoints/{name}_wp.csv"
    if wp.is_file():
        report["waypoint_sha256"] = sha256(wp.read_bytes()).hexdigest()
        report["expected_waypoints"] = waypoint_count(wp)
    audit = mod / LOGS[0]
    start = changed = time.monotonic()
    size = 0
    proc = None
    try:
        with (dest / "stdout.txt").open("xb") as out, (dest / "stderr.txt").open("xb") as err:
            proc = subprocess.Popen(
                cmd, cwd=root, stdin=subprocess.PIPE, stdout=out, stderr=err,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS,
            )
        report["pid"] = proc.pid
        monitor = psutil.Process(proc.pid)
        if cpus:
            monitor.cpu_affinity(cpus)
            report["logical_processors"] = monitor.cpu_affinity()
        (dest / "launch.json").write_text(json.dumps(report), encoding="utf-8")
        while time.monotonic() - start < limit:
            if proc.poll() is not None:
                report.update(status="exited", exit_code=proc.returncode)
                break
            try:
                cpu = monitor.cpu_times()
                mem = monitor.memory_info()
                report["cpu_s"] = round(cpu.user + cpu.system, 3)
                report["peak_working_set"] = max(report["peak_working_set"], mem.rss)
                report["peak_private"] = max(report["peak_private"], getattr(mem, "private", 0))
                report["samples"] += 1
            except psutil.NoSuchProcess:
                continue
            if audit.exists():
                # Several thousand bytes of movement may follow a completion
                # marker in one poll. Read every new record, including partial lines.
                current, last = latest(audit, size)
                if current != size:
                    size = current
                    changed = time.monotonic()
                if walking and "|walk_outside|" in last:
                    report["status"] = "out_of_bounds"
                    break
                if walking and "|walk_done|" in last:
                    report["status"] = "walked"
                    break
                if (drill and int(values.get("bw_race", 0))
                        and ("|scenario|race_end|" in last or "|end|" in last)):
                    report["status"] = "approaches"
                    break
                if mode == "koth" and drill and int(values.get("bw_all_hq", 0)):
                    if "|scenario|radio_cycle_end|" in last:
                        report["status"] = "circuit"
                        break
                    if "|scenario|radio_timeout|" in last:
                        report["status"] = "incomplete"
                        break
                if re.search(rf"^{sentinel}\|war\|\d+\|ready\|", last, re.M):
                    report["status"] = "rotated"
                    break
            if time.monotonic() - changed > (55 if size else 95):
                report["status"] = "stalled"
                break
            time.sleep(0.75)
    finally:
        report["wall_s"] = round(time.monotonic() - start, 3)
        if proc and proc.poll() is None:
            try:
                proc.stdin.write(b"quit\n")
                proc.stdin.flush()
                proc.wait(timeout=1)
            except (subprocess.TimeoutExpired, BrokenPipeError, OSError):
                if proc.poll() is None:
                    proc.terminate()
                    # Windows may still be releasing a large fastfile and its
                    # mapped pages after TerminateProcess has returned.
                    proc.wait(timeout=90)
        for suffix in LOGS:
            path = mod / suffix
            if path.exists():
                path.rename(dest / path.name)
        cfg.rename(dest / cfg.name)
        (dest / "run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--maps", nargs="+", required=True)
    parser.add_argument("--modes", nargs="+", default=MODES, choices=VALID)
    parser.add_argument("--bots", type=int, default=12)
    parser.add_argument("--speed", type=int, default=4)
    parser.add_argument("--port", type=int, default=29812)
    parser.add_argument("--scenario", action="store_true", help="Dedicated non-combat objective drill")
    parser.add_argument("--capture-check", action="store_true", help="Verify package scoring for HQ and GTNW")
    parser.add_argument("--all-hq", action="store_true", help="Exercise all stock radio triggers in one HQ drill")
    parser.add_argument("--approach", type=int, nargs=3, metavar=("X", "Y", "Z"),
                        help="Measure the travel time of both teams to a local objective")
    parser.add_argument("--music", action="store_true", help="Record music and text cue lookups on the LAN")
    parser.add_argument("--spawn-check", action="store_true", help="Log spawn exposure and lifetimes on the LAN")
    parser.add_argument("--archive-trim", action="store_true", help="Shorten a test viewer history twice during a replay")
    parser.add_argument("--late-hud", action="store_true", help="Test native cleanup of delayed result elements")
    parser.add_argument("--equipment", type=int, choices=range(1, 34), help="Isolated arsenal probe number")
    parser.add_argument("--walk-crates", action="store_true", help="Require a physical bot approach before Use")
    parser.add_argument("--exercise", default="", help="Comma-separated field rewards in slot order")
    parser.add_argument("--package-chance", type=int, help="Override the package percentage in a combat trial")
    parser.add_argument("--bomb-feint", action="store_true", help="Hold use briefly and release before completing")
    parser.add_argument("--no-drop", action="store_true", help="Skip the scripted loss of the carrier")
    args = parser.parse_args()
    roots = [r.resolve() for r in args.root]
    if len(set(roots)) != len(roots):
        parser.error("Use a separate private copy for every worker")
    if args.capture_check:
        if args.approach or args.all_hq or not set(args.modes) <= {"koth", "gtnw"}:
            parser.error("Use --capture-check with --modes koth and/or gtnw in a separate run")
        args.scenario = True
    if args.all_hq:
        args.scenario = True
        args.modes = ("koth",)
    if args.approach:
        if args.all_hq or len(args.maps) != 1 or len(args.modes) != 1 or args.modes[0] == "dm":
            parser.error("Provide one map and one team mode for an approach test")
        args.scenario = True
    if args.bomb_feint:
        if args.approach or not set(args.modes) <= {"sd", "dd", "sab"}:
            parser.error("Use --bomb-feint with bomb modes only")
        args.scenario = True
    if args.late_hud and args.scenario:
        parser.error("Use --late-hud in a combat game with killcams")
    tasks = [(m, g) for m in args.maps for g in args.modes if args.approach or not args.scenario or g not in ("war", "dm")]
    overrides = scenario_settings(not args.no_drop) if args.scenario else {}
    if args.capture_check:
        overrides.update(capture_settings())
    if args.equipment:
        if args.equipment == 33 and (tasks != [("mp_rust", "war")] or args.bots < 2):
            parser.error("Use --maps mp_rust --modes war and at least two bots for the remote replay trial")
        if args.scenario:
            parser.error("Use --equipment in an independent run")
        if len(args.exercise.split(",")) > args.bots:
            parser.error("More rewards than bot slots")
        try:
            overrides.update(equipment_settings(args.equipment, args.exercise, args.package_chance))
        except ValueError as exc:
            parser.error(str(exc))
        if args.late_hud:
            overrides["bw_arsenal_meter"] = 1
    elif args.exercise or args.package_chance is not None:
        parser.error("--exercise and --package-chance require --equipment")
    if args.all_hq:
        overrides.update(bw_all_hq=1, scr_koth_timelimit=24, scr_koth_scorelimit=0,
                         koth_autodestroytime=105, koth_captureTime=4, koth_destroyTime=4,
                         koth_delaySpawn=1, koth_delayBeforeCapture=1)
    if args.walk_crates:
        if args.equipment != 20 or args.exercise not in ("airdrop", "sentry", "airdrop,sentry"):
            parser.error("--walk-crates requires --equipment 20 and a native delivery exercise")
        overrides["bw_walk_crates"] = 1
    if args.music:
        overrides["bw_music_test"] = 1
    if args.spawn_check:
        overrides["bw_spawn_check"] = 1
    if args.late_hud or args.archive_trim:
        overrides["bw_hud_test"] = 1
    if args.archive_trim:
        overrides["bw_archive_trim"] = 1
    if args.bomb_feint:
        overrides["bw_case_test"] = 1
    if args.approach:
        overrides.update(bw_race=1, **dict(zip(("bw_goal_x", "bw_goal_y", "bw_goal_z"), args.approach)))

    def worker(i: int) -> None:
        for name, mode in tasks[i::len(roots)]:
            data = play(roots[i], args.port + i, name, mode, args.output / name / mode,
                        bots=6 if args.scenario else args.bots, speed=args.speed, overrides=overrides,
                        limit=1600 if args.all_hq else 700)
            print(name, mode, data["status"], flush=True)

    with ThreadPoolExecutor(max_workers=len(roots)) as pool:
        list(pool.map(worker, range(len(roots))))


if __name__ == "__main__":
    main()
