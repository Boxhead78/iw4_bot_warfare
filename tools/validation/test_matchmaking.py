"""Loading scene encoding and intermission contract for the two local IW4x copies."""

import binascii
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import zlib

import briefings
import build
import match_menu


class CameraFiles(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name).resolve()
        self.source = self.directory / "fixture.ppm"
        self.data = bytes(range(256)) * (430 * 180 * 3 // 256 + 1)
        self.data = self.data[:430 * 180 * 3]
        self.head = b"P6\n430\n180\n255\n"
        self.source.write_bytes(self.head + self.data)

    def test_release_has_a_distinct_camera_pair_for_each_map(self):
        maps = briefings.catalog()
        self.assertEqual(len(maps), 85)
        files = briefings.files()
        self.assertEqual(len(files), 2 * len(maps))
        self.assertEqual(len(set(files.values())), len(files))
        for key in maps:
            for leaf in ("", "wide/"):
                self.assertIn(f"userraw/briefings/{leaf}{key}.bwi", files)

    def test_both_lenses_decode_the_full_original_raster(self):
        for wide, aspect in ((False, None), (True, (32, 9))):
            folder = self.directory / ("wide" if wide else "standard")
            folder.mkdir()
            digest = briefings.package(self.source, folder, "mp_example", aspect)
            p = folder / "mp_example.bwi"
            self.assertEqual(briefings.inspect(p, wide), digest)
            raw = p.read_bytes()
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())
            magic, w, h, num, den, length, crc = briefings.HEADER.unpack_from(raw)
            self.assertEqual(magic, b"IW4SHOT1")
            self.assertEqual((w, h), (430, 180))
            self.assertEqual((num, den), aspect or (w, h))
            self.assertEqual(length, len(raw) - 32)
            self.assertEqual(crc, binascii.crc32(self.data))
            self.assertEqual(zlib.decompress(raw[32:]), self.data)
            with self.assertRaises(FileExistsError):
                briefings.package(self.source, folder, "mp_example", aspect)
            with self.assertRaises(ValueError):
                briefings.inspect(p, not wide)
            for damaged in (raw[:19], raw[:-1], raw + b"x", raw[:28] + bytes(4) + raw[32:]):
                p.write_bytes(damaged)
                with self.assertRaises(ValueError):
                    briefings.inspect(p, wide)

    def test_rejects_bad_rasters_and_indirect_paths(self):
        for name in ("", "mp_", "mp_../outside", "mp_A", "mp_x.bwi", "mp_" + 38 * "a"):
            with self.assertRaises(ValueError):
                briefings.package(self.source, self.directory, name)
        for aspect in ((0, 0), (1, 0), (8, 1), (12, 45)):
            with self.assertRaises(ValueError):
                briefings.encode(self.source, aspect)
        for data in (b"", self.head + self.data[1:], self.head + self.data + b"!",
                     b"P6\n99760 48716\n255\n", b"P6\n3440 1440\n65535\n"):
            self.source.write_bytes(data)
            with self.assertRaises(ValueError):
                briefings.encode(self.source)

    def test_requires_exactly_two_lenses_for_every_rotation_map(self):
        self.assertEqual(len(briefings.catalog()), 85)
        manifest = self.directory / "test.json"
        with patch.object(briefings, "catalog", return_value=("mp_example",)):
            pair = ["2" * 64, "3" * 64]
            for obj in ({}, {"mp_other": pair}, {"mp_example": pair * 2},
                        {"mp_example": pair[1:] * 2}, {"mp_example": ["abc", pair[1]]}):
                manifest.write_text(json.dumps(obj))
                with self.assertRaises(ValueError):
                    briefings.pins(manifest)
            manifest.write_text(json.dumps({"mp_example": pair}))
            self.assertEqual(briefings.pins(manifest), {
                "userraw/briefings/mp_example.bwi": pair[0],
                "userraw/briefings/wide/mp_example.bwi": pair[1]})


