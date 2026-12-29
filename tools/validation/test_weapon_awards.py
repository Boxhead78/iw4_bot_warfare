"""Independent weapon challenges. Use synthetic stock rows only."""

import csv
import io
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arsenal_menu as ui
import arsenal_profiles as profiles
import weapon_awards as awards


ROOT = Path(__file__).resolve().parents[2]
LEDGER = (ROOT / "maps/mp/bots/_bw_challenges.gsc").read_text("ascii")
ROUTE = (ROOT / "maps/mp/bots/_bw_paint.gsc").read_text("ascii")


def page(key):
    if key[0] in "abcde":
        return 0
    if key[0] in "fghijkl":
        return 1
    if key[0] == "m":
        return 2 if key[1:2] in "01234" else 3
    if key[0] in "nopqr":
        return 4
    return 5 if key[0] == "s" else 6


class WeaponAwards(unittest.TestCase):
    def setUp(self):
        stock = []
        for weapon in profiles.PROFILES.values():
            for kind in (*awards.TASKS, "rof", "mastery"):
                name = f"ch_{weapon.platform}_{kind}"
                stock.append([name.encode(), b"", b"SPLASHES_UNLOCKED_FIXTURE"])
        self.lines = []
        table = awards.extend(self.lines, stock)
        self.rows = {row[0]: row for row in csv.reader(io.StringIO(table.decode("ascii")))}

    def test_only_the_challenge_widget_owns_the_text(self):
        self.assertEqual(len(self.lines), len(self.rows))
        self.assertEqual(list(self.rows), [row[0] for row in self.lines])
        for row in self.lines:
            self.assertEqual(row[1:4], ["", "", ""])
            self.assertEqual(row[9:], ["mp_challenge_complete", "", "bw_marks"])
        widget = awards.menu().lower()
        self.assertNotIn("getsplashtext(", widget)
        self.assertNotIn("getsplashdescription(", widget)
        self.assertIn("splashrownum(0)", widget)

    def test_long_lines_finish_before_the_next_queued_splash(self):
        timing = re.findall(r"decodeEffect (\d+) (\d+) (\d+)", awards.menu())
        self.assertEqual(len(timing), 2)
        for (tick, hold, fade), length in zip(timing, (36, 72)):
            self.assertEqual((hold, fade), ("3000", "500"))
            self.assertGreater(int(tick), 0)
            self.assertLessEqual(int(tick) * length, 1500)

    def test_aliases_never_define_the_caption(self):
        for gun, weapon in profiles.PROFILES.items():
            for key, native in [("m", "ch_marksman_"), ("e", "ch_expert_"),
                                ("v", "pr_marksman_"), ("x", "pr_expert_")]:
                top = 3 if key in "vx" else 8
                if key == "m":
                    top = {"coltanaconda": 6, "ranger": 5}.get(weapon.platform, top)
                for tier in range(1, top + 1):
                    name = f"bwgun_{gun}_{key}{tier}"
                    row = self.rows[name]
                    self.assertEqual(row[2], f"BW_WEAPON_{gun.upper()}")
                    self.assertTrue(row[1].endswith("_" + str(tier)))
                    self.assertEqual(row[3:6], ["mp/allChallengesTable.csv", native + weapon.platform,
                                               str(6 + 2 * (tier - 1))])
                self.assertNotIn(f"bwgun_{gun}_{key}{top + 1}", self.rows)
        self.assertEqual(self.rows["bwgun_kap40_m1"][2], "BW_WEAPON_KAP40")
        self.assertEqual(self.rows["bwgun_mp5compact_m1"][2], "BW_WEAPON_MP5COMPACT")
        self.assertEqual(self.rows["bwgun_an94_e1"][2], "BW_WEAPON_AN94")

    def test_no_phantom_attachment_unlocks(self):
        self.assertNotIn("bwgun_mp5compact_silencer", self.rows)
        self.assertEqual(self.rows["bwgun_mp5compact_rof"][1], "BW_TASK_ROF")
        self.assertEqual(self.rows["bwgun_mp5compact_reflex"][8], "SPLASHES_UNLOCKED_FIXTURE")
        self.assertEqual(self.rows["bwgun_m14ebr_acog"][8], "SPLASHES_UNLOCKED_FIXTURE")
        self.assertEqual(self.rows["bwgun_an94_mastery"][8], "CHALLENGE_GET_ALL_ATTACHMENTS")
        for gun, weapon in profiles.PROFILES.items():
            for part in profiles.profile_options(weapon):
                verb, step, _ = ui.mount_task(gun, part)
                if verb == "marksman":
                    self.assertIn(f"bwgun_{gun}_m{step}", self.rows)
                else:
                    self.assertIn(f"bwgun_{gun}_{verb}", self.rows)

    def test_preview_uses_the_same_ownership_bits(self):
        for index, option in enumerate(awards.PARTS):
            flag = 1 << index
            self.assertIn(f'case "{option}": return {flag};', LEDGER)
            self.assertIn(f"& {flag} )", ui.mount_unlocked("an94", option))
        self.assertNotIn("bwd_", ui.mount_unlocked("scar", "reflex"))
        for index, part in enumerate(awards.TASKS):
            self.assertIn(f"/ {1 << (index * 6)})", ui.mount_count("an94", "x", part))
        for count in (0, 1, 10, 25, 1000, 2500):
            for mask in range(1024):
                self.assertEqual(divmod(count * 1024 + mask, 1024), (count, mask))

    def test_every_maximum_page_fits_without_truncation(self):
        for key in profiles.PROFILES:
            self.assertRegex(key, "^[a-z0-9]+$")
        for index in range(7):
            names = [name for name in profiles.PROFILES if page(name) == index]
            rows = "".join(f",{name},2500,500,1023,16777215,30,2500,1000" for name in names)
            self.assertLessEqual(len(f"arms1,10,{index}" + rows), 1022, names)

    def test_counters_do_not_change_after_a_rejected_write(self):
        body = LEDGER.split("\nadvance( id, data, hit )", 1)[1]
        self.assertIn("copyRecord( book.rows[id] )", body)
        persist = body.index("!self savePage( sheet )")
        for action in ("book.rows[id] = row;", "giveRankXpAfterWait(", "self setclientdvars("):
            self.assertLess(persist, body.index(action))
        self.assertIn("sheet.rows[id] = book.rows[id];", body)
        self.assertNotIn("setplayerdata(", LEDGER.lower())
        self.assertIn("previous == award.row.owned", LEDGER)
        self.assertIn("fileread( sheet.file ) != sheet.previous", LEDGER)

    def test_final_kill_is_gated_at_death_and_consumed_once(self):
        bots = ROOT / "maps/mp/bots"
        caller = (bots / "_bot.gsc").read_text("ascii").split("\nonPlayerKilled(", 1)[1]
        self.assertLess(caller.index("::statDeath("), caller.index("[[ level.prevcallbackplayerkilled ]]"))
        death = (bots / "_bw_profiles.gsc").read_text("ascii").split("\nstatDeath(", 1)[1]
        self.assertIn("self.bw_fatal.inRound = isdefined( level.gameEnded ) && !level.gameEnded;", death)
        route = ROUTE.split("\nrouteKill( data )", 1)[1]
        consume = route.index("data.victim.bw_mastery = undefined;")
        for guard in ("data.attacker == hit.actor", "hit.stat == data.sWeapon", "data.time == hit.at"):
            self.assertLess(route.index(guard), consume)
        self.assertLess(consume, route.index("::advance( hit.id, data, hit )"))
        paint = ROUTE.split("\nheadshot( victim, id )", 1)[1]
        change = paint.index("book.counts[id] = count;")
        self.assertIn("hit = victim.bw_mastery;", paint[:change])
        for check in ("!isdefined( hit.inRound ) || !hit.inRound", "hit.actor != self",
                      "hit.id != id", "hit.at != gettime()", "isSwitchingTeams()", "isFriendlyFire("):
            self.assertIn(check, paint[:change])
        self.assertLess(paint.index("self save( book );"), paint.index("level.gameEnded"))
        show = "self thread maps\\mp\\bots\\_bw_profiles::paintPromotion( id, i );"
        self.assertEqual(paint.count(show), 1)
        self.assertLess(paint.index("level.gameEnded"), paint.index(show))
        self.assertLess(paint.index("count != target( i )"), paint.index(show))
        profiles = (bots / "_bw_profiles.gsc").read_text("ascii")
        card = profiles.split("\npaintPromotion( id, slot )", 1)[1].split("\n}", 1)[0]
        self.assertIn('row = "bw_skin_" + id + "_" + slot;', card)
        self.assertIn("self presentCard( row, slot );\n\t\treturn;", card)
        self.assertIn("::notice(", card)
        # Stock challenge delivery can lag the death callback by several
        # frames, after the next round has already been announced.
        death_path = LEDGER.split("\nadvance( id, data, hit )", 1)[1]
        gate, aircraft_path = death_path.split("\nshootdown( id )", 1)
        aircraft = aircraft_path.split("\ncredit( id, data, hit )", 1)[0]
        self.assertIn("self credit( id, data, hit );", gate)
        self.assertIn("level.gameEnded", aircraft)
        self.assertIn("self credit( id );", aircraft)
        self.assertNotIn("hit.inRound", aircraft)
        self.assertIn("!isdefined( hit.inRound ) || !hit.inRound", gate)
        self.assertNotIn("level.gameEnded", gate)
        for guard in ("mayProcessChallenges()", "rankingEnabled()", "isSwitchingTeams()", "isFriendlyFire("):
            self.assertIn(guard, gate)
        announce = LEDGER.split("\nannounce( id, event )", 1)[1].split("\nadvance(", 1)[0]
        self.assertIn("level.gameEnded || isdefined( self.bw_replay )", announce)

    def test_last_stand_keeps_the_accepted_aim_and_penetration(self):
        bots = ROOT / "maps/mp/bots"
        caller = (bots / "_bot.gsc").read_text("ascii")
        callback = caller.split("\nonPlayerDamage(", 1)[1].split("\nonPlayerKilled(", 1)[0]
        record = callback.index("::recordStandHit( eAttacker, sWeapon, iDFlags )")
        self.assertLess(callback.index("[[ level.prevcallbackplayerdamage ]]"), record)
        self.assertIn("self.lastStandParams.lastStandStartTime == gettime()", callback[:record])
        profiles = (bots / "_bw_profiles.gsc").read_text("ascii")
        saved, death = profiles.split("\nrecordStandHit(", 1)[1].split("\nstatDeath(", 1)
        for guard in ("isdefined( params.bw_aimed )", "actor != params.attacker", "params.sWeapon != weapon"):
            self.assertIn(guard, saved)
        self.assertIn("params.bw_aimed = actor playerads() > 0", saved)
        self.assertIn("params.bw_penetrated = ( flags & level.iDFLAGS_PENETRATION ) != 0", saved)
        delayed = death.split("self.lastStandParams.lastStandStartTime != gettime()", 1)[1].split("else", 1)[0]
        for key in ("aimed", "penetrated"):
            self.assertIn(f"self.bw_fatal.{key} = isdefined( params.bw_{key} ) && params.bw_{key};", delayed)
        self.assertNotIn("playerads()", delayed)
        self.assertNotIn("self.iDFlags", delayed)
        parts = LEDGER.split("\ncheckParts( award, data, hit )", 1)[1].split("\nannounce(", 1)[0]
        self.assertEqual(parts.count("hit.aimed"), 3)
        self.assertIn("if ( hit.penetrated )", parts)
        self.assertNotIn("playerads()", parts)
        self.assertNotIn("data.victim.iDFlags", parts)
        # The secondary launcher branch shares the ledger, but an aircraft
        # credit has no player hit. Keep the two paths distinct.
        advance = LEDGER.split("\nadvance( id, data, hit )", 1)[1].split("\nshootdown(", 1)[0]
        self.assertEqual(advance.count("self credit( id, data, hit );"), 1)
        shootdown = LEDGER.split("\nshootdown( id )", 1)[1].split("\ncredit( id, data, hit )", 1)[0]
        self.assertIn("self credit( id );", shootdown)
        self.assertIn('if ( !maps\\mp\\bots\\_bw_secondary::known( id ) )\n\t\tself checkParts( award, data, hit );', LEDGER)
        self.assertLess(ROUTE.index("data.victim.bw_mastery = undefined;"), ROUTE.index("::advance( hit.id, data, hit )"))

    def test_stock_challenges_resume_before_any_wait(self):
        body = ROUTE.split("\nrouteKill( data )", 1)[1].split("// Called once", 1)[0]
        self.assertIn("hit.stat == data.sWeapon && data.time == hit.at", body)
        self.assertIn("data.attacker == hit.actor", body)
        begin = body.index("player.challengeData[key] = 0;")
        restore = body.index("player.challengeData[key] = saved[key];")
        masked = body[begin:restore]
        self.assertIn("::ch_kills( data );", masked)
        self.assertNotRegex(masked, re.compile(r"\bwait(?:till|tillframeend)?\b"))
        self.assertLess(restore, body.index("::advance( hit.id, data, hit )"))


if __name__ == "__main__":
    unittest.main()
