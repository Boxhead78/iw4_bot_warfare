"""Independent checks for the optional, locally built secondary package."""
from pathlib import Path
import math
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import arsenal_menu as menu
import arsenal_secondaries as side

BO = ("law72", "chinalake", "ballistic", "strela", "crossbow")
REMAINING = ("smaw", "fhj18", "m320", "xm25", "crossbow3", "ashield")


def fixture(keys):
    """Generated sentinels only. No engine data or player settings."""
    data = {k: b"original,row\r\n" for k in (
        "mp/bw_bling.csv", "mp/statstable.csv", "mp/splashtable.csv", "mp/bw_awards.csv")}
    data["scripts/mp/bw_feed.gsc"] = b"init()\n{\n}\n"
    data["localizedstrings/bw_arms.str"] = b"VERSION 1\nENDMARKER\n"
    for key in keys:
        item = side.ITEMS[key]
        fields = dict(displayName=item.label, gunModel="viewmodel_bw_" + key, worldModel="weapon_bw_" + key,
                      idleAnim="idle", fireAnim="shot", reloadAnim="reload", fireSound="fire",
                      fireSoundPlayer="owner", killIcon="kill", hudIcon="hud", clipSize=1)
        if key == "ashield":
            fields.update(weaponType="riotshield", playerAnimType="riotshield", weaponClass="rifle", meleeDamage=70,
                          adsFire=1, aimDownSight=0, clipOnly=0, fireTime=0,
                          meleeAnim="strike", meleeChargeAnim="run", meleeHitSound="hit",
                          meleeSwipeSound="swing", meleeSwipeSoundPlayer="swing_owner")
        if key in side.FORMS:
            fields.update(projectileModel="projectile_bw_" + key)
        if key == "knife2":
            fields.update(rocketModel="cartridge_bw_knife2")
        if key == "crossbow3":
            fields.update(clipSize=3, weaponType="grenade", projectileModel="projectile_bw_crossbow")
        if item.platform in ("stinger", "at4"):
            fields.update(guidedMissileType="Sidewinder", lockonSupported=1,
                          requireLockonToFire=int(item.platform == "stinger"), maxSteeringAccel=10000)
        if key == "chinalake":
            fields.update(boltAction=1, fireTime=1, rechamberTime=2.05)
        value = "WEAPONFILE" + "".join(f"\\{key}\\{val}" for key, val in fields.items())
        data["weapons/mp/" + side.raw_name(key)] = value.encode("ascii")
    return data


