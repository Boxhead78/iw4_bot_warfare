"""Shared purchase ledger, class protocol and native reward selector checks."""
from collections import Counter
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import arsenal_menu as ui
import career

WALLET = (ROOT / "maps/mp/bots/_bw_unlocks.gsc").read_text(encoding="ascii")
LINK = (ROOT / "maps/mp/bots/_bw_classlink.gsc").read_text(encoding="ascii")
STRIKES = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
UI = ui.files()


class UnlockTests(unittest.TestCase):
    def test_single_balance_includes_native_purchases(self):
        points, products, native = re.findall(r'return strtok\( "([^"]+)", "," \);', WALLET)
        self.assertEqual(list(map(int, points.split(","))), list(career.POINTS))
        self.assertEqual(products.split(","), ui.PAID)
        self.assertEqual(len(set(ui.PAID)), 40)
        self.assertEqual(len(set(career.POINTS)), len(ui.PAID))
        self.assertEqual(native.split(","), list(ui.STOCK))
        self.assertTrue(set(ui.STOCK) < set(ui.PAID))
        self.assertIn('earned( rank ) - book.native.size', WALLET)
        self.assertIn('self getplayerdata( "killstreakUnlocked", level.bw_defs[id].native )', WALLET)
        for key in ui.STOCK:
            self.assertIn('getplayerdata("killstreakUnlocked", "' + ui.STOCK[key] + '")',
                          ui.eligible(key, ui.catalog()[4][key]))
        self.assertEqual(tuple(sorted(career.POINTS)), career.POINTS)
        self.assertEqual((career.POINTS[0], career.POINTS[-1]), (5, 99))
        original = {10, 15, 23, 35, 47, 51, 55, 59, 63, 66, 68, 69}
        self.assertTrue(original < set(career.POINTS))
        # Existing loadouts and point milestones keep their original
        # levels. New weapons can share a promotion with a token. Their
        # separate award must never spend or replace that token.
        regular = {level for key, level in career.LEVELS.items() if key not in career.ADDITIONS}
        self.assertFalse((set(career.POINTS) - original) & regular)
        shared = (set(career.POINTS) - original) & set(career.ADDITIONS.values())
        self.assertEqual(shared, {5, 7, 11, 13, 17, 19, 25, 27, 29, 31, 33, 37, 41, 43, 49, 53,
                                  57, 65, 71, 75, 77, 81, 83, 85, 89, 91, 95, 99})
        ranks = list(map(int, points.split(",")))
        for level in shared:
            self.assertEqual(sum(r <= level for r in ranks) - sum(r < level for r in ranks), 1)
        profiles = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text(encoding="ascii")
        step = profiles.split("promotions()\n{", 1)[1].split("\nids()", 1)[0]
        self.assertLess(step.index("::promoted( last, now )"), step.index("foreach ( id in ids() )"))
        self.assertIn('if ( last < required && required <= now && self isitemunlocked( parent ) )', step)
        self.assertIn('::notice( "Weapon unlocked"', step)
        self.assertNotIn("setplayerdata", (WALLET + STRIKES + LINK).lower())
        self.assertIn('self getplayerdata( "experience" )', WALLET)
        self.assertIn('self getplayerdata( "prestige" )', WALLET)
        self.assertIn('fileread( book.file ) != book.previous', WALLET)
        self.assertIn('!isdefined( book.invalid )', WALLET)
        self.assertIn("self commitOrder( book, next )", WALLET)

    def test_menu_confirmations_and_server_recheck(self):
        choices = ui.catalog()[4]
        self.assertEqual(Counter(choices[k].kind for k in ui.PAID), {"assault": 27, "support": 13})
        self.assertFalse(set(ui.PAID) & {v for group in ui.starter_lists().values() for v in group})
        self.assertIn(r'self maps\mp\bots\_bw_unlocks::has( id )', STRIKES)
        self.assertIn(r'self maps\mp\bots\_bw_unlocks::confirm( batch.cart )', LINK)
        self.assertLess(LINK.index("::confirm( batch.cart )"), LINK.index('self receive( "apply" )'))
        self.assertIn(r'self maps\mp\bots\_bw_unlocks::sync();', LINK.split("\nrestore()")[1])
        for page in (ui.LIVE, ui.PACKET):
            data = UI[page].decode("ascii")
            self.assertCountEqual(re.findall(r'scriptMenuResponse "buy_(\w+)"', data), ui.PAID)
        confirm = ui.confirm_purchase(choices)
        self.assertIn('setFocus "bw_cancel"', confirm)
        for key in ui.PAID:
            self.assertIn(f'setDvar "bwu_{key}" 1;', confirm)
            self.assertEqual(UI[ui.FRONT].count(f'setDvar "bwu_{key}" 1;'.encode()), 1)
        self.assertNotIn('setDvar "bwk_', UI[ui.FRONT].decode())

    def test_every_offer_fits_and_the_lowest_and_highest_can_be_selected(self):
        choices, defaults = ui.catalog()[4:]
        for kind, count, last in (("assault", 30, "nuke"), ("support", 16, "moab"),
                                  ("specialist", 12, "marksman")):
            scene = ui.package(kind, choices, defaults[kind])
            self.assertIn("popup_cac_background.inc", scene)
            self.assertIn('execKeyInt 167', scene)
            entries = re.findall(r'name "bw_offer_(\w+)" rect -64 (\d+) (\d+) (\d+)', scene)
            self.assertEqual(len(entries), count)
            self.assertEqual(entries[-1][0], last)
            self.assertEqual([int(y) for _, y, _, _ in entries], [30+20*(i % ui.VISIBLE_ROWS) for i in range(count)])
            if count > ui.VISIBLE_ROWS:
                self.assertIn("ui_scrollbar_thumb", scene)
                for key in (163, 164, 165, 166, 205, 206):
                    self.assertIn(f'execKeyInt {key} ', scene)
                self.assertIn(f'setLocalVarInt bwTop {count-ui.VISIBLE_ROWS}; setFocus "bw_offer_{last}";', scene)
                seen = set()
                for top in range(count-ui.VISIBLE_ROWS+1):
                    visible = [i for i in range(count) if top <= i < top+ui.VISIBLE_ROWS]
                    self.assertEqual([30+20*i-20*top for i in visible], list(range(30,330,20)))
                    seen.update(visible)
                self.assertEqual(seen, set(range(count)))
            self.assertTrue(all(int(y) + int(h) <= 344 for _, y, _, h in entries))
            for key, *_ in entries:
                self.assertIn(ui.choose_reward(key, choices), scene)
            self.assertIn('disabled when ( localvarint("bwCount") != 3 )', scene)
            self.assertNotIn("BOT WARFARE", scene)
