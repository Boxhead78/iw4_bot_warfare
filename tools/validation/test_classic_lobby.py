"""Exercise the actual Classic projection without a game archive or real profile."""

import re
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import arsenal_menu as menu
import classic_menu
import classic_native
import classic_release
import classic_rules
import classic_scripts
import match_menu


class ClassicLobby(unittest.TestCase):
    def test_all_entries_share_the_regular_picker(self):
        with classic_menu.configuration():
            pages = menu.files(secondaries=classic_rules.SIDES)
            front = pages[menu.FRONT].decode("ascii")
            self.assertIn('open "bw_class_editor";', menu.pause_buttons())
            self.assertIn('open "bw_class_editor";', pages[match_menu.PATH].decode("ascii"))
            self.assertIn('!menuisopen("cac_popup")', menu.pause_visible())
            self.assertIn('!menuisopen("menu_cac_assault")', menu.pause_visible())
        classic_release.check_class_picker(front)
        self.assertNotIn('name "bw_primary"', front)
        # A check of only overlay buttons missed the 44 stock weapons.
        for token in ('CAC_PRIMARY_WEAPON(25,"ak47")', 'CAC_SECONDARY_WEAPON_W_GOLD(4,"deserteaglegold")',
                      'CAC_SECONDARY_WEAPON(10,"rpg")', 'name "bw_pick_spectre"', 'name "bw_editor"'):
            self.assertIn(token, front)
            with self.assertRaises(ValueError):
                classic_release.check_class_picker(front.replace(token, "removed"))

    def test_preserve_native_assets_and_limit_overrides_to_the_bot_mod(self):
        resident = (TOOLS / "classic_class_pages.inc").read_text(encoding="ascii")
        pages = re.findall(r'"([a-z0-9_]+)"', resident.split("pages[] = {")[1].split("};")[0])
        self.assertEqual(len(pages), len(set(pages)))
        self.assertTrue({"menu_cac_assault", "popup_cac_equipment", "popup_cac_extra", "popup_cac_perk1",
                         "popup_cac_perk2", "popup_cac_perk3", "popup_cac_deathstreak", "popup_primary_attachments",
                         "popup_secondary_attachments", "popup_cac_weapon_secondary"}.issubset(pages))
        self.assertIn("Menus_FindByName(ui, name)) continue", resident)
        self.assertIn("ARRAYSIZE(ui->Menus)", resident)
        zones = (TOOLS / "classic_class_zones.inc").read_text(encoding="ascii")
        self.assertIn('!Dedicated::IsEnabled()', zones)
        self.assertIn('"mods/mp_bots"', zones)
        self.assertIn('DB_GetZoneIndex(id)', zones)
        self.assertIn(classic_native.ZONES, classic_native.SOURCES)
        self.assertIn(classic_native.KEYS, classic_native.SOURCES)

    def test_native_helicopters_have_routes_before_availability_is_decided(self):
        base = (TOOLS.parent / "scripts/mp/bw_strikes.gsc").read_text(encoding="latin1")
        classic = classic_scripts.rewards(base)
        self.assertEqual(classic.count("_bw_air::restorePaths();"), 1)
        self.assertLess(classic.index("_bw_air::restorePaths();"), classic.index("foreach ( offer in level.bw_defs )"))
        self.assertNotIn("_bw_air::setup(", classic)
        self.assertEqual(set(re.findall(r'^\tregister\( "(\w+)"', classic, re.M)), set(classic_rules.KILLS))
        routes = (TOOLS.parent / "maps/mp/bots/_bw_air.gsc").read_text(encoding="latin1")
        restore = routes.split("\nrestorePaths()\n")[1].split("\nairNode(")[0]
        self.assertLess(restore.index("level.bw_ceiling = skyLimit( map );"), restore.index('if ( map =='))
        self.assertEqual(set(re.findall(r'map == "(\w+)"', restore)), {"mp_matmata_new", "mp_bo2carrier"})
        for key in ("heli_start", "heli_loop_start", "heli_leave", "heli_crash_start"):
            self.assertIn(f'getentarray( "{key}", "targetname" )', restore)
            self.assertIn(f'airNode( "{key}"', restore)


if __name__ == "__main__":
    unittest.main()