class SecondaryTests(unittest.TestCase):
    def test_base_menu_is_unmodified_without_a_local_kit(self):
        self.assertEqual(side.augment({}, []), {})
        self.assertEqual(menu.files(), menu.files(secondaries=()))
        front = menu.files()[menu.FRONT]
        self.assertNotIn(b"bw_list_rocket_secondary", front)
        for key in side.ITEMS:
            self.assertNotIn(f'name "bw_pick_{key}"'.encode(), front)

    def test_mounted_order_names_and_levels(self):
        self.assertEqual(side.LEDGER, BO + REMAINING)
        self.assertEqual(tuple(side.ITEMS), BO + REMAINING + ("smaw2", "knife2"))
        self.assertEqual([x.level for x in side.ITEMS.values()], [16, 27, 37, 44, 53, 62, 74, 84, 94, 68, 46, 62, 37])
        self.assertEqual(side.offered(reversed(BO)), BO)
        for invalid in [("law72", "law72"), ("missing",)]:
            with self.assertRaises(ValueError):
                menu.catalog(secondaries=invalid)
        for keys in [BO, BO + REMAINING, ("xm25",), side.ITEMS]:
            groups, names, _, levels, *_ = menu.catalog(secondaries=keys)
            self.assertEqual(set(side.ITEMS).intersection(names), set(keys))
            for key in keys:
                item = side.ITEMS[key]
                self.assertEqual(names[key], item.label)
                self.assertEqual(item.level, levels[key])
                self.assertEqual([name for name, guns in groups.items() if key in guns], [item.game])
                self.assertEqual(menu.parent(key), item.platform)
                self.assertEqual(menu.is_secondary(key), key != "ashield")

    def test_no_attachment_dialog_and_both_selection_paths(self):
        for keys in [BO, BO + REMAINING]:
            front = menu.files(secondaries=keys)[menu.FRONT].decode("ascii")
            self.assertIn("popup_cac_rocket_secondary", front)
            self.assertIn("bw_list_rocket_secondary", front)
            groups, names, _, levels, *_ = menu.catalog(secondaries=keys)
            self.assertEqual(side.category_list(menu.CATEGORIES, names)[side.MENU][0], side.NATIVE)
            for key in side.ITEMS:
                rows = [line for line in front.splitlines() if f'name "bw_pick_{key}"' in line]
                self.assertEqual(len(rows), 2 if key in keys else 0)
                # The wheel adapters relay focus to keyboard proxies.
                entries = [line for line in rows if "action {" in line]
                entries += [line for line in front.splitlines() if f'name "bw_key_bw_pick_{key}"' in line]
                self.assertEqual(len(entries), len(rows))
                for line in entries:
                    self.assertIn(menu.variant_ready(key, levels), line)
                    field, clear = ("p", "abv") if key == "ashield" else ("s", "cd")
                    self.assertIn(f'setDvar "bwe_{field}" "{key}"', line)
                    for token in clear:
                        self.assertIn(f'setDvar "bwe_{token}" "none"', line)
                    self.assertNotIn("menu_challenge_details", line)
                if entries:
                    self.assertEqual(sum(f'open "bw_commit_{field}"' in row for row in entries), 1)

    def test_mixed_launcher_list_keeps_one_scroll_range(self):
        for keys in [BO, BO + REMAINING]:
            front = menu.files(secondaries=keys)[menu.FRONT].decode("ascii")
            popup = front.split('name "popup_cac_rocket_secondary"', 1)[1].split("menuDef", 1)[0]
            self.assertIn("setLocalVarInt bwGunRows 9;", popup)
            self.assertIn("setLocalVarInt bwGunRows 15;", front)
            for key in (205, 206, 163, 164, 165, 166):
                self.assertEqual(popup.count(f"execKeyInt {key} "), 1)
            for item in ("up", "down"):
                self.assertIn(f'name "bw_scroll_{item}"', popup)
                self.assertIn(f'name "bw_key_bw_scroll_{item}"', popup)
            secondary = set(keys) & side.SECONDARY
            for key in secondary:
                self.assertIn(f'name "bw_key_bw_pick_{key}"', popup)
            self.assertNotIn("ashield", popup)
            self.assertEqual(popup.count("BW_HIT_CAC_SECONDARY_WEAPON("), 5)
            self.assertEqual(popup.count("BW_KEY_CAC_SECONDARY_WEAPON("), 5)
            self.assertIn(f"setLocalVarInt bwGunTop {len(secondary) + 5 - 9};", popup)

    def test_alternate_models_occupy_one_slot_in_both_lists(self):
        names = menu.catalog(secondaries=side.ITEMS)[1]
        front = menu.files(secondaries=side.ITEMS)[menu.FRONT].decode("ascii")
        for key, base in side.FORMS.items():
            self.assertEqual(side.ITEMS[key].level, side.ITEMS[base].level)
            self.assertEqual(side.ITEMS[key].platform, side.ITEMS[base].platform)
            self.assertNotIn(key, side.LEDGER)
            self.assertIn(base, side.LEDGER)
            self.assertEqual(side.choices(base, names), [base, key])
            self.assertEqual(front.count(f'name "bw_pick_{base}"'), 2)
            self.assertNotIn(f'name "bw_pick_{key}"', front)
            self.assertEqual(names[key], names[base])
            self.assertNotIn("bw_model_", front)
            self.assertNotIn("bw_design_", front)
            self.assertNotIn("Black Ops", front)
            self.assertNotIn("Modern Warfare 3", front)
            self.assertNotIn(" - BO II", front)
            rows = [line for line in front.splitlines() if f'name "bw_key_bw_pick_{base}"' in line]
            self.assertEqual(len(rows), 2)
            for row in rows:
                self.assertIn(f'setLocalVarString bwViewProgress "{base}";', row)
                self.assertNotIn(f'setLocalVarString bwViewProgress "{key}";', row)
                for choice in (key, base):
                    self.assertIn(f'setDvar "bwe_s" "{choice}";', row)
                    self.assertIn(f'setLocalVarString bwViewKey "{choice}";', row)
                self.assertIn('setDvar "bwe_c" "none";', row)
                self.assertIn('setDvar "bwe_d" "none";', row)
            self.assertIn('open "bw_commit_s";', "".join(rows))
            self.assertIn('close "bw_list_rocket_secondary";', "".join(rows))
            self.assertEqual(set(side.category_list({}, names)[side.MENU][1].split()),
                             set(side.LEDGER) - side.PRIMARY)
            with self.assertRaises(ValueError):
                menu.catalog(secondaries=(key,))

    def test_equipment_preview_and_commit_refer_to_the_same_version(self):
        for selected in (("smaw", "ballistic"), side.ITEMS):
            _, names, _, levels, _, _ = menu.catalog(secondaries=selected)
            for base, alt in (("smaw", "smaw2"), ("ballistic", "knife2")):
                default = "knife2" if base == "ballistic" and alt in selected else base
                self.assertEqual(side.preferred(base, names), default)
                other = base if default == alt else alt
                for inline in (False, True):
                    row = "".join(menu.variant_row(base, 0, names, levels, inline))
                    self.assertIn(menu.put("s", default), row)
                    self.assertIn(f'setLocalVarString bwViewKey "{default}";', row)
                    if alt not in selected:
                        self.assertNotIn(f'"{alt}"', row)
                        continue
                    active = f'{menu.KEYS["s"]} == "{other}"'
                    self.assertIn(menu.branch(active, menu.put("s", other), menu.put("s", default)), row)
                    self.assertIn(menu.branch(active, menu.variant_focus(other, names, levels),
                                              menu.variant_focus(default, names, levels)), row)
                    self.assertIn(menu.variant_ready(base, levels), row)

    def test_fresh_bot_choice_uses_the_same_body_as_the_weapon_row(self):
        items = (ROOT / "maps/mp/bots/_bw_secondary.gsc").read_text("ascii")
        mapping = items.split("preferredBody( id )", 1)[1].split("\n}", 1)[0]
        changes = dict(re.findall(r'if \( id == "(\w+)" \)\s+return "(\w+)";', mapping))
        self.assertIn("return id;", mapping)
        for key in side.LEDGER:
            self.assertEqual(changes.get(key, key), side.preferred(key, side.ITEMS))
        profile = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text("ascii")
        choose = profile.split("botChoice( index, normal )", 1)[1].split("\n}", 1)[0]
        self.assertIn("_bw_secondary::preferredBody( id )", choose)
        self.assertIn("level.bw_side[form].active", choose)
        self.assertIn("isdefined( weapon( form, normal ) )", choose)
        self.assertIn("::canEquip( form, index )", choose)
        self.assertIn("return id;", choose)
        self.assertNotIn('"_design"', choose)

    def test_server_uses_the_shared_sheet_but_shows_the_actual_model(self):
        gsc = (ROOT / "maps/mp/bots/_bw_secondary.gsc").read_text("ascii")
        ledger = (ROOT / "maps/mp/bots/_bw_challenges.gsc").read_text("ascii")
        for key, base in side.FORMS.items():
            self.assertIn(f'if ( id == "{key}" )\n\t\treturn "{base}";', gsc)
        self.assertIn('isdefined( ledger ) && ledger && record( id ) != id', gsc)
        self.assertIn("award.appearance = appearance;", ledger)
        self.assertIn('event.card = "bwgun_" + award.appearance', ledger)
        self.assertLess(ledger.index("id = maps\\mp\\bots\\_bw_secondary::record( id );"),
                        ledger.index("row = copyRecord( book.rows[id] );"))

    def test_staged_activation_preserves_the_progress_sheet(self):
        data = fixture(BO + REMAINING)
        before = data.copy()
        for keys in [BO, ("smaw", "xm25"), BO + REMAINING]:
            out = side.augment(data, keys)
            self.assertEqual(before, data)
            index = out["mp/bw_bling.csv"].decode("ascii").splitlines()
            self.assertEqual(index[1], "secondary," + "|".join(side.LEDGER))
            records = [row for row in index if row.startswith("side_")]
            self.assertEqual(len(records), 11)
            for row, key in zip(records, side.LEDGER, strict=True):
                item = side.ITEMS[key]
                self.assertEqual(row.split(","), [
                    "side_" + key, item.platform, str(item.level), item.label, item.game, str(int(key in keys))])
                self.assertEqual(f"card_bw_{key}".encode() in out["mp/statstable.csv"], key in keys)
                self.assertEqual(side.raw_name(key).encode() in out["scripts/mp/bw_feed.gsc"], key in keys)
            self.assertTrue(out["scripts/mp/bw_feed.gsc"].endswith(b"}\n"))
            self.assertTrue(out["localizedstrings/bw_arms.str"].endswith(b"ENDMARKER\n"))
            with self.assertRaises(ValueError):
                side.augment({**data, **out}, keys)

    def test_second_blade_is_optional_and_exclusive_to_the_left_hand(self):
        import build
        name = "maps/mp/bots/_bw_hand.gsc"
        self.assertIn(name, build.SOURCES)
        blade = (ROOT / name).read_text("ascii")
        profiles = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text("ascii")
        self.assertEqual(profiles.count(r"_bw_hand::setup();"), 1)
        self.assertEqual(profiles.count(r"_bw_hand::watch();"), 1)
        self.assertIn('0, "left_blades", 1 ) != "ballistic|knife2"', blade)
        self.assertIn('!level.bw_side[id].active', blade)
        self.assertLess(blade.index('"left_blades"'), blade.index("precachemodel("))
        self.assertEqual(blade.count('self attach( model, "tag_weapon_left", true );'), 1)
        self.assertEqual(blade.count('self detach( model, "tag_weapon_left" );'), 1)
        self.assertIn('self getattachmodelname( i ) == model &&', blade)
        self.assertIn('self getattachtagname( i ) == "tag_weapon_left"', blade)
        self.assertNotIn("detachall", blade.lower())
        self.assertNotIn("detachshield", blade.lower())
        self.assertNotIn("tag_shield", blade)
        self.assertNotIn('"weapon_switch_started"', blade)
        self.assertIn('self waittill_any( "weapon_change", "grenade_pullback", "death", "joined_spectators" );', blade)
        for event in ("weapon_change", "offhand_end", "death", "player_last_stand", "revive"):
            self.assertIn(f'"{event}"', blade)
        self.assertIn("!isalive( self ) || downed( self )", blade)
        self.assertIn("player.laststand", blade)
        self.assertIn("player.infinalstand", blade)

    def test_only_packs_with_separate_tips_control_the_loaded_blade(self):
        blade = (ROOT / "maps/mp/bots/_bw_hand.gsc").read_text("ascii")
        setup = blade.split("setup()", 1)[1].split("standChanges()", 1)[0]
        self.assertIn('0, "loaded_blades", 1 ) == "ballistic|knife2"', setup)
        self.assertLess(setup.index('0, "left_blades"'), setup.index('0, "loaded_blades"'))
        self.assertIn('if ( !separate )\n\t\t\tcontinue;', setup)
        self.assertLess(setup.index("!separate"), setup.index('tip = "weapon_bw_tip_" + id;'))
        self.assertLess(setup.index("precachemodel( tip )"), setup.index("level.bw_tips[gun] = tip;"))
        self.assertIn("isdefined( level.bw_tips ) && isdefined( level.bw_tips[gun] )", blade)
        self.assertIn("self thread followClip( gun, level.bw_tips[gun] );", blade)

    def test_only_the_right_blade_tracks_real_ammunition(self):
        blade = (ROOT / "maps/mp/bots/_bw_hand.gsc").read_text("ascii")
        clear = blade.split("clearBlade()\n{", 1)[1].split("untilSwitch()\n{", 1)[0]
        self.assertTrue(clear.lstrip().startswith("self clearTip();"))
        self.assertEqual(clear.count('self attach( tip, "tag_weapon_right", true );'), 1)
        self.assertEqual(clear.count('self detach( tip, "tag_weapon_right" );'), 1)
        self.assertIn('self getattachmodelname( i ) == tip && self getattachtagname( i ) == "tag_weapon_right"', clear)
        self.assertIn("if ( count >= 18 )", clear)
        monitor = clear.split("followClip( gun, tip )", 1)[1]
        self.assertIn('self endon( "bw_hand_changed" );', monitor)
        self.assertIn("isdefined( self.bw_handBlade ) && isalive( self ) && !downed( self )", monitor)
        self.assertIn("self getcurrentweapon() == gun && self hasweapon( gun )", monitor)
        self.assertIn("if ( self getweaponammoclip( gun ) <= 0 )", monitor)
        self.assertIn("else if ( !isdefined( self.bw_loadedTip ) )", monitor)
        self.assertNotIn("setweaponammo", monitor)
        self.assertNotIn("clearBlade()", monitor)

    def test_only_direct_secondary_hits_override_the_generic_impact_icon(self):
        display = (ROOT / "maps/mp/bots/_bw_display.gsc").read_text("ascii")
        branch = display.split("isdefined( level.bw_feed[id] )", 1)[1]
        source = (ROOT / "maps/mp/bots/_bw_secondary.gsc").read_text("ascii")
        cases = source.split("directImpact( id, method )", 1)[1].split("}", 1)[0]
        self.assertIn('method == "MOD_IMPACT" && (', cases)
        self.assertIn(r"if ( maps\mp\bots\_bw_secondary::directImpact( id, cause ) )", branch)
        ledger = (ROOT / "maps/mp/bots/_bw_challenges.gsc").read_text("ascii")
        allowed = ledger.split("method = data.sMeansOfDeath;", 1)[1].split("self credit(", 1)[0]
        self.assertIn(r"!maps\mp\bots\_bw_secondary::directImpact( id, method ) &&", allowed)
        self.assertIn('method != "MOD_PROJECTILE_SPLASH"', allowed)
        self.assertIn('if ( method != "MOD_MELEE" )', allowed)
        self.assertIn('record( id ) == "ballistic" && method == "MOD_MELEE"', allowed)
        self.assertNotIn("throwingknife", cases)
        expected = {key for key, item in side.ITEMS.items() if item.platform in ("m79", "usp")}
        self.assertEqual(len(expected), 7)
        self.assertCountEqual(re.findall(r'id == "([a-z0-9]+)"', cases), expected)
        self.assertEqual(display.count('"MOD_PROJECTILE"'), 1)
        self.assertLess(branch.index('cause = "MOD_PROJECTILE"'), branch.index("weapon = level.bw_feed[id]"))
        self.assertLess(branch.index("weapon = level.bw_feed[id]"), branch.index("obituary( victim, attacker, weapon, cause )"))
        routes = side.augment(fixture(expected), expected)["scripts/mp/bw_feed.gsc"].decode("ascii")
        for key in expected:
            self.assertIn(f'level.bw_feed["{key}"] = "{side.raw_name(key)}";', routes)

    def test_reject_incomplete_or_incorrect_models_and_guidance(self):
        with self.assertRaises(KeyError):
            side.augment(fixture(BO), (*BO, "xm25"))
        for key, old, bad in [
            ("law72", "viewmodel_bw_law72", "viewmodel_at4"),
            ("strela", "weapon_bw_strela", "weapon_stinger"),
            ("strela", "maxSteeringAccel\\10000", "maxSteeringAccel\\0"),
            ("law72", "maxSteeringAccel\\10000", f"maxSteeringAccel\\{math.nan}"),
            ("law72", "requireLockonToFire\\0", "requireLockonToFire\\1"),
            ("chinalake", "rechamberTime\\2.05", "rechamberTime\\0"),
            ("ballistic", "fireSoundPlayer\\owner", "fireSoundPlayer\\"),
            ("crossbow", "clipSize\\1", "clipSize\\0"),
            ("crossbow3", "clipSize\\3", "clipSize\\1"),
            ("crossbow3", "projectile_bw_crossbow", "grenade"),
            ("knife2", "projectile_bw_knife2", "projectile_bw_ballistic"),
            ("knife2", "cartridge_bw_knife2", "projectile_bw_knife2"),
            ("smaw2", "projectile_bw_smaw2", "projectile_bw_smaw"),
            ("ashield", "meleeDamage\\70", "meleeDamage\\0"),
            ("ashield", "adsFire\\1", "adsFire\\0"),
            ("ashield", "weaponClass\\rifle", "weaponClass\\item"),
            ("ashield", "meleeSwipeSoundPlayer\\swing_owner", "meleeSwipeSoundPlayer\\"),
        ]:
            data = fixture(side.ITEMS)
            entry = "weapons/mp/" + side.raw_name(key)
            self.assertIn(old.encode(), data[entry])
            data[entry] = data[entry].replace(old.encode(), bad.encode())
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                side.augment(data, side.ITEMS)

    def test_shield_category_does_not_displace_native_weapon(self):
        for keys in [("ashield",), side.ITEMS]:
            front = menu.files(secondaries=keys)[menu.FRONT].decode("ascii")
            self.assertIn('name "bw_list_shield_primary"', front)
            popup = front.split('name "popup_cac_shield_primary"', 1)[1].split("menuDef", 1)[0]
            self.assertIn('name "cac_weapon_riotshield"', popup)
            self.assertIn('open "bw_native_shield"', popup)
            self.assertIn('name "bw_pick_ashield"', popup)
            self.assertIn('open "bw_commit_p"', popup)
            self.assertNotIn("bw_commit_s", popup)
            self.assertNotIn("bw_paint", popup)
            self.assertIn(">= 46", popup)
        alone = menu.files(secondaries=["ashield"])[menu.FRONT].decode("ascii")
        self.assertNotIn('name "bw_list_rocket_secondary"', alone)

    def test_native_shield_requires_an_exact_local_source(self):
        with self.assertRaises(ValueError):
            side.shield_picker(b'open "bw_native_shield";', b"foreign")

    def test_promotion_cards_use_the_client_menu_and_current_rank_table(self):
        for keys in [BO, ("smaw", "smaw2"), side.ITEMS]:
            levels = menu.catalog(secondaries=keys)[3]
            ranks, splashes, strings = side.promotion_rows(levels)
            expected = {"bw_view_" + k: str(v) for k, v in levels.items() if k not in side.FORMS}
            self.assertEqual(ranks[:2], ["bw_grade_0,,BW_ARM_LEVEL_0", "bw_grade_1,,BW_ARM_LEVEL_1"])
            level_rows = [line.split(",") for line in ranks if line.startswith("bw_view_")]
            self.assertEqual({name: level for name, level, *_ in level_rows}, expected)
            self.assertEqual(len(expected), 92 + len(set(keys) - side.FORMS.keys()))
            for name, _, ref, table, english, german in level_rows:
                self.assertEqual((ref, table, english, german),
                                 (name, "mp/bw_bling.csv", "bw_grade_0", "bw_grade_1"))
            primaries = menu.arsenal_profiles.PROFILES.keys() - menu.SECONDARY
            slots = {i for i, count in enumerate(menu.arsenal_finishes.TARGETS) if count > 0}
            finish_rows = [line.split(",") for line in ranks if line.startswith("bw_skin_")]
            self.assertEqual(len(primaries) * len(slots), len(finish_rows))
            self.assertEqual({(ref, slot) for _, _, ref, _, slot, _ in finish_rows},
                             {("bw_view_" + k, str(i)) for k in primaries for i in slots})
            for name, level, ref, table, slot, german in finish_rows:
                self.assertEqual((level, table, german), ("", "mp/camoTable.csv", slot))
                self.assertEqual(name, f"bw_skin_{ref.removeprefix('bw_view_')}_{slot}")
            self.assertEqual(len(expected) + len(finish_rows), len(splashes))
            for mapping, row in zip(ranks[2:], splashes, strict=True):
                name = mapping.split(",")[0]
                cells = row.split(",")
                self.assertEqual(cells[:4], [name, "", "", ""])
                self.assertEqual(cells[9:], ["", "", "bw_weaponlevel"])
            data = side.augment(fixture(keys), keys)
            for path, additions in (("mp/splashtable.csv", splashes), ("mp/bw_bling.csv", ranks)):
                actual = data[path].decode("ascii").splitlines()
                self.assertEqual(actual[-len(additions):], additions)
            labels = data["localizedstrings/bw_arms.str"].decode("ascii").splitlines()
            for word in strings:
                self.assertIn(word, labels)
        package = menu.files(secondaries=side.ITEMS)
        self.assertIn(side.promotion_menu().encode("ascii"), package[menu.MATCH])
        self.assertEqual(sum(b.count(b'name "bw_weaponlevel"') for b in package.values()), 1)
        self.assertEqual(sum(b.count(b'name "bw_unlock"') for b in package.values()), 1)
        self.assertNotIn(b'name "bw_unlock"', package[menu.MATCH])
        self.assertNotIn(b'name "bw_weaponlevel"', menu.files()[menu.MATCH])
        splash = side.promotion_menu()
        self.assertIn("splashrownum(0)", splash)
        self.assertEqual(splash.count('visible when ( tablelookupbyrow("mp/splashTable.csv", '
                                      'splashrownum(0), 11) == "bw_weaponlevel" )'), 3)
        self.assertIn("mp/camoTable.csv", splash)
        self.assertIn("exp material", splash)
        self.assertIn("84 42", splash)
        self.assertEqual(splash.count("itemDef"), 3)
        self.assertEqual(splash.count("decodeEffect"), 2)
        self.assertNotIn("setDvar", splash)
        for levels in ({}, {"a": 0}, {"a": 101}, {"wrong,": 15}, {"knife2": 1},
                       {"knife2": 40, "ballistic": 37}):
            with self.assertRaises(ValueError):
                side.promotion_rows(levels)

    def test_notifications_keep_separate_weapon_ids(self):
        pairs = side.augment(fixture(side.ITEMS), side.ITEMS)
        notice = pairs["mp/splashtable.csv"].decode("ascii").splitlines()[1:]
        tasks = pairs["mp/bw_awards.csv"].decode("ascii").splitlines()[1:]
        tags = {line.partition(",")[0] for line in notice}
        self.assertEqual(len(tags), len(notice))
        self.assertEqual({tag for tag in tags if tag.startswith("bwgun_")},
                         {line.partition(",")[0] for line in tasks})
        for row in tasks:
            name, _, weapon, _, reference, *_ = row.split(",")
            key = name.split("_")[1]
            self.assertEqual(weapon, "BW_WEAPON_" + key.upper())
            if key == "ashield":
                self.assertEqual(reference, "ch_shieldvet")
                self.assertIn(name, {"bwgun_ashield_m1", "bwgun_ashield_m2", "bwgun_ashield_m3"})
            else:
                self.assertTrue(reference.endswith("_" + side.ITEMS[key].platform))
            self.assertEqual("BW_GOAL_AIRCRAFT" in row, side.ITEMS[key].platform == "stinger")
            if "HEADSHOTS" in row:
                self.assertIn(key, ("ballistic", "knife2"))
