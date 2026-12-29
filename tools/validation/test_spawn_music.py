"""Protect the native first-spawn sound contract across round restarts."""

import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build


class SpawnMusic(unittest.TestCase):
    def setUp(self):
        path = "scripts/mp/bw_spawn_music.gsc"
        self.assertIn(path, build.SOURCES)
        self.source = (TOOLS.parent / path).read_text(encoding="ascii")
        spawn, self.result = self.source.split("\nroundScore()\n")
        self.owner, self.cue = spawn.split("\nstartCue( connectedAt, team )\n")

    def test_only_the_first_playable_life_requests_the_native_track(self):
        self.assertEqual(self.source.count("replacefunc("), 1)
        self.assertIn(r"_music_and_dialog::onPlayerSpawned", self.source)
        self.assertIn("self istestclient()", self.owner)
        self.assertEqual(self.owner.count('self waittill( "spawned_player" );'), 1)
        self.assertNotIn("for (", self.owner)
        self.assertIn("!isdefined( level.playedStartingMusic )", self.owner)
        self.assertIn("level.playedStartingMusic = true", self.owner)
        self.assertIn("self thread startCue( connectedAt, self.team )", self.owner)
        self.assertIn('game["music"]["spawn_" + team]', self.cue)
        self.assertEqual(self.cue.count("playlocalsound("), 1)
        self.assertNotIn("setclientdvar", self.source.lower())

    def test_wait_for_a_playable_team_and_accept_an_already_visible_spawn(self):
        before, predicate = self.owner.split("\nplayableLife()\n")
        self.assertIn('while ( !self playableLife() )\n\t\tself waittill( "spawned_player" );', before)
        self.assertLess(before.index("connectedAt = gettime()"), before.index("while ("))
        self.assertLess(before.index("while ("), before.index("self thread startCue("))
        for requirement in (
            "isdefined( self.team )",
            'self.team == "axis" || self.team == "allies"',
            'self.sessionstate == "playing"',
            "isalive( self )",
        ):
            self.assertIn(requirement, predicate)
        self.assertNotIn("wait", predicate)
        self.assertNotIn("while", self.cue)

    def test_intermediate_round_uses_faction_music_once_and_preserves_the_native_match_result(self):
        self.assertEqual(self.owner.count("level thread roundScore();"), 1)
        self.assertIn('level endon( "game_win" )', self.result)
        self.assertIn('level waittill( "round_win", winner )', self.result)
        self.assertNotIn('waittill( "game_ended"', self.result)
        self.assertIn("isdefined( level.nukeDetonated )", self.result)
        self.assertIn('team = player.pers["team"]', self.result)
        self.assertIn('team != "allies" && team != "axis"', self.result)
        self.assertIn("team == winner", self.result)
        self.assertIn("player == winner", self.result)
        self.assertIn('key = "victory_"', self.result)
        self.assertIn('key = "defeat_"', self.result)
        self.assertIn('game["music"][key + team]', self.result)
        self.assertEqual(self.result.count("player playlocalsound("), 1)
        self.assertNotIn("leaderDialog", self.result)
        self.assertNotIn("isalive", self.result)

    def test_round_delay_cannot_leak_into_the_next_life(self):
        for event in ("disconnect", "death", "joined_spectators", "round_switch", "game_ended"):
            self.assertIn(f'endon( "{event}" );', self.cue)
        self.assertIn("connectedAt + 1200 - gettime()", self.cue)
        self.assertIn("if ( delay > 0 )", self.cue)
        for condition in ('self.sessionstate != "playing"', "!isalive( self )", "self.team != team"):
            self.assertLess(self.cue.index("wait ("), self.cue.index(condition))
            self.assertLess(self.cue.index(condition), self.cue.index("playlocalsound("))

    def test_preserve_mode_and_role_announcements_without_waiting_for_audio(self):
        self.assertNotIn("leaderDialogOnPlayer", self.cue)
        self.assertLess(
            self.owner.index('leaderDialogOnPlayer( "gametype"'), self.owner.index("gameFlagWait")
        )
        self.assertIn('gameFlagWait( "prematch_done" )', self.owner)
        self.assertIn('self.team == game["attackers"]', self.owner)
        for name in ("offense_obj", "defense_obj", "introboost"):
            self.assertIn('"' + name + '"', self.owner)
