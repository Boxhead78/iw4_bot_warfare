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
import iw4x_frontend
import match_menu


class ClassicProfileTest(unittest.TestCase):
    def test_persistent_slots_match_the_visible_class_editor(self):
        source = classic_native.challenge_cache(iw4x_frontend.preview_schema(classic=True))

        def ids(name):
            block = source.split(f"Names {name}{{", 1)[1].split("}", 1)[0]
            return set(re.findall(r'"(\w+)"', block))

        with classic_menu.configuration():
            front = menu.files(secondaries=classic_rules.SIDES)[menu.FRONT].decode("ascii")
            classic_release.check_class_picker(front)
            rows = {"primary": {"riotshield"}, "secondary": {"knife2"}}
            for family in (*menu.CATEGORIES, "rocket_secondary"):
                page = front.split(f'name "popup_cac_{family}"', 1)[1].split("menuDef", 1)[0]
                slot = family.rsplit("_", 1)[1]
                rows[slot].update(re.findall(
                    rf'(?m)^(?:BW_HIT_)?CAC_{slot.upper()}_WEAPON(?:_W_GOLD)?\(\d+,"(\w+)"\)', page))
                rows[slot].update(re.findall(r'name "bw_pick_(\w+)"', page))
        for slot, weapons in rows.items():
            self.assertEqual(ids(slot), weapons)
        self.assertFalse(ids("primary") & ids("secondary"))
        self.assertEqual(ids("primary") | ids("secondary"), set(classic_rules.RANKS) | {"knife2"})
        self.assertTrue({"cheytac", "fn2000", "mg4", "m240"} <= ids("primary"))
        self.assertTrue({"ranger", "pp2000", "at4", "m79"} <= ids("secondary"))
        self.assertTrue(ids("expert") <= ids("primary"))
        self.assertFalse({"cheytac", "pp2000", "knife2"} & ids("firearms"))
        with self.assertRaises(ValueError):
            iw4x_frontend.classic_slots(set(classic_rules.RANKS) | {"missing_slot"})


