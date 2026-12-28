"""Protect the native first-spawn sound contract across round restarts."""
from pathlib import Path
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build


class SpawnMusic(unittest.TestCase):
    def setUp(self):
        path = "scripts/mp/bw_spawn_music.gsc"
        self.assertIn(path, build.SOURCES)
        self.source = (TOOLS.parent / path).read_text(encoding="ascii")
        self.owner, self.cue = self.source.split("\nstartCue( connectedAt, team )\n")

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
        self.assertEqual(self.source.count("playlocalsound("), 1)
        self.assertNotIn("setclientdvar", self.source.lower())

    def test_round_delay_cannot_leak_into_the_next_life(self):
        for event in ("disconnect", "death", "joined_spectators", "round_switch", "game_ended"):
            self.assertIn(f'endon( "{event}" );', self.cue)
        self.assertIn("connectedAt + 500 - gettime()", self.cue)
        self.assertIn("if ( delay > 0 )", self.cue)
        for condition in ('self.sessionstate != "playing"', "!isalive( self )", "self.team != team"):
            self.assertLess(self.cue.index("wait ("), self.cue.index(condition))
            self.assertLess(self.cue.index(condition), self.cue.index("playlocalsound("))

    def test_preserve_mode_and_role_announcements_without_waiting_for_audio(self):
        self.assertNotIn("leaderDialogOnPlayer", self.cue)
        self.assertLess(self.owner.index('leaderDialogOnPlayer( "gametype"'), self.owner.index("gameFlagWait"))
        self.assertIn('gameFlagWait( "prematch_done" )', self.owner)
        self.assertIn('self.team == game["attackers"]', self.owner)
        for name in ("offense_obj", "defense_obj", "introboost"):
            self.assertIn('"' + name + '"', self.owner)
