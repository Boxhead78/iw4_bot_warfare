"""Regression checks for the native IW4x weapons in Bot Warfare's role pools."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build
SOURCE = (ROOT / "maps/mp/bots/_bot_script.gsc").read_text(encoding="latin-1")
ROLES = SOURCE.split("switch ( combatClass )", 1)[1].split("// Copycat is", 1)[0]
POOLS = re.compile(r'bot_combat_class_weapon\( "([^"]+)", slot, (true|false) \)')
EXTRAS = {"ak74u", "peacekeeper", "ak47classic", "m40a3", "dragunov", "deserteaglegold"}
PANEL = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")


class PanelTests(unittest.TestCase):
    def test_menu_private_boundaries(self):
        self.assertNotIn(build.MENU, build.SOURCES)
        self.assertIn("scripts/mp/bw_arsenal.gsc", build.SOURCES)
        self.assertFalse(set(build.SOURCES) & {f"scripts/mp/bw_{p}.gsc" for p in build.PROBES})
        self.assertNotIn("setplayerdata(", PANEL.lower())
        menu = (ROOT / build.MENU).read_text(encoding="ascii")
        self.assertEqual(re.findall(r'"bw_pick(\d)"', menu), list("0123456789"))
        self.assertNotIn("exec ", menu.lower())

    def test_arsenal_has_named_choices_without_duplicates(self):
        groups = dict(re.findall(r'case "(\w+)": return strtok\( "([^"]+)", "," \);', PANEL))
        self.assertEqual(set(groups), {"mw1", "bo1", "bo2", "mw3"})
        names = PANEL.split("\ngunName( gun )", 1)[1].split("\nattachmentName", 1)[0]
        keys = set(re.findall(r'case "(\w+)": return ', names))
        self.assertTrue(EXTRAS <= keys)
        self.assertEqual(set(",".join(groups.values()).split(",")), keys)
        for group in groups.values():
            self.assertEqual(len(group.split(",")), len(set(group.split(","))))


class RoleTests(unittest.TestCase):
    def test_native_arms_are_present_and_roles_keep_fallbacks(self):
        weapons = set()
        for names, secondary in POOLS.findall(SOURCE):
            choices = names.split(",")
            self.assertEqual(len(set(choices)), len(choices))
            self.assertNotIn(choices[0], EXTRAS)
            for item in EXTRAS.intersection(choices):
                self.assertEqual(secondary == "true", item == "deserteaglegold")
                weapons.add(item)
        self.assertEqual(EXTRAS, weapons)
        self.assertIn("bot_weapon_available( items[ i ] ) && self isitemunlocked", SOURCE)
        self.assertIn('tablelookup( "mp/unlocktable.csv", 0, item, 1 ) == "weapon"', SOURCE)

    def test_no_unsupported_role_attachment(self):
        roles = dict(re.findall(r'case "(\w+)":(.+?)break;', ROLES, re.S))
        self.assertGreaterEqual(len(roles), 20)
        for role, body in roles.items():
            for names, secondary in POOLS.findall(body):
                choices = set(names.split(","))
                slot = "secondary" if secondary == "true" else "primary"
                for attachment in ("akimbo", "gl", "silencer"):
                    if f'{slot}Atts[ 0 ] = "{attachment}"' in body:
                        self.assertFalse(choices & (EXTRAS - {"ak47classic"}), role)
                if role in ("quickscoper", "counter_sniper", "overwatch_sniper") and slot == "primary":
                    self.assertIn("m40a3", choices)
                    if role != "quickscoper":
                        self.assertIn("dragunov", choices)
        for slot in ("primary", "secondary"):
            self.assertIn(f"loadout.{slot}Atts = bot_iw4x_attachments( loadout.{slot},", SOURCE)
