"""Use synthetic awards. No game files or player profile required."""

import csv
import io
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_menu as menu
import arsenal_profiles as profiles
import arsenal_scroll as scroll
import arsenal_style as ui
import classic_barracks as barracks
import classic_menu
import classic_rules as rules
import classic_scripts


class ClassicMenus(unittest.TestCase):
    def test_scoped_roster_and_direct_challenge_actions(self):
        catalog = profiles.PROFILES
        with classic_menu.configuration() as names:
            ids = set(profiles.PROFILES) | set(rules.SIDES)
            self.assertEqual(len(ids), 40)
            cards = rules.encoded([[f"bwgun_{k}_m1"] for k in sorted(ids)])
            files = barracks.files(names, cards)
            with self.assertRaises(ValueError):
                barracks.files(names, b"")
        self.assertIs(profiles.PROFILES, catalog)
        text = files[barracks.PAGE].decode("ascii")
        data = list(csv.reader(io.StringIO(files[barracks.TABLE].decode("ascii"))))
        self.assertEqual(sorted(row[0] for row in data), sorted(ids))
        self.assertTrue(all(len(row) == 22 for row in data))
        for key, base in rules.TIERS.items():
            self.assertEqual(next(row[1] for row in data if row[0] == key), base)
        groups = re.findall(r'menuDef \{ name "popup_challenge_(\w+)"(.*?)(?=menuDef \{)', text, re.S)
        self.assertEqual(len(groups), 6)
        for _, body in groups:
            order = re.findall(r'name "weaponChallenge_(\w+)"', body)
            self.assertEqual(order, sorted(order, key=rules.RANKS.__getitem__))
            for key in order:
                button = body.split(f'name "bw_key_weaponChallenge_{key}"', 1)[1].split('itemDef {', 1)[0]
                target = barracks.DETAIL if key in ids else "menu_challenge_details"
                self.assertIn(f'open "{target}"', button)
        self.assertNotIn('weaponChallenge_knife2', text)
        self.assertNotIn('getplayerdata("challengeProgress"', text)
        self.assertNotIn('setplayerdata(', text.lower())

    def test_counter_fields_and_limits(self):
        source = Path(__file__).resolve().parents[2] / "maps/mp/bots/_bw_challenges.gsc"
        script = classic_scripts.challenges(source.read_text(encoding="ascii"))
        for key in ("a", "b", "c", "d", "id"):
            for field in ("bwj_", "bwz_"):
                self.assertIn(f'"{field}" + {key}, book.rows[{key}]', script)
        self.assertIn('"bwj_" + id, row.heads * 32 + row.rapid', script)
        self.assertIn('"bwz_" + id, row.veteran * 1024 + row.master', script)
        self.assertIn('"bwj_prestige", book.prestige', script)
        for high, low, size in ((500, 30, 32), (10000, 1000, 1024)):
            packed = high * size + low
            self.assertLess(packed, 1 << 24)
            self.assertEqual(divmod(packed, size), (high, low))

    def test_focus_cue_does_not_gate_preview_or_activation(self):
        row = ui.row("bw_offer_sample", 30, "Sample", 'open "sample";', 'setLocalVarInt preview 1;')
        items = [row]
        self.assertEqual(scroll.compact_navigation(items), 1)
        focus, _ = scroll.event(items[1], "onFocus")
        self.assertIn('if ( localvarint("bwShortRow") != 0 )', focus)
        self.assertIn('milliseconds() >= localvarint("bwShortSoundAt")', focus)
        self.assertEqual(focus.count('play "mouse_over";'), 1)
        self.assertIn('setLocalVarInt preview 1; setLocalVarInt bwShortRow 0;', focus)
        self.assertNotIn('bwListRow', focus)
        self.assertEqual(scroll.event(items[1], "action")[0], 'play "mouse_click"; open "sample";')


if __name__ == "__main__":
    unittest.main()
