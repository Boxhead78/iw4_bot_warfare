"""Build a Bot Warfare package outside the checkout, without touching an installation."""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re
import zipfile

import arsenal_menu
import arsenal_profiles
import arsenal_preview
import career
import field_maps
import strike_weapons
import strike_notifications
import strike_feed
import radio_bank

ROOT = Path(__file__).resolve().parents[1]
MAIN = "maps/mp/bots/_bot.gsc"
INTERNAL = "maps/mp/bots/_bot_internal.gsc"
SCRIPT = "maps/mp/bots/_bot_script.gsc"
SOURCES = tuple("maps/mp/bots/" + name + ".gsc" for name in (
    "_bot", "_bot_chat", "_bot_internal", "_bot_script", "_bot_utility", "_bw_balance", "_bw_form", "_bw_turnover", "_bw_bonus",
    "_menu", "_wp_editor", "waypoints/_custom_map", "_bw_field", "_bw_armor", "_bw_intel", "_bw_air", "_bw_flight", "_bw_radio", "_bw_remote", "_bw_profiles", "_bw_secondary", "_bw_airburst", "_bw_hand", "_bw_classlink", "_bw_unlocks", "_bw_specialist",
    "_bw_patrol", "_bw_guided", "_bw_operations", "_bw_sound", "_bw_hounds", "_bw_ordnance", "_bw_display", "_bw_paint", "_bw_challenges", "_bw_package", "_bw_sites", "_bw_match", "_bw_roster",
)) + tuple("scripts/mp/" + name + ".gsc" for name in (
    "bots", "bots_adapter_iw4x", "bots_chat", "bots_menu", "bots_wp_editor",
    "bw_port_objectives", "bw_spawn_layout", "bw_spawn_music", "bw_spawn_safety", "final_killcam",
    "bw_arsenal", "bw_strikes",
))
MENU = "ui_mp/scriptmenus/bw_arsenal.menu"
MENU_IWD = "bw_arsenal.iwd"
PROBES = {"observer", "geometry", "objectives", "traverse", "profile", "scenario", "equipment", "hounds"}


def replace_once(data: dict[str, bytes], path: str, marker: bytes, code: bytes) -> None:
    if data[path].count(marker) != 1:
        raise ValueError(f"Expected one instrumentation point in {path}: {marker!r}")
    data[path] = data[path].replace(marker, code)