class Intermission(unittest.TestCase):
    def test_intermission_mix_only_owns_a_free_layer_during_the_board(self):
        src = (briefings.ROOT / "tools/matchroom.inc").read_text(encoding="ascii")
        mixer = src.split("void roomSound(bool live)", 1)[1].split("void frame()", 1)[0]
        self.assertIn("roomSound(live);", src)
        self.assertIn("count > 64", mixer)
        self.assertIn("mix.entchaninfo[i].is3d ? 0.f : base", mixer)
        self.assertIn("owned == count && group.active", mixer)
        self.assertIn("group.channelvol[i].goalvolume == levels[i]", mixer)
        self.assertLess(mixer.index("if (group.active)"), mixer.index("using SetVolumes"))
        self.assertLess(mixer.index("if (!live)"), mixer.index("if (ours)"))
        self.assertLess(mixer.index("if (ours)"), mixer.index("using ClearVolumes"))
        for key in ("snd_enable", "snd_volume", "Dvar_Set", "BWROOMVOL", "BWAUDIOBUS"):
            self.assertNotIn(key, mixer)

    def test_real_roster_slots_ballot_and_existing_editors(self):
        body = match_menu.build()
        self.assertEqual(set(re.findall(r'dvarstring\("bwl_name(\d+)"\)', body)), set(map(str, range(18))))
        self.assertEqual(re.findall(r'exec "([^"]+)"', body), [f"cmd bwballot {i}" for i in range(3)])
        for action in ('open "bw_class_editor";', 'open "bw_loadouts";', 'open "popup_leavegame";'):
            self.assertIn(action, body)
        for i in range(3):
            self.assertIn(f'setDvar "bwl_request" {i}; exec "cmd bwballot {i}";', body)
        self.assertEqual(body.count('setDvar "bwl_request" -1;'), 2)
        # Only the three wallpaper layers may remain when the child editor
        # hides its parent. Keep its menu in the stack for normal Back.
        items = [line for line in body.splitlines() if line.startswith("itemDef ")]
        self.assertTrue(all(match_menu.BOARD in row for row in items[3:]))
        self.assertFalse(any(match_menu.BOARD in row for row in items[:3]))
        self.assertEqual(body.count(match_menu.ENTER), 2)
        self.assertIn(match_menu.NOTICE, body)
        self.assertIn("bwl_photo_next", body)
        self.assertIn("bwl_locked", body)
        self.assertIn('dvarstring("bwl_gamenext") != ""', match_menu.READY)
        self.assertIn("!" + match_menu.READY, match_menu.OPEN)
        self.assertIn(match_menu.READY, match_menu.KNOWN)
        self.assertNotIn("bwTestUI", body)
        self.assertIn("maps/mp/bots/_bw_match.gsc", build.SOURCES)

    def test_the_server_selects_the_map_only_after_a_complete_game(self):
        path = briefings.ROOT / "maps/mp/bots/_bw_match.gsc"
        body = path.read_text(encoding="ascii")
        self.assertIn('setdvar( "bots_matchmaking", 1 )', body)
        self.assertIn('setdvar( "bots_lobby_seconds", 60 )', body)
        self.assertIn('level waittill( "spawning_intermission" )', body)
        self.assertIn("!level.gameEnded || !level.intermission", body)
        self.assertIn('getdvar( "sv_maprotation" ) != room.source', body)
        self.assertIn('self.sessionstate != "intermission"', body)
        self.assertIn("gettime() >= room.cutoff", body)
        self.assertIn("n >= room.list.size", body)
        self.assertIn("randomint( room.list.size - 2 )", body)
        self.assertIn('self istestclient() && isdefined( self.bwl_id )', body)
        self.assertIn("player resumeRound();", body)
        resume = body.split("\nresumeRound()\n", 1)[1].split("\n}\n", 1)[0]
        self.assertIn('self.bwl_id = self.pers["bots"]["matchSeat"];', resume)
        self.assertIn('self.bwl_age = self.pers["bots"]["matchStay"];', resume)
        self.assertIn('self.bwl_style = self.pers["bots"]["personality"];', resume)
        self.assertNotIn("reserve(", resume)
        self.assertNotIn("setplayerdata", resume)
        self.assertNotIn("mmLog", body)
        self.assertIn('poolSchedule( getdvar( "bwl_plan" ) )', body)
        self.assertIn('setdvar( "bwl_pick", choice.name + " " + choice.mode + " " + choice.kind )', body)
        self.assertNotIn("config.size > 1000", body)
        self.assertNotIn("words.size > 160", body)
        self.assertIn("room.lastFill = room.lock - 3;", body)
        self.assertIn("elapsed + 2 <= room.lastFill", body)
        self.assertIn("gettime() > room.cutoff - 3000", body)
        self.assertIn("room.openings = [];", body.split("if ( tick == room.lock )", 1)[1])
        self.assertIn('level endon( "exitLevel_called" )', body.split("presence( room, arriving )", 1)[1])
        self.assertIn('self waittill( "disconnect" );', body)
        self.assertIn("if ( isdefined( self.bwl_seen ) ) return;", body)
        self.assertIn("if ( arriving && room.active )", body)
        self.assertIn("room.admitted[slot] = true;", body)
        self.assertIn("room.admitted[slot] = undefined;", body)
        self.assertIn('listener setclientdvar( "bwl_slots", seats );', body)
        self.assertIn('"bwl_slots", admittedSlots( room )', body)
        self.assertIn('"bwl_locationnext", "", "bwl_gamenext", ""', body)
        self.assertNotIn('waittill( "connecting", player )', body)
        for cue in ("mp_player_join", "mp_player_leave"):
            self.assertEqual(body.count(f'"{cue}"'), 1)
        self.assertIn("ambientstop( 0.4 );", body)
        self.assertIn("self thread quietView( room );", body)
        self.assertNotIn("snd_volume", body)
        self.assertNotIn("bw_lab_", body)

    def test_larger_winner_fills_before_the_five_second_team_freeze(self):
        scripts = briefings.ROOT / "maps/mp/bots"
        body = (scripts / "_bw_match.gsc").read_text(encoding="ascii")
        roster = (scripts / "_bw_roster.gsc").read_text(encoding="ascii")
        clock = body.split("\nintermission( room, duration )\n", 1)[1]
        self.assertIn("room.lock = duration - 5;", clock)
        self.assertIn("room.lastFill = room.lock - 3;", clock)
        self.assertLess(clock.index("room.ballotEnd = ballotEnd( room )"), clock.index("::prepare( room )"))
        self.assertLess(clock.index("tick == room.ballotEnd"), clock.index("selectMap( room )"))
        self.assertLess(clock.index("selectMap( room )"), clock.index("tick == room.lock"))
        self.assertLess(clock.index("::plan( room )"), clock.index("storeMembers( room )"))
        window = body.split("\nballotEnd( room )\n", 1)[1].split("\n}\n", 1)[0]
        self.assertIn("foreach ( entry in room.list )", window)
        self.assertIn("if ( largest <= room.present ) return room.lock;", window)
        fill = body.split("\nfill( room, elapsed )\n", 1)[1].split("\n}\n", 1)[0]
        for rule in ("elapsed > room.lastFill", "gettime() > room.cutoff - 3000",
                     "bots_manage_fill_watchplayers", "sv_maxclients", "::target( room.winner,"):
            self.assertLess(fill.index(rule), fill.index("::add_bot()"))
        self.assertIn("room.remaining <= 5", roster)
        self.assertIn('getGoodMapAmount( map.name, map.mode != "dm" )', roster)

    def test_balancer_does_not_move_a_partially_connected_lineup(self):
        scripts = briefings.ROOT / "maps/mp/bots"
        roster = (scripts / "_bw_roster.gsc").read_text(encoding="ascii")
        bots = (scripts / "_bot.gsc").read_text(encoding="latin1")
        balance = bots.split("\nteamBots_loop()\n", 1)[1].split("\n}\n", 1)[0]
        self.assertLess(balance.index("::formingTeams()"), balance.index("abs( axis - allies )"))
        gate = roster.split("\nformingTeams()\n", 1)[1].split("\n}\n", 1)[0]
        for rule in ("pendingSeats()", "room.assignUntil", "room.head < room.members.size",
                     "istestclient()", 'p.team != "allies"', 'p.team != "axis"'):
            self.assertIn(rule, gate)
        order = roster.split("\norderSeats( room )\n", 1)[1].split("\n}\n", 1)[0]
        self.assertIn('p.bwl_result.side == "a"', order)
        self.assertIn("room.travelling[seat] = a[i]", order)
        self.assertIn("room.travelling[seat] = b[j]", order)

    def test_transition_wait_only_follows_humans_to_the_winning_destination(self):
        gsc = (briefings.ROOT / "maps/mp/bots/_bw_match.gsc").read_text(encoding="ascii")
        tickets = gsc.split("\nprepareTravelers()\n", 1)[1].split("\n}\n", 1)[0]
        self.assertLess(tickets.index('setdvar( "bwl_travelers", 0 )'), tickets.index("destination !="))
        self.assertLess(tickets.index("destination !="), tickets.index("replacefunc("))
        self.assertIn("::matchStartTimerPC, ::waitForTravelers", tickets)
        gate = gsc.split("\nwaitForTravelers()\n", 1)[1].split("\n}\n", 1)[0]
        self.assertIn("!player istestclient()", gate)
        self.assertIn('player.sessionstate == "playing" && isalive( player )', gate)
        self.assertIn("seconds = max( level.prematchPeriod, 90 )", gate)
        self.assertIn("ready >= level.bw_travelers", gate)
        self.assertIn("gettime() < deadline", gate)
        self.assertIn('::matchStartTimer( "match_starting_in", countdown )', gate)

    def test_stock_titles_also_resolve_on_a_user_map(self):
        runtime = (briefings.ROOT / "tools/matchroom.inc").read_text(encoding="ascii")
        self.assertIn('FileSystem::File stock("mp/basemaps.arena")', runtime)
        self.assertIn("if (declared == map) return name;", runtime)
        self.assertIn("translatedTitle(arenaName(rows, map))", runtime)
        self.assertIn('{"mp_complex", "Bailout"}', runtime)
        self.assertNotIn("return map;", runtime.split("std::string title(", 1)[1].split("\n    }", 1)[0])

    def test_native_intermission_input_and_clock(self):
        menu = match_menu.build()
        self.assertEqual(menu.count('soundLoop "music_mainmenu_mp"'), 1)
        self.assertIn('dvarstring("bwl_timer")', menu)
        self.assertIn('dvarstring("bwl_timer")', match_menu.NEXT)
        runtime = (briefings.ROOT / "tools/matchroom.inc").read_text(encoding="ascii")
        self.assertIn("Game::UIMENU_SCRIPT_POPUP", runtime)
        self.assertIn("Game::KEYCATCH_CONSOLE | Game::KEYCATCH_CHAT", runtime)
        self.assertIn("ui->isCursorVisible = 1;", runtime)
        self.assertIn('read("bwl_slots")', runtime)
        self.assertIn("admitted[i] != '1'", runtime)
        self.assertIn("seats == admitted", runtime)
        self.assertIn('!titles.contains("next") && !read("bwl_mapnext").empty()', runtime)
        self.assertIn("wasOpen && live && !newResult", runtime)
        self.assertIn("seatsBySlot = {};", runtime)
        self.assertIn("admitted.size() != 18", runtime)
        self.assertIn("Maps::GetArenaPath(map)", runtime)
        self.assertIn("std::quoted(value)", runtime)
        self.assertNotIn("bwTestUI", runtime)
