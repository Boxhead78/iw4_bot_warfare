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
    def test_one_package_per_player_survives_class_edits(self):
        source = (ROOT / "maps/mp/bots/_bw_package.gsc").read_text(encoding="ascii")
        load = source.split("\nload()\n", 1)[1].split("\npublish()", 1)[0]
        apply = source.split("\napply( batch )", 1)[1]
        begin = STRIKES.split("\nbeginKit()", 1)[1].split("\n}", 1)[0]
        self.assertIn('book.key = "package_" + tier', load)
        self.assertIn('!self migrated( tier, prefix )', load)
        self.assertIn("decode( book.previous, tier )", load)
        self.assertIn('getsubstr( book.file, 0, book.file.size - 6 ) + "_"', load)
        self.assertIn("fileread( book.file ) != book.previous", source)
        self.assertIn("if ( encode( ids, tier ) != data )", source)
        self.assertIn("self select( batch.series )", apply)
        self.assertIn("if ( !batch.package )", apply)
        self.assertNotIn("spend(", source)
        self.assertNotIn("setplayerdata", source.lower())
        self.assertIn("_bw_package::load()", begin)
        self.assertIn('self kit( self.pers["bw_set"] )', begin)
        self.assertNotIn("activeClass", begin)
        for data in (source, LINK, STRIKES):
            self.assertNotIn('pers["bw_set_"', data)
        for key in ("x", "y", "z"):
            self.assertIn(f'"bwh_{key}"', source)
        self.assertIn("if ( i >= 6 )", LINK.split("\nrestoreOne( index, data )", 1)[1])

    def test_package_save_and_weapon_save_are_independent(self):
        actions = ui.package_actions()
        self.assertNotIn("bwSlot", actions)
        self.assertNotIn("bw_class_", actions)
        self.assertNotIn("bwa_dirty", actions)
        self.assertIn(ui.package_draft(), actions)
        for key in "xyz":
            self.assertIn(f"setfromdvar bwg_{key} bwe_{key}", actions)
            self.assertIn(f"setfromdvar bwe_{key} bwh_{key}", actions)
            self.assertNotIn(f"bwe_{key}", ui.stage(True))
            self.assertNotIn(f"bwe_{key}", ui.stage(False))
            self.assertNotIn(f'("bwa_{key}"', UI[ui.PACKET].decode())
        for data in (ui.stage(True), ui.stage(False), actions):
            self.assertNotIn('scriptMenuResponse "buy_', data)
        packet = UI[ui.PACKET].decode()
        package = packet.index('scriptMenuResponse "package"')
        self.assertLess(package, packet.index('scriptMenuResponse "x_uav"'))
        self.assertLess(package, packet.index('scriptMenuResponse "empty"'))
        self.assertLess(package, packet.index('scriptMenuResponse "apply"'))
        self.assertIn(ui.package_draft(), packet)
        self.assertIn('scriptMenuResponse "start_0";', UI[ui.SYNC].decode())

    def test_completed_package_survives_escape_and_back_without_implicit_purchases(self):
        choices, defaults = ui.catalog()[4:]
        for kind in ("assault", "support", "specialist"):
            scene = ui.package(kind, choices, defaults[kind])
            self.assertNotIn("onClose", scene)
            handlers = 2 if kind == "specialist" else 1
            self.assertEqual(scene.count('open "bw_store_package";'), 1 + 2 * handlers)
            escape = scene.split("onEsc { ", 1)[1].split('close "self";', 1)[0]
            back_key = "bw_key_bw_back" if kind == "specialist" else "bw_back"
            back = scene.split(f'name "{back_key}"', 1)[1].split('play "mouse_click"; ', 1)[1]
            self.assertEqual(escape, back.split('close "self";', 1)[0])
            self.assertIn(f"{ui.COUNT} == 3 &&", escape)
            for i, key in enumerate("xyz"):
                self.assertIn(f'{ui.SELECTED[i]} != {ui.KEYS[key]}', escape)
                self.assertIn(f'setfromdvar bwe_{key} bwe_r{i}', escape)
            self.assertNotIn("buy_", escape)
            self.assertNotIn("bw_unlock", escape)
            self.assertEqual(escape.count('open "bw_store_package";'), 1)
        for key, price in (("hellstorm", 6), ("dragonfire", 8), ("reaper", 9)):
            self.assertEqual((choices[key].kind, choices[key].cost), ("assault", price))

    def test_lobby_latches_a_complete_deliberate_trio_before_the_next_map(self):
        choices, defaults = ui.catalog()[4:]
        front = UI[ui.FRONT].decode("ascii")
        commit = front.split('menuDef { name "bw_room_trio"', 1)[1].split("menuDef", 1)[0]
        self.assertIn(ui.accept_trio(), commit)
        self.assertNotIn("buy_", commit)
        self.assertIn(ui.match_menu.EDITING, ui.chosen_trio())
        self.assertIn('open "bw_room_trio"', ui.chosen_trio())
        self.assertNotIn("bw_room_trio", ui.refresh(choices))
        self.assertNotIn("bw_room_trio", ui.confirm_purchase(choices))
        for kind, trio in defaults.items():
            scene = ui.package(kind, choices, trio)
            self.assertNotIn("bw_room_trio", scene.split("itemDef", 1)[0])
            offers = sum(r.kind == kind for r in choices.values())
            # Both types of list have separate pointer and keyboard actions.
            self.assertEqual(scene.count('open "bw_room_trio";'), (2 if kind == "specialist" else 1) + 2 * offers)

    def test_prejoin_reward_preview_never_replays_a_purchase_after_restart(self):
        packet = UI[ui.PACKET].decode()
        live = ui.package_actions()
        self.assertIn('open "bw_balance";', live)
        self.assertIn('open "bw_balance";', packet)
        start = packet.index('scriptMenuResponse "package"')
        self.assertLess(packet.index(ui.ready_package()), start)
        self.assertLess(packet.index('scriptMenuResponse "buy_ims"'), start)
        self.assertIn('dvarint("bwu_prestige") == getplayerdata("prestige")', packet)
        self.assertLess(LINK.index("::publish();"), LINK.index('"bwh_ready", "1"'))
        choices, defaults = ui.catalog()[4:]
        for kind in ("assault", "support", "specialist"):
            scene = ui.package(kind, choices, defaults[kind])
            self.assertIn("Unlock selected rewards", scene)
            self.assertIn('localvarbool("bwCanUse")', scene.split('onEsc { ', 1)[1].split('close "self";', 1)[0])
            self.assertIn(ui.package_draft(), scene)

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
        self.assertIn("self thread weaponPromotion( id, required );", step)
        delivery = profiles.split("\nweaponPromotion( id, required )\n", 1)[1].split("\npromotionBadge", 1)[0]
        self.assertIn('::notice( "Weapon unlocked"', delivery)
        self.assertIn("::actionNotify( card );", delivery)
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
                end = scene.split("execKeyInt 166 {", 1)[1].split("onOpen", 1)[0]
                self.assertIn(f"setLocalVarInt bwTop {count-ui.VISIBLE_ROWS};", end)
                self.assertIn('setLocalVarInt bwListTarget ( localvarint("bwListNext") );', end)
                self.assertTrue(end.rstrip().endswith(f'setFocus "bw_offer_{last}"; }}'))
                self.assertEqual(scene.count('name "bw_scroll_down"'), 1)
                self.assertEqual(scene.count('name "bw_scroll_up"'), 1)
                seen = set()
                for top in range(count-ui.VISIBLE_ROWS+1):
                    visible = [i for i in range(count) if top <= i < top+ui.VISIBLE_ROWS]
                    self.assertEqual([30+20*i-20*top for i in visible], list(range(30,330,20)))
                    seen.update(visible)
                self.assertEqual(seen, set(range(count)))
            self.assertTrue(all(int(y) + int(h) <= 344 for _, y, _, h in entries))
            for key, *_ in entries:
                self.assertIn(ui.choose_reward(key, choices), scene)
            self.assertIn('disabled when ( localvarint("bwCount") != 3 || !localvarbool("bwCanUse") )', scene)
            self.assertNotIn("BOT WARFARE", scene)
