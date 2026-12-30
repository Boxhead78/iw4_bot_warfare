"""Contract of the optional anti-air display. Rendering needs a live fixture."""

from pathlib import Path
import re
import unittest


BOTS = Path(__file__).resolve().parents[2] / "maps/mp/bots"


class LauncherDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        secondary = (BOTS / "_bw_secondary.gsc").read_text(encoding="ascii")
        cls.profile = (BOTS / "_bw_profiles.gsc").read_text(encoding="ascii")
        cls.watch, cls.display = secondary.split("\nlockStroke(", 1)

    def test_only_humans_with_active_fhj_receive_it(self):
        self.assertRegex(self.profile, r'if \( level\.bw_sideKeys\.size && !self istestclient\(\) \)\s+'
                                       r'self thread maps\\mp\\bots\\_bw_secondary::shootdowns\(\);')
        self.assertIn('if ( known( "fhj18" ) && level.bw_side["fhj18"].active )', self.watch)
        self.assertIn('level thread lockDisplay( self, level.bw_side["fhj18"].weapon );', self.watch)
        self.assertEqual(self.watch.count("thread lockDisplay("), 1)
        self.assertIn("player getcurrentweapon() != launcher", self.display)

    def test_does_not_acquire_an_aircraft_or_change_lock_data(self):
        for operation in ("bullettrace", "lockstart", "lockfinalize", "weaponlock",
                          "setplayerangles", "radiusdamage", ".origin", ".team"):
            self.assertNotIn(operation, self.display.lower())
        self.assertNotRegex(self.display, r"player\.\w+\s*=(?!=)")
        self.assertIn("isdefined( player.stingerTarget ) && isdefined( player.stingerStage )", self.display)
        self.assertIn("player.stingerStage == 1 || player.stingerStage == 2", self.display)

    def test_inactive_view_releases_every_stroke(self):
        for guard in ("!level.gameEnded", "!isalive( player )", 'player.sessionstate != "playing"',
                      "player playerads() < .95", "player getweaponammoclip( launcher ) < 1",
                      "player.laststand", "player.infinalstand"):
            self.assertIn(guard, self.display)
        self.assertIn("bar.hidewheninmenu = true;", self.display)
        self.assertIn("bar.archived = false;", self.display)
        cleanup = self.display.split("if ( isdefined( bars ) )", 1)[1]
        self.assertLess(cleanup.index("item destroy();"), cleanup.index("if ( !active )"))
        self.assertLess(cleanup.index("bars = undefined;"), cleanup.index("if ( !active )"))
        self.assertIn('bar setshader( "white", width, height );', self.display)
        self.assertNotIn("precacheshader", self.display)

    def test_locked_frame_is_distinct_without_colour_and_keeps_centre_clear(self):
        values = {}
        for axis in ("rx", "ry"):
            base, step = map(int, re.search(rf"{axis} = (\d+) - (\d+) \* stage;", self.display).groups())
            values[axis] = [base - stage * step for stage in range(3)]
            self.assertGreater(values[axis][0], values[axis][1])
            self.assertGreater(values[axis][1], values[axis][2])
        self.assertGreaterEqual(min(values["rx"]) - 8, 8)
        self.assertGreaterEqual(min(values["ry"]) - 6, 6)
        base, step = map(float, re.search(r"wide\.alpha = ([.0-9]+) \+ ([.0-9]+) \* stage;", self.display).groups())
        self.assertGreaterEqual(base, .8)
        self.assertLessEqual(base + 2 * step, 1.0)
