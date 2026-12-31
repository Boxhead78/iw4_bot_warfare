"""Shipping contracts. The optional balance.gsc runs the logic in IW4x."""

from collections import Counter
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build
import classic_rules
import classic_scripts


def source(stem):
    return (ROOT / "maps/mp/bots" / (stem + ".gsc")).read_text("ascii")


def function(text, name):
    return re.search(rf"(?ms)^{name}\([^\n]*\n\{{\n(.*?)^\}}", text)[1]


class SkillMix(unittest.TestCase):
    def test_supplement_and_staging(self):
        cfg = (ROOT / "server/bw_settings.cfg").read_text("utf8")
        for key, value in [("skill_balance", 1), ("midmatch_turnover", 1),
                           ("exception_chance", 5), ("streak_bonus", 1)]:
            self.assertEqual(re.findall(rf'(?m)^set bots_{key} "(\d+)"', cfg), [str(value)])
        for name in ("balance", "turnover", "form", "bonus"):
            self.assertIn(f"maps/mp/bots/_bw_{name}.gsc", build.SOURCES)
        self.assertNotIn("scripts/mp/bw_check_balance.gsc", build.SOURCES)

    def test_every_regular_roll_and_no_roster_input(self):
        code = function(source("_bw_balance"), "ordinary")
        cuts = [(int(stop), int(slot)) for stop, slot in
                re.findall(r"if \( roll < (\d+) \) return (\d+);", code)]
        cuts.append((100, int(re.search(r"(?m)^\s*return (\d+);", code)[1])))
        counts = Counter(next(slot for stop, slot in cuts if i < stop) for i in range(100))
        self.assertEqual(counts, dict(enumerate((4, 7, 7, 25, 29, 21, 7), 1)))
        self.assertNotRegex(code, r"level\.|game\[|getdvar|players|randomint")

    def test_round_and_lobby_keep_the_exception_decision(self):
        profile = source("_bw_balance")
        lobby = source("_bw_match")
        self.assertIn('if ( !isdefined( game["bw_roster"] ) )', function(profile, "init"))
        self.assertIn("room.nextPlan = drawPlan();", function(profile, "prepare"))
        self.assertIn("!plan.issued && present < 2", function(profile, "specialAvailable"))
        self.assertIn("plan.issued = true;", function(profile, "assign"))
        self.assertIn("int( room.nextPlan.issued )", function(lobby, "storeMembers"))
        self.assertIn("room.balancePlan.issued = int( rolls[1] )", function(lobby, "loadMembers"))
        self.assertIn("room.head", function(profile, "exceptionCount"))
        self.assertNotIn("drawPlan()", function(profile, "assign"))

    def test_turnover_counts_confirmed_players(self):
        changes = source("_bw_turnover")
        self.assertEqual(changes.count("f.changes++"), 1)
        confirm = function(changes, "confirm")
        for check in ('self.sessionstate != "playing"', 'self.team != seat.team',
                      '::band() != seat.band'):
            self.assertLess(confirm.index(check), confirm.index("f.changes++"))
        self.assertIn("randomintrange( 30, 61 )", confirm)
        self.assertIn("f.changes < 5", function(changes, "ready"))
        self.assertNotRegex(function(changes, "strength"), r"rating|kills|deaths|score")
        request = function(changes, "requestFor")
        self.assertIn("player istestclient()", request)
        self.assertEqual(re.findall(r'::number\( "(\w+)" \)', request), ["kills", "deaths"])
        self.assertNotRegex(request, r"\bdirect\b|objective|otherPoints|rating|score")
        self.assertIn('gameflag( "prematch_done" )', function(changes, "betweenRounds"))

    def test_round_timing_and_demolition(self):
        changes = source("_bw_turnover")
        self.assertIn('level.gametype != "dd" && self isBombCarrier()',
                      function(changes, "canLeave"))
        self.assertIn("self isPlanting()", function(changes, "canLeave"))
        self.assertIn("self isDefusing()", function(changes, "canLeave"))
        self.assertIn("::prepareRound()", function(source("_bw_match"), "prepareTravelers"))
        self.assertIn("f.review == f.round", function(changes, "prepareRound"))
        self.assertIn("::matchStartTimerSkip", function(changes, "prepareRound"))
        self.assertIn('level waittill( "game_ended" )', function(changes, "reviewLosses"))
        interval = function(changes, "betweenRounds")
        self.assertIn('player.pers["bw_outRound"] != game["bw_form"].round - 1', interval)
        self.assertLess(interval.index('player openSeat( true )'), interval.index("::matchStartTimer("))
        self.assertRegex(function(changes, "afterDeath"),
                         r'(?s)if \( roundsOnly\(\) \).*?bw_outRound.*?return;.*?leaveAfterDeath\(\)')

    def test_early_native_reward_and_life_reset(self):
        full = (ROOT / "scripts/mp/bw_strikes.gsc").read_text("ascii")
        classic = classic_scripts.rewards(full)
        score = function(classic, "score")
        resource = source("_bw_bonus")
        attempt = function(resource, "attempt")
        eligible = set(re.findall(r'id == "(\w+)"', function(resource, "minimum")))
        self.assertEqual(eligible, {"predator", "precision", "harrier", "heli", "pave",
                                    "bomber", "chopper", "ac130", "emp"})
        self.assertLess(eligible, set(classic_rules.KILLS))
        self.assertIn('reason == "direct" && self istestclient()', score)
        self.assertIn("state.early != id", score)
        self.assertLess(score.index("self reward("), score.index("_bw_bonus::attempt"))
        self.assertNotIn("_bw_bonus::attempt", full)
        for key in ("tried", "early"):
            self.assertIn(f"state.{key} = undefined;", function(classic, "resetLife"))
        for gate in ("!self istestclient()", "foreach ( id in self.bw_live.ids )",
                     "::available( id )", "::unlocked( id )", "def.cost <= value",
                     "state.tried[id] = true;"):
            self.assertLess(attempt.index(gate), attempt.index("::tryGiveKillstreak("))
        self.assertLess(attempt.index("item.streakName != def.native"), attempt.index("f.gifts++"))
        self.assertNotRegex(resource, r'(?i)setplayerdata|addscore|pers\["(?:kills|score|deaths)"\]')
        self.assertNotRegex(resource, r'state\.(?:direct|points|bonus)\s*(?:\+\+|--|[+\-*/]?=(?!=))')
