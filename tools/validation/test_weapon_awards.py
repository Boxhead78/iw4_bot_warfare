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
        self.assertIn("decodeeffect 100 3000 500", widget)
        self.assertIn("decodeeffect 50 3000 500", widget)
        self.assertIn("splashrownum(0)", widget)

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
        body = LEDGER.split("\nadvance( id, data )", 1)[1]
        self.assertIn("copyRecord( book.rows[id] )", body)
        persist = body.index("!self savePage( sheet )")
        for action in ("book.rows[id] = row;", "giveRankXpAfterWait(", "self setclientdvars("):
            self.assertLess(persist, body.index(action))
        self.assertIn("sheet.rows[id] = book.rows[id];", body)
        self.assertNotIn("setplayerdata(", LEDGER.lower())
        self.assertIn("previous == award.row.owned", LEDGER)
        self.assertIn("fileread( sheet.file ) != sheet.previous", LEDGER)

    def test_stock_challenges_resume_before_any_wait(self):
        body = ROUTE.split("\nrouteKill( data )", 1)[1].split("// Called once", 1)[0]
        self.assertIn("hit.stat == data.sWeapon && data.time == hit.at", body)
        self.assertIn("data.attacker == hit.actor", body)
        begin = body.index("player.challengeData[key] = 0;")
        restore = body.index("player.challengeData[key] = saved[key];")
        masked = body[begin:restore]
        self.assertIn("::ch_kills( data );", masked)
        self.assertNotRegex(masked, re.compile(r"\bwait(?:till|tillframeend)?\b"))
        self.assertLess(restore, body.index("::advance( hit.id, data )"))


if __name__ == "__main__":
    unittest.main()
