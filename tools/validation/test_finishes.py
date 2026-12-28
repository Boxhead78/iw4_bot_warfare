"""Independent primary camouflage, attachment staging and server validation."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arsenal_finishes as paint
import arsenal_menu as ui
import arsenal_profiles as guns
import build
import strike_assets as media

ROOT = Path(__file__).resolve().parents[2]
PAINT = (ROOT / "maps/mp/bots/_bw_paint.gsc").read_text(encoding="ascii")
LINK = (ROOT / "maps/mp/bots/_bw_classlink.gsc").read_text(encoding="ascii")
PRIMARY = set(guns.PROFILES) - ui.SECONDARY


class PrimaryCamouflage(unittest.TestCase):
    def test_native_model_and_menu_order(self):
        names = ("none", *paint.SLOTS)
        self.assertEqual([(names[i], paint.TARGETS[i]) for i in paint.ORDER], [
            ("none", 0), ("desert", 0), ("arctic", 0), ("woodland", 5),
            ("digital", 15), ("red_urban", 30), ("blue_tiger", 75),
            ("red_tiger", 150), ("orange_fall", 250),
        ])
        rows = ui.paint_picker().splitlines()
        controls = [r for r in rows if 'name "bw_camo_' in r]
        self.assertEqual(len(controls), 9)
        actions = [r for r in rows if 'name "bw_key_bw_camo_' in r]
        self.assertEqual(len(actions), len(controls))
        for i, control, row in zip(paint.ORDER, controls, actions):
            self.assertIn(f'name "bw_camo_{names[i]}"', control)
            self.assertIn(f'setFocus "bw_key_bw_camo_{names[i]}";', control)
            self.assertIn(f'name "bw_key_bw_camo_{names[i]}"', row)
            self.assertIn('execKeyInt 200 { execNow "bwCheckRowHit";', row)
            self.assertEqual(row.count(f'setDvar "bwe_v" "{i or "none"}"'), 2)
            self.assertIn('open "bw_write";', row)
            self.assertIn(f'setDvar "bwe_v" "{i or "none"}"', row)
            self.assertIn(f'localvarint("bwHeadshots") >= {paint.TARGETS[i]}', row)
            self.assertIn(f'setLocalVarInt bwGoal {paint.TARGETS[i]};', row)
            self.assertIn('open "bw_commit_p";', row)
        self.assertEqual(sum('background "specialty_locked"' in r for r in rows), 6)
        self.assertIn('locstring("@MPUI_HEADSHOTS_PRE")', ui.paint_picker())
        self.assertIn('dvarint("bwc_prestige") == getplayerdata("prestige")', ui.paint_picker())
        self.assertNotIn("challengeProgress", ui.paint_picker())

    def test_only_primary_profiles_open_camouflage_and_defer_the_commit(self):
        for key in guns.PROFILES:
            for a, b in (("none", "none"), ("fmj", "none"), (None, "none"), (None, "xmags")):
                script = ui.transfer(key, a, b)
                if key in PRIMARY:
                    self.assertIn('open "bw_paint";', script)
                    self.assertIn('bwe_nextA', script)
                    self.assertIn('bwe_nextB', script)
                    self.assertNotIn('bwe_p ', script)
                    self.assertNotIn('bwe_v', script)
                    self.assertNotIn('bw_commit_', script)
                    self.assertNotIn('close ', script)
                else:
                    self.assertNotIn('bw_paint', script)
                    self.assertIn('bw_commit_s', script)
        self.assertIn('setDvar "bwe_v" "none"', ui.transfer("m4", "none", "none"))
        self.assertIn("loadoutPrimaryCamo", ui.match_preview(ui.catalog()[1]))
        self.assertIn("loadoutPrimaryCamo", ui.match_preview(ui.catalog()[1], lobby=True))

    def test_all_attachments_keep_the_same_models_and_secondaries_have_no_skin(self):
        self.assertEqual(set(paint.COAT), {guns.PROFILES[k].view for k in PRIMARY if guns.PROFILES[k].authored})
        self.assertEqual({name for name in media.TEXTURES if name.startswith("bw_paint_")}, set(paint.PAINT))
        for key, spec in guns.PROFILES.items():
            for pair in guns.variants(spec):
                fields = guns.definition(spec, pair)
                for base in ("gunModel", "worldModel"):
                    expected = 9 if key in PRIMARY else 1
                    self.assertEqual(len({fields[k] for k in fields if re.fullmatch(base + "[0-9]?", k)}), expected)
                    if key in PRIMARY:
                        for i, ref in enumerate(paint.SLOTS, 2):
                            self.assertTrue(fields[f"{base}{i}"].endswith("_" + ref))
        self.assertEqual(len(paint.PAINT), 8)

    def test_box_projection_retains_detail_on_all_three_faces(self):
        origin = paint.coat_uv((0, 0, 0), (0, 1, 0))
        self.assertNotEqual(origin, paint.coat_uv((2, 0, 0), (0, 1, 0)))
        self.assertEqual(origin, paint.coat_uv((0, 2, 0), (0, 1, 0)))
        for j in range(3):
            axis = [int(i == j) for i in range(3)]
            outputs = [paint.coat_uv([int(i == k) for k in range(3)], axis) for i in range(3)]
            self.assertEqual(len(set(outputs)), 3)

    def test_selection_is_validated_twice_without_native_stat_writes(self):
        self.assertIn('maps/mp/bots/_bw_paint.gsc', build.SOURCES)
        for block in (PAINT, LINK):
            self.assertNotIn('setplayerdata(', block.lower())
        self.assertNotIn('getclientdvar', PAINT.lower())
        self.assertIn("::eligible( f[0], paint )", LINK)
        self.assertIn('::eligible( cmd.values[0], split[12] )', LINK)
        self.assertIn('self eligible( choice.gun, choice.paint )', PAINT)
        self.assertIn('data.time == hit.at', PAINT)
        self.assertIn('hit.stat == data.sWeapon', PAINT)
        self.assertIn('::isFriendlyFire( victim, self )', PAINT)
        for prefix in ("ch_expert_", "pr_expert_", "ch_marksman_", "pr_marksman_"):
            self.assertIn('"' + prefix + '" + platform;', PAINT)
        self.assertLess(PAINT.index('player.challengeData[key] = 0;'), PAINT.index('thread maps\\mp\\gametypes\\_missions::ch_kills( data );'))
        self.assertIn('player.challengeData[key] = saved[key];', PAINT)
        self.assertIn('book.key = "paint_" + prestige;', PAINT)
        self.assertIn('fileread( book.file ) != book.previous', PAINT)
        self.assertIn('split.size != 12 || split[0] != "bw1"', LINK)
        self.assertIn('split.size == 13 && split[0] == "bw2"', LINK)