def instrument(data: dict[str, bytes], probes: set[str]) -> None:
    """Only for an isolated, private LAN server with synthetic bot names."""
    if not probes <= PROBES:
        raise ValueError("Unsupported validation probe")
    for probe in sorted(probes | {"observer"}):
        if f"scripts/mp/bw_{probe}.gsc" in data:
            raise ValueError(f"Probe conflicts with an existing script: {probe}")
        data[f"scripts/mp/bw_{probe}.gsc"] = (
            ROOT / "tools/validation" / (probe + ".gsc")
        ).read_bytes()
    for marker, callback in (
        (b"self thread doFiringThread();", rb"self scripts\mp\bw_observer::shot();"),
        (rb"scripts\mp\final_killcam::record_kill( self,",
         rb"self scripts\mp\bw_observer::deathEvent( eAttacker, sWeapon, sMeansOfDeath );"),
        (b'if ( eAttacker BotAiRateAllowed( "hit", 250 ) )',
         rb"eAttacker scripts\mp\bw_observer::hit( sMeansOfDeath );"),
    ):
        replace_once(data, MAIN, marker, callback + b"\n\t\t\t" + marker)
    if "traverse" in probes or "scenario" in probes:
        # Keep the actual movement code. Remove competing combat and strategy
        # threads exclusively in the deliberately non-combat walk test.
        replace_once(data, INTERNAL, b"self thread target();", b"wait 0.05;")
        replace_once(data, SCRIPT, b"self thread start_bot_threads();", b"wait 0.05;")
    if "traverse" in probes:
        # A focused edge exercise walks to the source normally. Only its
        # explicitly selected second leg bypasses A* route selection.
        marker = b"self.bot.astar = AStarSearch( self.origin, goal, team, pathGreedy, self.bot.route_seed );"
        replace_once(data, INTERNAL, marker,
                     rb"if ( isdefined( self.bw_pair ) && self scripts\mp\bw_traverse::pin( goal, team ) )" +
                     b"\n\t\treturn 0;\n\t" + marker)
        # Record actual directed transitions on both successful walks and
        # failures. Adjacent vertices in a CSV do not establish accessibility.
        for marker, callback in (
            (b"self.bot.towards_goal = goal;", rb"self scripts\mp\bw_traverse::beginStep();"),
            (b"self.bot.nav_failed_pos = pos;", rb"self scripts\mp\bw_traverse::endStep( reason );"),
            (b'self notify( "completed_move_to" );', rb'self scripts\mp\bw_traverse::endStep( "ok" );'),
        ):
            replace_once(data, INTERNAL, marker, callback + b"\n\t" + marker)
    if "profile" in probes:
        marker = b"self.bot.astar = AStarSearch( self.origin, goal, team, pathGreedy, self.bot.route_seed );"
        replace_once(data, INTERNAL, marker, b"bwBegin = getsystemmilliseconds();\n\t" + marker +
                     b"\n\tscripts\\mp\\bw_profile::count( 0, bwBegin );")
        marker = b"self target_loop();"
        replace_once(data, INTERNAL, marker, b"bwBegin = getsystemmilliseconds();\n\t\t" + marker +
                     b"\n\t\tscripts\\mp\\bw_profile::count( 1, bwBegin );")
    # Older scenario baselines lack strike packages. Do not introduce any
    # references to missing GSC functions in their objective-only builds.
    marker = rb"self maps\mp\gametypes\_globallogic::onXPEvent( event );"
    if "scenario" in probes and marker in data.get("scripts/mp/bw_strikes.gsc", b""):
        scenario = "scripts/mp/bw_scenario.gsc"
        data[scenario] += b"\n" + (ROOT / "tools/validation/scenario_credits.gsc").read_bytes()
        start = b'record( "start", attack );'
        replace_once(data, scenario, start,
                     b'if ( getdvarint( "bw_capture_check" ) && ( mode == "koth" || mode == "gtnw" ) )'
                     b'\n\t\tarmCaptureCheck();\n\t' + start)
        replace_once(data, "scripts/mp/bw_strikes.gsc", marker,
                     marker + b'\n\tif ( getdvarint( "bw_capture_check" ) && event == "capture" )\n\t\t' +
                     rb'scripts\mp\bw_scenario::record( "capture_xp", self getentitynumber() );')
    if "equipment" in probes and "maps/mp/bots/_bw_remote.gsc" in data:
        marker = rb"scripts\mp\bw_strikes::record( self, eInflictor, eAttacker, sMeansOfDeath, sWeapon );"
        replace_once(data, MAIN, marker, marker + b"\n\t" +
                     b"if ( isdefined( level.bw_testpilot ) ) self [[ level.bw_testpilot ]]( eInflictor, eAttacker, sWeapon );")
        # Keep test shooters from killing one another before the final
        # timed reload. Combat and the separate armor exercise use damage.
        marker = b"if ( isdefined( self.bw_armor ) )"
        replace_once(data, MAIN, marker,
                     b'if ( self istestclient() && getdvarint( "sv_lanonly" ) && getdvarint( "bw_arsenal_test" ) == 14 )\n'
                     b'\t\treturn;\n\t' + marker)
        # Exercise the player branch with a synthetic client. This option and
        # every input simulation are absent from normal client/server builds.
        marker = b"session.bot = self istestclient() && self is_bot();"
        replace_once(data, "maps/mp/bots/_bw_remote.gsc", marker,
                     marker + b'\n\tif ( getdvarint( "sv_lanonly" ) && getdvarint( "bw_arsenal_test" ) == 5 ) session.bot = false;')
        marker = b'if ( self istestclient() || index < 0 || index >= 15 || !getdvarint( "bw_arsenal" ) )'
        replace_once(data, "scripts/mp/bw_arsenal.gsc", marker,
                     b'if ( self istestclient() && getdvarint( "sv_lanonly" ) && getdvarint( "bw_arsenal_test" ) == 7 )\n'
                     b'\t\treturn "bw.test.slot." + self getentitynumber() + "." + index + "." + part;\n\t' + marker)
        # Exercise the account cache on probe 7. pathFor() still forbids bot
        # files. Older baselines have no separate account menu or record.
        package = "maps/mp/bots/_bw_package.gsc"
        if package in data:
            marker = b"return !self istestclient();"
            replace_once(data, package, marker,
                         b'return !self istestclient() || ( getdvarint( "sv_lanonly" ) && '
                         b'getdvarint( "bw_arsenal_test" ) == 7 );')
        marker = b"player thread watchKits();"
        replace_once(data, "scripts/mp/bw_strikes.gsc", marker,
                     marker + b'\n\t\tif ( player istestclient() && getdvarint( "sv_lanonly" ) && '
                     b'getdvarint( "bw_arsenal_meter" ) ) player thread display();')
        marker = b"self.bw_lastMeter = key;"
        src = "scripts/mp/bw_strikes.gsc"
        if marker in data[src]:
            # Archived comparison build with the earlier HUD meter.
            replace_once(data, src, marker,
                         marker + b"\n\t" + b'if ( isdefined( level.bw_testmeter ) ) self [[ level.bw_testmeter ]]( "meter", title + "|" + '
                         b'state.points + "|" + target + "|" + label );')
        else:
            # Exercise the menu readout in the LAN probe only. Bot clients
            # never create HUD elements and cannot overwrite a player's key.
            marker = b"self updatePrompt();\n\t\twait 0.1;"
            replace_once(data, src, marker,
                         b'if ( self istestclient() && getdvarint( "bw_arsenal_meter" ) ) self nextReward();\n\t\t' + marker)
            marker = b'return title + "   " + state.points + " / " + target + "   " + label;'
            replace_once(data, src, marker,
                         b'if ( isdefined( level.bw_testmeter ) && state.points )\n\t{\n'
                         b'\t\tline = title + "|" + state.points + "|" + target + "|" + label;\n'
                         b'\t\tif ( !isdefined( self.bw_measurement ) || self.bw_measurement != line )\n'
                         b'\t\t\tself [[ level.bw_testmeter ]]( "meter", line );\n'
                         b'\t\tself.bw_measurement = line;\n\t}\n\t' + marker)


