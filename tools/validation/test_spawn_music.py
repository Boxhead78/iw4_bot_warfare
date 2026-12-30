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

    def test_result_music_is_owned_by_the_final_match_result_only(self):
        for token in ("roundScore", '"round_win"', '"game_win"', '"victory_"', '"defeat_"'):
            self.assertNotIn(token, self.source)
        self.assertEqual(self.source.count("playlocalsound("), 1)

    def test_round_delay_cannot_leak_into_the_next_life(self):
        for event in ("disconnect", "death", "joined_spectators", "round_switch", "game_ended"):
            self.assertIn(f'endon( "{event}" );', self.cue)
        self.assertIn("connectedAt + 550 - gettime()", self.cue)
        self.assertIn("if ( delay > 0 )", self.cue)
        self.assertLess(self.cue.index("wait ("), self.cue.index('self.team != team'))