class ClassicLobby(unittest.TestCase):
    def test_all_entries_share_the_regular_picker(self):
        with classic_menu.configuration():
            pages = menu.files(secondaries=classic_rules.SIDES)
            front = pages[menu.FRONT].decode("ascii")
            self.assertNotIn("#define setPlayerData", front)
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

    def test_stock_weapon_commit_does_not_depend_on_hover(self):
        badge = b'setPlayerData( "weaponNew" , weaponArg , "false" );'
        sample = bytearray(badge)
        for index, count in ((0, 3), (1, 6)):
            write = (b'setPlayerData( "customClasses" , localVarInt ( "classIndex" ) , '
                     b'"weaponSetups" , %d , "weapon" , weaponArg );' % index)
            sample.extend((b"\naction { " + write + b" }") * count)
        source = bytes(sample)
        projected = classic_menu.stock_actions(source).splitlines()
        self.assertEqual(projected[0], badge)
        for index, line in enumerate(projected[1:]):
            key = b"p" if index < 3 else b"s"
            self.assertNotIn(b"ui_popupAButton", line)
            self.assertEqual(line.count(b'open "bw_reset_'), 1)
            self.assertLess(line.index(b'open "bw_reset_' + key + b'"'), line.index(b"setPlayerData"))
        for invalid in (source + source, source[:-5], b"#define setPlayerData " + source):
            with self.assertRaises(ValueError):
                classic_menu.stock_actions(invalid)

    def test_returning_from_native_class_pages_only_refreshes_the_preview(self):
        # Perk and equipment actions replace both local weapon names. A
        # repeated projection must never save a class or stage another slot.
        with classic_menu.configuration():
            front = menu.files(secondaries=classic_rules.SIDES)[menu.FRONT].decode("ascii")
        preview = front.split('name "bw_editor_preview"', 1)[1].split('name "bw_stage"', 1)[0]
        for field in ("loadoutPrimary", "loadoutSecondary", "loadoutPrimaryCamo",
                      "loadoutPrimaryAttachment", "loadoutSecondaryAttachment"):
            self.assertIn('setLocalVarString "' + field + '"', preview)
        self.assertIn('close "self";', preview)
        self.assertNotRegex(preview, r"(?i)\b(setplayerdata|setdvar|exec|open|play)\b")

    def test_ballot_resumes_when_the_shared_reward_editor_closes(self):
        with classic_menu.configuration():
            pages = menu.files(secondaries=classic_rules.SIDES)
            front = pages[menu.FRONT].decode("ascii")
            board = pages[match_menu.PATH].decode("ascii")
        self.assertIn(match_menu.ENTER + 'open "bw_loadouts";', board)
        self.assertIn('onOpen { open "bw_loadouts"; close "self"; }', front)
        self.assertEqual(front.count('name "bw_loadouts"'), 1)
        editor = front.split('name "bw_loadouts"', 1)[1].split('{ menuDef', 1)[0]
        unlock = front.split('name "bw_unlock"', 1)[1].split('{ menuDef', 1)[0]
        leave = "onClose { " + menu.branch(match_menu.EDITING, match_menu.LEAVE) + " }"
        self.assertIn(leave, editor)
        self.assertNotIn(match_menu.LEAVE.strip(), unlock)

    def test_preview_keeps_native_items_and_input_handlers(self):
        page_source = (TOOLS / "classic_class_pages.inc").read_text(encoding="ascii")
        source = ("// Read the actual server roster\n    void frame()\n    {\n"
                  "      static bool wasOpen = false;\n      if (!wasOpen) return;\n"
                  "      roomSound(live);\n    }")
        preview = classic_native.class_preview(source)
        self.assertIn('MatchClasses::resumeBallot(live ? ui : nullptr)', preview)
        self.assertLess(preview.index('MatchClasses::refreshPreview();'), preview.index("if (!wasOpen)"))
        self.assertIn('!LobbyCards::active()', preview)
        self.assertIn('"cac_popup", "cac_popup_preview", "menu_cac_assault"', preview)
        self.assertIn('Menus_OpenByName(ui, "bw_editor_preview")', preview)
        self.assertIn("for (auto* page : pending) attach(page);", page_source)
        self.assertIn('"cac_popup_preview"', page_source)
        self.assertIn("!Game::Menus_MenuIsInStack(ui, page)", page_source)
        self.assertIn("page->window.dynamicFlags[0] &= ~(focus | visible);", page_source)
        self.assertEqual(page_source.count("ui->Menus[ui->menuCount++] = page;"), 1)
        self.assertLess(page_source.index("!Game::Menus_MenuIsInStack(ui, page)"),
                        page_source.index("ui->Menus[ui->menuCount++] = page;"))
        self.assertIn('if (name != "bw_intermission" || origin.empty()) return;', preview)
        self.assertIn("row->window.name != expected", preview)
        self.assertEqual(preview.count("Game::Menu_SetNextCursorItem("), 1)
        for token in ("ClassFooter", "bwl_select", "bwl_back", "Menu_HandleKey", "dynamicFlags[0] |="):
            self.assertNotIn(token, preview + page_source)
        for changed in (source.replace("roomSound(live)", "other()"),
                        source.replace("wasOpen = false", "wasOpen = true"), source + source):
            with self.assertRaises(ValueError):
                classic_native.class_preview(changed)

    def test_only_list_navigation_bypasses_the_scoreboard(self):
        source = """// An active intermission scoreboard
namespace MatchList
{
    switch (key)
    {
    case Game::K_MWHEELDOWN: case Game::K_MWHEELUP:
    case Game::K_PGDN: case Game::K_PGUP:
      break;
    default: return false;
    }
    if (!intermission || !exclusiveUI || !botMod) return false;
    const auto* menu = Game::Menu_GetFocused(ui);
    if (!std::string_view(menu->window.name).starts_with("bw_") || !menu->items) return false;
}"""
        output = classic_native.render(classic_native.KEYS, source.encode()).decode()
        for key in ("K_MWHEELDOWN", "K_MWHEELUP", "K_PGDN", "K_PGUP"):
            self.assertEqual(output.count("case Game::" + key + ":"), 1)
        for key in ("K_MOUSE1", "K_ENTER", "K_KP_ENTER", "K_ESCAPE"):
            self.assertNotIn(key, output)
        self.assertLess(output.index("!exclusiveUI"), output.index("Menu_GetFocused(ui)"))
        self.assertIn('starts_with("popup_cac_")', output)
        for changed in (source.replace("bw_", "other_"), source + source):
            with self.assertRaises(ValueError):
                classic_native.render(classic_native.KEYS, changed.encode())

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