def build(output: Path, base: Path | None = None, adapters: Path | None = None,
          probes: tuple[str, ...] = (), baseline: bool = False) -> str:
    if output.exists() or output.resolve().is_relative_to(ROOT):
        raise ValueError("Use a new staging file outside the repository")
    if baseline and (not base or not probes):
        raise ValueError("Baseline mode requires an existing package and test probes")
    data: dict[str, bytes] = {}
    if base:
        with zipfile.ZipFile(base) as archive:
            for info in archive.infolist():
                key = info.filename
                if info.is_dir():
                    continue
                if (key in data or ".." in Path(key).parts or key.startswith(("/", "\\"))
                        or ":" in key or "\\" in key):
                    raise ValueError(f"Invalid or duplicate package entry {key!r}")
                if "bw_dispatch" in key.lower().split("/") or key.lower() == "scripts/mp/bw_radio_probe.gsc":
                    raise ValueError("Private radio assets and diagnostics must stay out of the game archive")
                if any(key == f"scripts/mp/bw_{name}.gsc" for name in PROBES):
                    raise ValueError("Refusing to use a test package as a production base")
                # Retain unrelated local files, including optional local scripts.
                data[key] = archive.read(info)
    if not baseline:
        for name in SOURCES:
            data[name] = (ROOT / name).read_bytes()
        data[radio_bank.TABLE] = radio_bank.timing()
        data[radio_bank.NATIVE_TABLE] = radio_bank.native_timing()
    if adapters:
        for path in sorted((adapters / "maps/mp").glob("*.ents")):
            if not re.fullmatch(r"mp_[a-z0-9_]+\.d3dbsp\.ents", path.name) or path.is_symlink():
                raise ValueError(f"Invalid local adapter {path.name}")
            data["maps/mp/" + path.name] = path.read_bytes()
    if probes:
        instrument(data, set(probes))

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(data):
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data[name], compresslevel=6)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() or any(archive.read(k) != v for k, v in data.items()):
            raise ValueError("Package verification failed")
    return sha256(output.read_bytes()).hexdigest()


