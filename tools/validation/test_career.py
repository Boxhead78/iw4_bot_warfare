"""Independent boundaries for the shared native career and weapon configuration."""
from bisect import bisect_right
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
import career


class CareerTests(unittest.TestCase):
    def test_original_thresholds_and_full_prestige_boundary(self):
        actual = career.thresholds()
        self.assertEqual(len(actual), 101)
        # One initial rank, then the four observed increases in XP per rank.
        steps = [700] * 9 + [1000] * 19 + [1200] * 20 + [1500] * 51
        prices = [500]
        for extra in steps:
            prices.append(prices[-1] + extra)
        self.assertEqual([end - start for start, end in zip(actual, actual[1:])], prices)
        self.assertEqual(actual[69:72], [2_434_700, 2_516_000, 2_598_800])
        self.assertEqual(actual[99:], [5_526_200, 5_652_500])
        for level, xp in enumerate(actual[1:], 1):
            self.assertEqual(bisect_right(actual, xp - 1), level)
            self.assertEqual(min(bisect_right(actual, xp), 100), min(level + 1, 100))
        for bad in (-1, 100):
            with self.assertRaises(ValueError):
                career.cost(bad)

    def test_table_shapes_localization_and_prestige_icons(self):
        data = career.ranks()
        ranks = [s.split(",") for s in data[career.RANK].decode().splitlines()]
        icons = [s.split(",") for s in data[career.ICONS].decode().splitlines()]
        text = data[career.LABELS].decode()
        keys = re.findall(r'REFERENCE "(\w+)"', text)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(text.count("LANG_ENGLISH"), len(keys))
        self.assertTrue(text.endswith("ENDMARKER\n"))
        self.assertEqual(ranks[1][:2], ["maxrank", "99"])
        self.assertEqual(icons[1][:2], ["maxprestige", "10"])
        self.assertEqual((len(ranks), len(icons)), (102, 102))
        self.assertEqual(len({r[1] for r in ranks[2:]}), 100)
        self.assertEqual(ranks[-1][1], "comm1")
        self.assertEqual(len({r[6] for r in ranks[2:]}), 22)
        xp = career.thresholds()
        for i, (r, a) in enumerate(zip(ranks[2:], icons[2:])):
            self.assertEqual((len(r), len(a)), (18, 12))
            self.assertEqual((r[0], a[0], a[1]), (str(i), str(i), r[6]))
            self.assertEqual([int(r[j]) for j in (2, 3, 7, 13, 14)],
                             [xp[i], xp[i + 1] - xp[i], xp[i + 1], i + 1, i + 1])
            self.assertEqual(a[2:], [f"rank_prestige{p}" for p in range(1, 11)])
            self.assertIn(r[17], keys)
            if r[5].startswith("BW_"):
                self.assertIn(r[5], keys)

    def test_base_schedule_and_additional_steps_keep_parent_first(self):
        self.assertEqual(len(career.NATIVE), 48)
        self.assertEqual(len(career.LEVELS), 140)
        self.assertEqual(sorted(career.LEVELS.values()), [1] * 12 + sorted([14, 48, 54, 9, 45, 98, 82, 72, 56, 40, 32, 26, 94, 86, 76, 70, 58, 52, 44, 38, 28, 20, 8, 96, 84, 74, 60, 48, 34, 24, 12, 99, 95, 91, 89, 83, 77, 75, 71, 53, 33, 29, 7, 81, 65, 53, 85, 57, 37, 25, 49, 17, 63, 13, 5, 43, 31, 41, 35, 27, 19, 11, 69, 59, 51, 73, 93, 55, 47, 23, 15, 87, 67, 79, 61, 39, 97, 21, 39, 61, *range(6, 101, 2)]))
        self.assertEqual(career.LEVELS["ak47"], 100)
        for ref, definition in arsenal_profiles.PROFILES.items():
            self.assertGreater(career.LEVELS[ref], career.NATIVE[definition.platform])

    def setUp(self):
        self.base = "".join(f"{key},weapon,69,,\r\n" for key in career.NATIVE).encode()

    def test_gate_change_is_column_scoped_and_distinguishes_similar_names(self):
        sample = (b"ak47 reflex,attachment,69,ch_marksman_ak47,,\r\n"
                  b"ak47classic reflex,attachment,69,ch_marksman_ak47,,\r\n"
                  b"ch_marksman_ak47,challenge,69,,gl,reflex\r\n"
                  b"ch_expert_ak47,challenge,69,,desert\r\n"
                  b"tier_22_ak47,challenge,69,,\r\n"
                  b"ch_ak47_fmj,challenge,69,ch_marksman_ak47_5,\r\n")
        stable = (b"pr_marksman_ak47,challenge,69,,\r\n"
                  b"ak47 desert,camo,0,ch_expert_ak47,\r\n"
                  b"tier_35_m4,challenge,4,,\r\n"
                  b"token_12,feature,68,,\r\n"
                  b"radar,killstreak,69,,\r\n"
                  b"challenge,perk,69,,\r\n"
                  b"cardicon_ak47,icon,0,ch_expert_ak47,")
        out = career.unlocks(self.base + sample + stable)
        self.assertTrue(out.endswith(sample.replace(b",69,", b",99,").replace(
            b"ak47classic reflex,attachment,99", b"ak47classic reflex,attachment,97") + stable))
        self.assertIn(b"ak47,weapon,99,,\r\n", out)
        self.assertEqual(career.unlocks(out), out)

    def test_fail_closed_on_unexpected_local_layout(self):
        for bad in (b"", self.base + b"bad", self.base + b"m4,weapon,8,\n",
                    self.base + b"unknown,weapon,23,\n", self.base + b"ak47 gl,attachment,11,\n",
                    self.base.replace(b"ak47,weapon,69,", b"ak47,weapon,9999,")):
            with self.subTest(sample=bad[-35:]), self.assertRaises(ValueError):
                career.unlocks(bad)
        for bases in ([], [self.base, self.base + b"\n"]):
            with self.assertRaises(ValueError):
                career.matching(bases)