def build_menu(output: Path, unlock_table: bytes, *, base_maps: bytes | None = None,
               splashes: bytes | None = None, damage: bytes | None = None,
               previews: arsenal_preview.Source | None = None, compact=False, extended=False, recordings=False,
               classic=False, handling_game: Path | None = None,
               events=False, sound_plan: Path | None = None) -> str:
    """Shared UI, originally authored weapons and local career settings."""
    if output.name != MENU_IWD or output.exists() or output.resolve().is_relative_to(ROOT):
        raise ValueError(f"Use a new {MENU_IWD} outside the repository")
    data = {MENU: (ROOT / MENU).read_bytes().replace(b"\r\n", b"\n")}
    data.update(arsenal_menu.files())
    data[arsenal_menu.FRONT] = arsenal_preview.menu(data[arsenal_menu.FRONT], previews)
    data[arsenal_profiles.PAIR_TABLE] = arsenal_profiles.pairing_table(extended=extended)
    data.update(arsenal_profiles.weapon_files(compact=compact, extended=extended, recordings=recordings,
                                              classic=classic, handling_game=handling_game,
                                       events=events, sound_plan=sound_plan))
    data.update(strike_weapons.files(compact=compact, recordings=recordings))
    data.update(career.files(unlock_table))
    data[MENU] = arsenal_preview.layers(data[MENU], previews)
    data[arsenal_menu.MATCH] = arsenal_preview.match(
        data[arsenal_menu.MATCH], previews, arsenal_menu.pause_buttons(), arsenal_menu.pause_visible())
    data.update(arsenal_preview.files(previews))
    data.update(field_maps.files(base_maps, compact=compact, recordings=recordings))
    data.update(strike_notifications.files(splashes, recordings=recordings))
    data.update(strike_feed.files(damage))
    output.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(output, "x") as archive:
        for key in sorted(data):
            archive.writestr(zipfile.ZipInfo(key), data[key], compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        if archive.namelist() != sorted(data) or any(archive.read(k) != v for k, v in data.items()):
            raise ValueError("Menu verification failed")
    return sha256(output.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base", type=Path, help="Local clean play package to update")
    parser.add_argument("--adapters", type=Path, help="Local output directory from port_adapters.py")
    parser.add_argument("--probe", action="append", choices=sorted(PROBES), default=[])
    parser.add_argument("--baseline", action="store_true", help="Measure the original package")
    parser.add_argument("--menu", action="store_true", help="Build the shared arsenal menu and raw profiles")
    parser.add_argument("--iw4x", type=Path, help="Local IW4x root providing the original unlock settings")
    args = parser.parse_args()
    if args.menu != bool(args.iw4x):
        parser.error("--menu and --iw4x <game directory> must be used together")
    if args.menu:
        if args.probe or args.baseline or args.base or args.adapters:
            parser.error("--menu does not accept a game archive, adapters or probes")
        print("Menu package", build_menu(args.output, career.local(args.iw4x),
                                         splashes=strike_notifications.local(args.iw4x),
                                         damage=strike_feed.local(args.iw4x),
                                         previews=arsenal_preview.local(args.iw4x)))
        return
    digest = build(args.output, args.base, args.adapters, tuple(args.probe), args.baseline)
    print("Private validation package" if args.probe else "Play package", digest)


if __name__ == "__main__":
    main()
