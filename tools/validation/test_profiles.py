"""Independent checks for class UI, generated weapons and packaging."""
from collections import Counter
import csv
import itertools
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import arsenal_menu as ui
import arsenal_profiles as guns
import build
import menu_layout

LEVELS = {"m4classic": 14, "m16classic": 48, "fulluzi": 54, "famasauto": 6, "mp5compact": 10, "m4commando": 18, "vectorfast": 28,
          "scar30": 40, "falauto": 52, "augrifle": 62, "scar556": 68,
          "tavorcqb": 76, "acr68": 82, "mp932": 88, "m14ebr": 92, "m14classic": 39, "m21classic": 61, "service": 9, "g3": 45, "m1216": 98, "ksg": 82, "hs10": 72, "olympia": 56, "s12": 40, "ksg12": 32, "usas12": 26, "hamr": 94, "stoner63": 86, "lsat": 76, "mk46": 70, "pkp": 58, "m60": 52, "mg36": 44, "qbb": 38, "mk48": 28, "rpk": 20, "hk21": 8, "xpr50": 96, "dsr50": 84, "rsass": 74, "msr": 60, "svuas": 48, "as50": 34, "ballista": 24, "psg1": 12, "g11": 99, "an94": 95, "m8a1": 91, "smr": 89, "cm901": 83, "galil": 77, "type95": 75, "fad": 71, "swat556": 53, "type25": 33, "enfield": 29, "m27": 7, "fmg9": 81, "kap40": 65, "b23r": 53, "executioner": 85, "mp412": 57, "python": 37, "tac45": 25, "fiveseven": 49, "p99": 17, "cz75": 63, "makarov": 13, "asp": 5, "chicom": 43, "pdw57": 31, "evo": 41, "pp90m1": 35, "spectre": 27, "kiparis": 19, "mpl": 11, "msmc": 69, "pm63": 59, "mac11": 51, "pm9": 73, "mp7": 93, "l96a1": 55, "r870": 47, "stakeout": 23, "l118a": 15, "r700": 87, "w1200": 67,
          "m249saw": 79, "m60e4": 61, "skorpion": 39, "mp44": 97, "g36c": 21}
PARENTS = {"m16": 46, "famas": 1, "m4": 1, "mp5k": 1, "uzi": 50, "p90": 26, "scar": 8, "kriss": 12, "tavor": 22, "fal": 32,
           "aug": 36, "masada": 56, "m21": 72, "tmp": 74, "usp": 1, "m240": 64, "rpd": 1,
           "spas12": 1, "cheytac": 1, "beretta": 54, "glock": 24, "coltanaconda": 30, "beretta393": 44,
           "barrett": 1, "wa2000": 42, "sa80": 1, "ranger": 48, "m1014": 66, "aa12": 20}
PROFILE = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text(encoding="ascii")
LINK = (ROOT / "maps/mp/bots/_bw_classlink.gsc").read_text(encoding="ascii")
UI = ui.files()


class ProfileTests(unittest.TestCase):
    def test_pump_and_bolt_trigger_windows_use_the_issued_weapon(self):
        part = PROFILE.split("manualCycle( name )", 1)[1].split("\n}", 1)[0]
        rows = re.findall(r'case "bw(\w+)": return (\d+);', part)
        expected = {key: p.interval + p.cycle_ms for key, p in guns.PROFILES.items() if p.cycle_ms}
        self.assertEqual(len(expected), len(rows))
        self.assertEqual({name: int(ms) for name, ms in rows}, expected)
        stock = re.findall(r'case "(?!bw)(\w+)": return (\d+);', part)
        self.assertEqual(dict(stock), {
            "spas12": "1100", "cheytac": "1000", "m40a3": "1000", "model1887": "1500",
        })
        self.assertIn('"_akimbo_"', part)
        for key, p in guns.PROFILES.items():
            for pair in guns.variants(p):
                w = guns.definition(p, pair)
                if key not in expected:
                    self.assertFalse(w.get("boltAction"), key)
                else:
                    self.assertEqual(w["boltAction"], 1)
                    self.assertEqual(round(1000 * (w["fireTime"] + w["rechamberTime"])), expected[key])

    def test_bot_triggers_match_every_weapon_definition(self):
        rules = PROFILE.split("automatic( id )", 1)[1].split("}", 1)[0]
        tapped = set(re.findall(r'id != "([^"]+)"', rules))
        platforms = set(re.findall(r'gun != "([^"]+)"', rules))
        self.assertIn("gun = base( id );", rules)
        tapped.update(key for key, gun in guns.PROFILES.items() if gun.platform in platforms)
        self.assertEqual(tapped, {key for key, gun in guns.PROFILES.items()
                                  if guns.definition(gun, ())["fireType"] != "Full Auto"})
        reduced = {key: "3-Round Burst" for key in ("chicom", "b23r", "type95", "swat556", "g11", "m16classic")}
        reduced["m8a1"] = reduced["m1216"] = "4-Round Burst"
        for key, gun in guns.PROFILES.items():
            for variant in guns.variants(gun):
                self.assertEqual(guns.definition(gun, variant)["fireType"],
                                 reduced.get(key, "Single Shot" if key in tapped else "Full Auto"))

    def test_rifle_action_does_not_change_mastery(self):
        for key in ("galil", "an94"):
            info = guns.PROFILES[key]
            self.assertEqual(info.platform, "scar")
            for parts in guns.variants(info):
                row = guns.definition(info, parts)
                self.assertEqual(row["reloadAnim"], "viewmodel_ak47_tac_reload")
                for stance in ("hip", "ads"):
                    window = stance + "GunKickReducedKick"
                    self.assertEqual(row.get(window + "Bullets", 0), 2 if key == "an94" else 0)
                    self.assertEqual(row.get(window + "Percent", 0), 46 if key == "an94" else 0)
        fixed = guns.PROFILES["g11"]
        self.assertEqual(guns.definition(fixed, ())["reloadAnim"], "viewmodel_p90_reload")
        self.assertEqual(set(guns.variants(fixed)), {(), ("fmj",), ("reflex",), ("fmj", "reflex")})
        self.assertIn('if ( id == "g11" )\n\t\treturn item == "fmj" || item == "none" || item == "reflex";', PROFILE)

    def test_unlock_schedule(self):
        _, _, _, levels, _, _ = ui.catalog()
        self.assertEqual(levels, LEVELS)
        self.assertEqual(set(guns.PROFILES), set(levels))
        for key, level in levels.items():
            parent = guns.PROFILES[key].platform
            self.assertGreater(level, PARENTS[parent])
            self.assertIn(f'case "{key}": return "{parent}";', PROFILE)
            self.assertIn(ui.gun_level(key, levels).encode(), UI[ui.FRONT])
        self.assertIn("getrankinfominxp( required - 1 )", PROFILE)
        self.assertIn('self scripts\\mp\\bw_arsenal::canEquip( id, index )', PROFILE)
        self.assertNotIn("setplayerdata(", (LINK + PROFILE).lower())

    def test_multiplayer_coverage_only_counts_real_menu_options(self):
        base_groups, base_names, _, _, _, _ = ui.catalog()
        groups, names, _, levels, _, _ = ui.catalog(secondaries=ui.special.ITEMS)
        self.assertEqual(set(names) - set(base_names), set(ui.special.ITEMS))
        self.assertEqual(set(base_names) & ui.special.ITEMS.keys(), set())
        self.assertEqual(len(names) - len(ui.special.FORMS), 144)
        self.assertIn("riotshield", base_groups["bo2"])
        self.assertNotIn("riotshield", groups["bo2"])
        self.assertIn("riotshield", groups["mw3"])
        with (ROOT / "docs/validation/weapon_coverage.csv").open(newline="", encoding="ascii") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len({(r["game"], r["reference"]) for r in rows}), len(rows))
        self.assertEqual(Counter(r["game"] for r in rows if r["reference"]),
                         {"mw1": 26, "bo1": 42, "bo2": 39, "mw3": 50})
        # The original perk launcher and the additional Raffica are not primary
        # or secondary selections in the reference lineups for these two groups.
        self.assertEqual({(r["game"], r["option"]) for r in rows if not r["reference"]},
                         {("mw1", "rpg"), ("bo2", "beretta393")})
        shown = set()
        ranks = dict(levels)
        for row in rows:
            status = row["status"]
            self.assertIn(status, {"open", "profile", "mounted", "related", "extra", "authored", "optional"})
            self.assertEqual(status == "optional", row["option"] in ui.special.ITEMS)
            if status == "optional":
                self.assertEqual(ui.special.ITEMS[row["option"]].game, row["game"])
                self.assertNotIn(row["option"], base_names)
            self.assertEqual(status == "extra", not row["reference"])
            self.assertEqual(status == "open", not row["option"])
            if status == "authored":
                model = guns.PROFILES[row["option"]].view
                self.assertIn(model, ui.strike_assets.INVENTORY)
                self.assertEqual(model, "bw_" + row["option"])
            if status in ("mounted", "profile"):
                self.assertEqual(status == "profile", row["option"] in guns.PROFILES)
            for key, name, level in (("option", "menu_name", "level"),
                                     ("alternative", "alternative_name", "alternative_level")):
                weapon = row[key]
                if not weapon:
                    self.assertFalse(row[name] or row[level])
                    continue
                self.assertNotEqual(status, "open")
                self.assertEqual(names[weapon], row[name])
                rank = int(row[level])
                self.assertTrue(1 <= rank <= 100)
                self.assertEqual(ranks.setdefault(weapon, rank), rank)
                pair = (row["game"], weapon)
                self.assertNotIn(pair, shown)
                shown.add(pair)
        self.assertEqual(shown, {(game, key) for game, items in groups.items() for key in items})
        self.assertEqual(set(ranks), set(names))

    def test_mk14_keeps_one_optic_and_the_selected_accessories(self):
        info = guns.PROFILES["m14ebr"]
        kits = set(guns.variants(info, extended=True))
        self.assertIn(("heartbeat", "silencer"), kits)
        self.assertIn(("heartbeat", "thermal"), kits)
        self.assertEqual(len(kits), 16)
        for mounts in kits:
            with self.subTest(mounts=mounts):
                tags = guns.definition(info, mounts)["hideTags"].splitlines()
                expected = {"tag_acog_2" if "thermal" in mounts else "tag_thermal_scope"}
                if "heartbeat" not in mounts:
                    expected.update(("tag_heartbeat", "tag_motion_tracker"))
                for item in ("silencer", "xmags"):
                    if item not in mounts:
                        expected.add("tag_" + item)
                self.assertCountEqual(tags, expected)

    def test_both_magazines_follow_the_fal_exchange(self):
        for key in ("g3", "hk21", "mp44", "falauto", "m14classic"):
            info = guns.PROFILES[key]
            self.assertEqual(info.animation, "fal")
            for mounts in guns.variants(info, extended=True):
                hidden = guns.definition(info, mounts)["hideTags"].splitlines()
                self.assertEqual("tag_xmags" in hidden, "xmags" not in mounts)
                self.assertEqual("tag_xmags_02" in hidden, "xmags" not in mounts)
                self.assertEqual("tag_box_feed_02" in hidden, key == "hk21" and "xmags" in mounts)
                self.assertLessEqual(len(hidden), 10)

    def test_stowed_and_deployed_aug_grips_are_exclusive(self):
        info = guns.PROFILES["augrifle"]
        for mounts in guns.variants(info, extended=True):
            fields = guns.definition(info, mounts)
            hidden = set(fields["hideTags"].splitlines())
            self.assertEqual("tag_foregrip" in hidden, "grip" not in mounts)
            self.assertEqual("tag_grip_folded" in hidden, "grip" in mounts)
            self.assertEqual("_grip_" in fields["idleAnim"], "grip" in mounts)
            self.assertLessEqual(len(hidden), 10)

    def test_every_configuration_is_unique_and_well_formed(self):
        files = guns.weapon_files()
        self.assertEqual(len(files), 1111)
        self.assertEqual(files, guns.weapon_files())
        for path, raw in files.items():
            name = Path(path).name
            self.assertRegex(path, r"^weapons/mp/[a-z0-9_]{1,60}_mp$")
            fields = raw.decode("ascii").split("\\")
            self.assertEqual(fields[0], "WEAPONFILE")
            self.assertEqual(len(fields) % 2, 1)
            self.assertEqual(len(fields[1::2]), len(set(fields[1::2])))
            values = dict(zip(fields[1::2], fields[2::2]))
            parent, first, second, key, suffix = name.split("_")
            self.assertEqual(suffix, "mp")
            info = guns.PROFILES[key.removeprefix("bw")]
            self.assertEqual(info.platform, parent)
            self.assertEqual(info.label, values["displayName"])
            chosen = [f for f in (first, second) if f != "none"]
            self.assertEqual(chosen, sorted(set(chosen)))
            self.assertLessEqual(len(set(chosen) & guns.OPTICS.keys()), 1)
            self.assertNotEqual(values["fireSoundPlayer"], "")
            self.assertTrue(values["adsFireAnim"])
            self.assertTrue(values["reloadEmptyAnim"])
            interval = round(info.interval * 0.83) if "rof" in chosen else info.interval
            self.assertEqual(float(values["fireTime"]), interval / 1000)
            self.assertEqual(values.get("motionTracker") == "1", "heartbeat" in chosen)
            self.assertEqual(values.get("thermalScope") == "1", "thermal" in chosen)
            tags = values["hideTags"].splitlines()
            if "heartbeat" in guns.profile_options(info):
                self.assertEqual("tag_heartbeat" not in tags, "heartbeat" in chosen)
            if "thermal" in guns.profile_options(info):
                self.assertEqual("tag_thermal_scope" not in tags, "thermal" in chosen)
            if info.platform == "aug":
                self.assertEqual("tag_foregrip" not in tags, "grip" in chosen)
                self.assertEqual("aug_grip_" in values["fireAnim"], "grip" in chosen)
            if "thermal" in chosen:
                for suffix in ("", "LowRes", "EMP", "EMPLowRes"):
                    self.assertTrue(values["adsOverlayShader" + suffix])
                self.assertIn("thermal", values["adsUpAnim"])
                self.assertIn("thermal", values["adsDownAnim"])
                self.assertEqual(values["adsOverlayReticle"], "crosshair")
                self.assertEqual([values["adsZoom" + edge + "Frac"] for edge in ("In", "Out")], ["0", "0"])
                self.assertGreater(float(values["adsTransInTime"]), info.ads / 1000)
                self.assertLess(float(values["adsZoomFov"]), 33)
            baseline = guns.definition(info, ())["adsViewKickPitchMax"]
            vertical = float(values["adsViewKickPitchMax"])
            self.assertEqual(vertical < baseline, "grip" in chosen)
            self.assertEqual(vertical > baseline, "rof" in chosen)
            self.assertGreater(float(values["reloadTime"]), float(values["reloadAddTime"]))
            extended = {"l96a1": 10, "r870": 11, "msmc": 40, "evo": 42, "pdw57": 65, "chicom": 48,
                        "tac45": 14, "kap40": 20, "b23r": 21, "m27": 40, "type25": 40, "swat556": 39,
                        "galil": 50, "smr": 26, "m8a1": 40, "an94": 40, "psg1": 10, "as50": 10,
                        "msr": 10, "hk21": 60, "rpk": 80, "mk48": 135, "qbb": 100, "falauto": 34,
                        "m60": 200, "lsat": 135, "stoner63": 60, "hamr": 100,
                        "ksg": 20, "ksg12": 16, "s12": 14, "m1216": 20}.get(key.removeprefix("bw"), info.magazine * 3 // 2)
            self.assertEqual(int(values["clipSize"]), extended if "xmags" in chosen else info.magazine)
            self.assertEqual(int(values["silenced"]), int("silencer" in chosen))
            self.assertEqual(float(values["penetrateMultiplier"]) > 1, "fmj" in chosen)
            self.assertEqual("tag_silencer" in values["hideTags"],
                             parent not in {"coltanaconda", "ranger"} and key != "bwg11" and "silencer" not in chosen)

    def test_unlocks_and_extra_rewards_use_the_native_notice_queue(self):
        menu = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
        strikes = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
        block = menu.split("\nnotice( title", 1)[1].split("\nhint()", 1)[0]
        self.assertIn("maps\\mp\\gametypes\\_hud_message::notifyMessage( card )", block)
        self.assertIn('level endon( "game_ended" )', block)
        self.assertIn("isdefined( self.bw_replay )", block)
        self.assertNotIn("newclienthudelem", block.lower())
        self.assertIn("isstring( detail )", block)
        self.assertIn("card.duration = 3.5;", block)
        self.assertIn("card.duration = detail.size * 0.1 + 1.4;", block)
        self.assertIn('::notice( "Weapon unlocked"', PROFILE)
        self.assertIn('::notice( def.label + " ready"', strikes)
        self.assertIn('::notice( "Specialist Bonus"', strikes)
        self.assertIn("precacheshader( badge )", strikes)
        self.assertIn("now > last + 2", PROFILE)

    def test_confirmed_paint_awards_use_the_active_weapon_portrait(self):
        paint = (ROOT / "maps/mp/bots/_bw_paint.gsc").read_text(encoding="ascii")
        head = paint.split("\nheadshot( victim, id )\n", 1)[1]
        self.assertIn("if ( count != target( i ) )", head)
        self.assertIn("::paintPromotion( id, i );", head)
        self.assertIn('row = "bw_skin_" + id + "_" + slot;', PROFILE)
        self.assertIn("self presentCard( row, slot );", PROFILE)
        self.assertIn('tablelookupistring( "mp/camoTable.csv", 0, "" + slot, 2 )', PROFILE)
        self.assertNotIn("promotionBadge", head)

    def test_promotions_wait_for_a_live_empty_slot_in_unlock_order(self):
        card = PROFILE.split("\nweaponPromotion( id, required )\n", 1)[1].split("\npromotionBadge", 1)[0]
        self.assertIn('level endon( "game_ended" );', card)
        self.assertIn('self endon( "disconnect" );', card)
        self.assertNotIn('endon( "death"', card)
        self.assertIn("self.bw_weaponMail[self.bw_weaponMail.size] = card;", card)
        self.assertIn("card = self.bw_weaponMail[i];", card)
        self.assertIn("self.bw_weaponMail = undefined;", card)
        self.assertIn('self.sessionstate == "playing" && isalive( self )', card)
        self.assertIn("::isInKillcam()", card)
        self.assertIn("!isdefined( self.bw_replay )", card)
        self.assertLess(card.index("!self canReadPromotion() || isdefined( self.doingSplash[0] )"),
                        card.index("::actionNotify( card );"))
        self.assertIn("self.doingSplash[0] == card", card)
        self.assertIn("if ( gettime() - start >= 2000 )", card)
        self.assertNotIn("ShowHudSplash", card)
        self.assertNotIn("postGameChallenges", card)

    def test_weapon_promotions_reuse_wide_card_only_for_the_active_profile(self):
        preload = PROFILE.split("\npreload()\n", 1)[1].split("\npromotionBadge( id )", 1)[0]
        self.assertIn("if ( !isdefined( promotionRow( id ) ) )\n"
                      "\t\t\tprecacheshader( promotionBadge( id ) );", preload)
        self.assertIn('row = "bw_view_" + maps\\mp\\bots\\_bw_secondary::record( id );', PROFILE)
        self.assertIn('tablelookup( "mp/splashtable.csv", 0, row, 11 ) == "bw_weaponlevel"', PROFILE)
        self.assertIn("self thread weaponPromotion( id, required );", PROFILE)
        self.assertIn("card.name = row;", PROFILE)
        self.assertIn("::actionNotify( card );", PROFILE)
        self.assertIn('return "cardicon_gun_" + base( id );', PROFILE)
        self.assertIn('return "card_bw_" + id;', PROFILE)
        notices = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
        helper = notices.split("\nsizePortrait( card )", 1)[1].split("\nhint()", 1)[0]
        self.assertIn("self.doingSplash[0] == card", helper)
        self.assertIn("queued == card", helper)
        self.assertIn('getsubstr( badge, 0, 8 ) == "card_bw_"', notices)
        self.assertIn("setshader( card.iconName, 84, 42 )", helper)
        self.assertNotIn("newclienthudelem", helper.lower())
        card, = [line for line in PROFILE.splitlines() if '::notice( "Weapon unlocked"' in line]
        self.assertIn("promotionBadge( id ), true", card)

    def test_kit_switch_is_reversible(self):
        self.assertLess(PROFILE.index("self giveweapon( replacement"), PROFILE.index("self takeweapon( old"))
        self.assertLess(PROFILE.index("!self hasweapon( replacement"), PROFILE.index("self takeweapon( old"))
        self.assertIn("if ( old != issued )", PROFILE)
        self.assertIn("self setspawnweapon( replacement )", PROFILE)
        self.assertIn("self.secondaryweapon = replacement;", PROFILE)
        self.assertIn("self issueSlot( index, 1, self.secondaryweapon", PROFILE)
        self.assertIn('self.isSniper = ( weaponclass( replacement ) == "sniper" );', PROFILE)

    def test_map_team_and_ghillie_precede_the_weapon_models(self):
        startup, issue = PROFILE.split("\nrosterAndWeapons()\n", 1)
        self.assertIn(
            r"replacefunc( maps\mp\gametypes\_teams::setPlayerModels, ::rosterAndWeapons );",
            startup,
        )
        self.assertNotIn("preload();", startup)
        loading = issue.split("\npreload()\n", 1)[0]
        self.assertIn('strtok( "allies,axis", "," )', loading)
        calls = [
            r"maps\mp\gametypes\_teams::setTeamModels( side, game[side] );",
            r'maps\mp\gametypes\_teams::setGhillieModels( getmapcustom( "environment" ) );',
            "if ( !isdefined( level.bw_weaponCacheReady ) )",
            "reserveControllers();",
            "preload();",
            "level.bw_weaponCacheReady = true;",
        ]
        offsets = [loading.index(call) for call in calls]
        self.assertEqual(offsets, sorted(offsets))
        self.assertNotRegex(loading, r"\b(?:wait\w*|thread)\b")
        self.assertNotIn("mp_rust", loading)
        self.assertNotIn("viewhands_", loading)

    def test_standard_inventory_keeps_every_single_and_only_registered_pairs(self):
        full, regular = guns.weapon_files(), guns.weapon_files(extended=False)
        self.assertLessEqual(len(regular), guns.STANDARD_LIMIT)
        self.assertLess(set(regular), set(full))
        for name, body in regular.items():
            self.assertEqual(full[name], body)
        for large in (True, False):
            names = set(full if large else regular)
            contents = guns.pairing_table(extended=large).decode("ascii").splitlines()
            self.assertEqual(contents.pop(0), "mode,expanded" if large else "mode,standard")
            expected = set()
            for key, info in guns.PROFILES.items():
                options = set(guns.profile_options(info))
                partners = set()
                for selected in guns.variants(info):
                    filename = "weapons/mp/" + guns.weapon_name(key, selected)
                    if len(selected) < 2:
                        self.assertIn(filename, names)
                    elif filename in names:
                        a, b = selected
                        partners.update(selected)
                        expected.update((f"{key}_{a}_{b},1", f"{key}_{b}_{a},1"))
                if len(options) > 1:
                    self.assertEqual(partners, options, key)
            self.assertEqual(Counter(contents), Counter(expected))
        self.assertIn("weapons/mp/scar_reflex_silencer_bwscar30_mp", regular)
        self.assertIn("weapons/mp/tavor_fmj_xmags_bwtype25_mp", regular)
        self.assertNotIn("weapons/mp/tavor_fmj_silencer_bwtype25_mp", regular)

    def test_selection_validation_and_preload_use_the_same_table(self):
        self.assertIn(f'tablelookup( "{guns.PAIR_TABLE}", 0,', PROFILE)
        self.assertIn("!registered( id, first, second )", PROFILE)
        self.assertIn("!registered( id, parts[i], parts[j] )", PROFILE)
        for path, keys, options in ui.mount_groups():
            body = ui.mounts(path, keys[0], options, ui.catalog()[2])
            self.assertEqual(guns.PAIR_TABLE in body, keys[0] in guns.PROFILES)
        serving = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
        for args in ("gun, first, option", "gun, first, second", "chosen.gun, chosen.attachment, chosen.second"):
            self.assertIn("::registered( " + args + " )", serving)

    def test_reserve_reward_controllers_before_weapon_variants(self):
        reserve = PROFILE.split("\nreserveControllers()\n", 1)[1].split("\n}", 1)[0]
        self.assertIn('tablelookup( "mp/killstreakTable.csv", 0, row, 12 )', reserve)
        self.assertIn("precacheitem( name );", reserve)
        for gun in ("heli_remote", "cobra_player_minigun", "ac130_105mm", "ac130_40mm", "ac130_25mm"):
            self.assertIn(f'precacheitem( "{gun}_mp" );', reserve)

    def test_map_preload_covers_the_exact_shared_weapon_namespace(self):
        setup, body = PROFILE.split("\npreload()\n", 1)
        self.assertIn("preload();", setup)
        preload = body.split("\noptic( item )")[0]
        self.assertEqual(preload.count("precacheitem( weapon("), 3)
        options, = re.findall(r'strtok\( "([\w,]+)", "," \)', preload)
        options = options.split(",")
        self.assertEqual(options, sorted(set(options)))
        self.assertIn(r'return maps\mp\bots\_bw_secondary::append( standardIDs() );', PROFILE)
        keys = re.search(r'standardIDs\(\)\n\{\n\s*return strtok\( "([\w,]+)"', PROFILE)[1].split(",")
        self.assertEqual(Counter(keys), Counter(guns.PROFILES.keys()))
        expected = set()
        for key in keys:
            parent = guns.PROFILES[key].platform
            available = {"silencer", "fmj", "xmags"}
            custom = guns.PROFILES[key].authored and guns.PROFILES[key].view not in guns.FULL_KITS
            if parent in {"coltanaconda", "ranger"}:
                available = {"fmj"}
            elif key == "g11":
                available = {"fmj", "reflex"}
            elif custom:
                if parent not in {"usp", "cheytac", "beretta", "barrett", "wa2000"}:
                    available.add("reflex")
            elif parent != "m21":
                available.update(("reflex", "eotech"))
            if parent != "tmp" and not custom:
                available.update(("thermal", "rof" if parent in {"mp5k", "kriss"} else "heartbeat"))
                if parent != "m21":
                    available.add("acog")
            if parent == "aug":
                available.add("grip")
            self.assertEqual(set(guns.profile_options(guns.PROFILES[key])), available)
            for count in range(3):
                for values in itertools.combinations(options, count):
                    sights = len(set(values) & {"acog", "eotech", "reflex", "thermal"})
                    if sights <= 1 and available.issuperset(values):
                        expected.add("weapons/mp/" + guns.weapon_name(key, values))
        self.assertEqual(expected, set(guns.weapon_files()))


class MenuTests(unittest.TestCase):
    def test_short_menus_navigate_rows_without_rebinding_scrolling_viewports(self):
        front = UI[ui.FRONT].decode("ascii")
        for key in ("class_editor", "editor", "primary", "secondary", "paint", "loadouts"):
            menu = front.split(f'menuDef {{ name "bw_{key}"', 1)[1].split("onOpen", 1)[0]
            self.assertIn('execKeyInt 205 { execNow "bwNextRow"; }', menu, key)
            self.assertIn('execKeyInt 206 { execNow "bwPrevRow"; }', menu, key)
        for key in ("list_assault_primary", "assault"):
            menu = front.split(f'menuDef {{ name "bw_{key}"', 1)[1].split("onOpen", 1)[0]
            self.assertEqual(menu.count("execKeyInt 205 "), 1)
            self.assertEqual(menu.count("execKeyInt 206 "), 1)
            self.assertNotIn("bwNextRow", menu)

    def test_packages_refresh_during_matches_and_no_ancestor_leaks_through(self):
        front = UI[ui.FRONT].decode("ascii")
        for key in ("assault", "support", "specialist"):
            scene = front.split(f'menuDef {{ name "bw_{key}"', 1)[1].split("menuDef", 1)[0]
            self.assertIn("fullscreen 0", scene)
            self.assertNotIn("fullscreen 1", scene)
            self.assertIn('background "mw2_main_background"', scene)
        picker = front.split('menuDef { name "bw_loadouts"', 1)[1].split("menuDef", 1)[0]
        self.assertIn('rect 0 116 640 208 4 1 popup', picker)
        self.assertIn('name "bw_back" rect -64 188', picker)
        for key in ("assault", "support", "specialist", "unlock"):
            self.assertIn(f'!menuisopen("bw_{key}")', picker)
        for key in ("class_editor", "editor"):
            scene = front.split(f'menuDef {{ name "bw_{key}"', 1)[1].split("menuDef", 1)[0]
            for weapon in guns.PROFILES:
                self.assertIn(f'!menuisopen("{ui.category_fit(weapon)}")', scene)
                self.assertIn(f'!menuisopen("bw_{"secondary" if weapon in ui.SECONDARY else "primary"}")', scene)
        for key in guns.PROFILES:
            self.assertIn(f'dvarint("bwn_{key}")', front)
            self.assertIn(f'setDvar "bwn_{key}" "0";', front)

    def test_native_placement_and_stats_do_not_duplicate_stock_weapons(self):
        front = UI[ui.FRONT].decode("ascii")
        for group in ui.TITLES:
            self.assertNotIn(f'menuDef {{ name "bw_{group}"', front)
        self.assertNotIn("bw_more_", front)
        self.assertNotIn("bw_extra_", front)
        self.assertNotIn("BOT WARFARE", front)
        for key in ("popup_callsign", "bw_primary", "bw_secondary", "bw_loadouts", "bw_editor"):
            self.assertEqual(front.count(f'menuDef {{ name "{key}"'), 1)
        for page in ("menu_playercard_title_popup", "menu_playercard_icon_popup", "menu_cas_popup",
                     "callsign_popup_preview", "bw_loadouts"):
            self.assertIn(f'open "{page}";', front)
        self.assertEqual(front.count('getplayerdata("killstreaks", 0)'),
                         front.count('getplayerdata("killstreaks", 2)'))
        for title, (stock, variants) in ui.CATEGORIES.items():
            screen = front.split(f'menuDef {{ name "popup_cac_{title}"', 1)[1].split("menuDef", 1)[0]
            self.assertIn("@MPUI_ACCURACY", screen)
            self.assertIn("@MPUI_MOBILITY", screen)
            self.assertIn('ui_mp/popup_cac_background.inc', screen)
            self.assertIn("ui_tabDepth", screen)
            self.assertLessEqual(screen.count("itemDef") + 3*len(stock.split()) + 32, 230)
            self.assertIn('"bw_view_" + localvarstring("ui_selected_ref")', screen)
            for column in range(22, 27):
                self.assertIn(f'localvarstring("ui_selected_ref"), {column})', screen)
            self.assertEqual(screen.count("exp rect w ( 1.2 * "), 10)
            self.assertNotIn(" RPM", screen)

    def test_native_tabs_remain_intact_when_going_back(self):
        front = UI[ui.FRONT].decode("ascii")

        def panel(key):
            return front.split(f'menuDef {{ name "{key}"', 1)[1].split('menuDef {', 1)[0]

        for category in ui.CATEGORIES:
            self.assertNotRegex(panel('popup_cac_' + category), r'setLocalVarString ui_tab[1-5]Name')
        checks = {ui.category_fit(key): 'dvarstring("bwe_caption")' for key in ui.arsenal_profiles.PROFILES}
        checks["bw_paint"] = '"@MENU_CAMO_CAPS"'
        for key, title in checks.items():
            body = panel(key)
            self.assertLess(body.index('setLocalVarInt ui_tabDepth'), body.index('setLocalVarString ui_tab'))
            self.assertIn(ui.STEP_OUT.rstrip(), body)
            for i in range(1, 6):
                self.assertIn(ui.branch(f'{ui.DEPTH} == {i}', f'setLocalVarString ui_tab{i}Name ( {title} );'), body)

    def test_scrolling_moves_native_and_custom_rows_in_the_same_window(self):
        front = UI[ui.FRONT].decode("ascii")
        window = ui.arsenal_preview.WINDOW
        for category, (stock, additions) in ui.CATEGORIES.items():
            name = "popup_cac_" + category
            popup = front.split(f'menuDef {{ name "{name}"', 1)[1].split('menuDef {', 1)[0]
            self.assertIn("setLocalVarInt bwGunTop 0;", popup)
            native = stock.split()
            order = sorted(native + additions.split(), key=ui.career.LEVELS.get)
            targets, start = ui.weapon_scroll(order, native, "s" if category.endswith("_secondary") else "p")
            self.assertIn(start, popup)
            for i, key in enumerate(order):
                if key not in native:
                    gate, position = ui.arsenal_preview.row_window(i)
                    self.assertEqual(popup.count(position), 2)
                    self.assertGreaterEqual(popup.count(gate), 2)
                    marker = f'tablelookup("mp/statstable.csv", 4, "bw_view_{key}", 7 + int('
                    self.assertEqual(popup.count(marker), 1)
                    self.assertIn(f'dvarint("bwn_{key}") == ', popup)
                for offset in range(max(0, i-window+1), min(i, max(0, len(order)-window))+1):
                    self.assertTrue(4 <= 4+20*(i-offset) <= 4+20*(window-1))
            self.assertEqual('name "bw_scroll_down"' in popup, len(order) > window)
            if len(order) <= window:
                continue
            for key, amount in ((205, 1), (206, -1), (163, window), (164, -window), (165, -100), (166, 100)):
                action = ui.move_focus(targets, "bwGunTop", window, amount)
                self.assertIn(f'execKeyInt {key} {{ {action} }}', popup)
                self.assertIn(f'setFocus "{targets[-1 if amount > 0 else 0]}";', action)
            self.assertEqual(len(set(targets)), len(order))

    def test_layout_checker_visits_all_screens_and_reserves_the_lock_column(self):
        fixed = list(menu_layout.fixed_text())
        pages = {sample.menu for sample in fixed}
        self.assertTrue({"bw_editor", "bw_loadouts", "bw_assault", "bw_support", "bw_specialist"} <= pages)
        self.assertTrue({"popup_callsign", "bw_primary", "bw_secondary"} <= pages)
        self.assertTrue({"popup_cac_" + key for key in ui.CATEGORIES} <= pages)
        entries = [item for item in fixed if item.menu == "popup_cac_assault_primary" and item.text == "Commando"]
        self.assertIn(158, [item.width for item in entries])
        self.assertTrue(all(item.width > 0 and item.height >= 48 * item.scale for item in fixed))
        cases = {sample.text for sample in menu_layout.quick_text()}
        self.assertIn("Select  Precision Airstrike", cases)
        self.assertIn("Deploy  Assault Drone", cases)
        self.assertIn("16-30 / 30", cases)
        sample = menu_layout.Sample("test", "AW", 3, .5, 15, 24)
        self.assertEqual(menu_layout.overflow(sample, {3: {"A": 10, "W": 20}}), 0)
        self.assertEqual(menu_layout.overflow(sample, {3: {"A": 10, "W": 24}}), 2)

    def test_profile_attachment_rows_share_only_matching_challenges(self):
        for name, keys, options in ui.mount_groups():
            if not name.startswith("bw_profile_fit_"):
                continue
            for key in keys:
                for option in options:
                    self.assertIsNotNone(ui.mount_task(key, option), (key, option))
                    self.assertEqual(ui.mount_task(key, option), ui.mount_task(keys[0], option))
        self.assertEqual(ui.mount_task("m249saw", "reflex")[:2], ("marksman", 2))
        self.assertEqual(ui.mount_task("m60e4", "fmj")[:2], ("marksman", 5))

    def test_native_categories_reach_each_profile_in_the_selected_class(self):
        front = UI[ui.FRONT].decode("ascii")
        offered = Counter()
        for key, (stock, names) in ui.CATEGORIES.items():
            screen = "popup_cac_" + key
            panel = front.split(f'menuDef {{ name "{screen}"', 1)[1].split("menuDef", 1)[0]
            self.assertIn('setLocalVarInt bwSlot ( localvarint("classIndex") ); open "bw_stage";', panel)
            order = sorted(stock.split() + names.split(), key=ui.career.LEVELS.get)
            pattern = r'CAC_(?:PRIMARY|SECONDARY)_WEAPON(?:_W_GOLD)?\((\d+),"(\w+)"\)'
            native = re.findall(r"^(?:BW_HIT_)?" + pattern, panel, re.M)
            keys = re.findall(r"^BW_KEY_" + pattern, panel, re.M)
            scrolled = len(order) > ui.arsenal_preview.WINDOW
            self.assertEqual(keys, native if scrolled else [])
            self.assertEqual([(int(i), k) for i, k in native], [(order.index(k), k) for k in order if k in stock.split()])
            self.assertEqual(re.findall(r'name "bw_pick_(\w+)"', panel), [k for k in order if k in names.split()])
            for gun in names.split():
                self.assertEqual(key.endswith("_secondary"), gun in ui.SECONDARY)
                row = next(line for line in panel.splitlines() if f'name "bw_pick_{gun}"' in line)
                self.assertIn(f'isitemunlocked("{ui.parent(gun)}")', row)
                index = order.index(gun)
                self.assertIn(f'rect -64 {4 + 20*index} {266 if scrolled else 336} 20 1 1', row)
                self.assertIn(ui.RANK, row)
                if scrolled:
                    self.assertIn(f'setFocus "bw_key_bw_pick_{gun}";', row)
                    self.assertIn(f"setLocalVarInt bwListTarget {index};", row)
                    row = next(line for line in panel.splitlines() if f'name "bw_key_bw_pick_{gun}"' in line)
                    self.assertIn('execKeyInt 200 { execNow "bwCheckRowHit list";', row)
                    self.assertEqual(row.count('execNow "bwCheckRowHit list";'), 1)
                    self.assertIn(f'localvarint("bwListTarget") == {index}', row)
                    self.assertEqual(row.count(f'open "{ui.category_fit(gun)}";'), 2)
                    self.assertIn(ui.RANK, row)
                self.assertIn(f'open "{ui.category_fit(gun)}";', row)
                self.assertIn('setDvar "bwe_inline" "1"', row)
                offered[gun] += 1
        self.assertEqual(offered, Counter(guns.PROFILES.keys()))

    def test_rifle_cards_describe_the_action_once(self):
        for key in ("falauto", "m4commando", "m4classic", "m16classic", "scar556"):
            action = "3-round burst" if key == "m16classic" else "Fully automatic"
            with self.subTest(key=key):
                note = ui.variant_note(key, {})
                self.assertTrue(note.startswith(action + ". "))
                details = note.split(". ", 1)[1]
                self.assertNotRegex(details.lower(), r"\b(?:auto|automatic|burst)\b")
                self.assertTrue(details.strip())

    def test_weapon_cards_agree_with_the_base_magazine_and_action(self):
        for key, info in guns.PROFILES.items():
            with self.subTest(key=key):
                note = ui.variant_note(key, {})
                action, details = note.split(". ", 1)
                self.assertNotRegex(details.lower(), r"\b(?:auto|automatic|bursts?)\b")
                for count in re.findall(r"(\d+)-round magazine", details):
                    self.assertEqual(int(count), info.magazine)
                if info.platform == "coltanaconda":
                    self.assertEqual(action, "Revolver")
                if info.burst:
                    self.assertEqual(action, f"{info.burst}-round burst")
        for key in ("ballistic", "knife2"):
            self.assertIn("Fires one blade", ui.variant_note(key, {}))

    def test_shotgun_cards_describe_the_action_once(self):
        for key, action in {"m1216": "4-round burst", "usas12": "Fully automatic",
                            "ksg": "Pump action", "ksg12": "Pump action", "s12": "Semi-automatic",
                            "hs10": "Semi-automatic", "olympia": "Over-under"}.items():
            note = ui.variant_note(key, {})
            self.assertTrue(note.startswith(action + ". "), key)
            self.assertEqual(note.count(action), 1)
        self.assertIn("slug", ui.variant_note("ksg", {}))
        self.assertIn("buckshot", ui.variant_note("ksg12", {}))
        self.assertNotIn("Semi-automatic", ui.variant_note("olympia", {}))

    def test_unlocked_and_locked_weapon_captions_keep_the_native_shadow(self):
        for builder in (ui.variant_card(), ui.weapon_card(("m4",))):
            captions = [row for row in builder if "rect -52 104 " in row]
            self.assertEqual(len(captions), 2)
            for item in captions:
                self.assertIn("textstyle 3", item)
                self.assertIn("forecolor .86 .86 .86 1", item)

    def test_weapon_preview_changes_with_focus_on_every_row(self):
        front = UI[ui.FRONT].decode("ascii")
        _, labels, _, levels, _, _ = ui.catalog()
        rows = [line for line in front.splitlines()
                if re.match(r'itemDef \{ name "(?:bw_key_)?bw_pick_', line) and "leaveFocus" in line]
        for gun in levels:
            locations = [line for line in rows if re.search(rf'name "(?:bw_key_)?bw_pick_{gun}"', line)]
            self.assertEqual(len(locations), 2)
            for row in locations:
                focus = row.split("onFocus {", 1)[1].split("leaveFocus", 1)[0]
                self.assertIn(f'setLocalVarString bwViewKey "{gun}";', focus)
                self.assertIn(f'setLocalVarString bwViewBase "{ui.parent(gun)}";', focus)
                self.assertIn(f'setLocalVarInt bwViewLevel ( {ui.gun_level(gun, levels)} );', focus)
                self.assertIn(f'setLocalVarString bwViewNote "{ui.variant_note(gun, labels)}";', focus)
        for key in ["bw_primary", "bw_secondary", *("bw_list_" + k for k in ui.MATCH_FAMILIES),
                    *("popup_cac_" + k for k in ui.CATEGORIES)]:
            panel = front.split(f'menuDef {{ name "{key}"', 1)[1].split("menuDef", 1)[0]
            self.assertEqual(panel.count('localvarstring("bwViewNote")'), 1)
            self.assertIn('localvarstring("ui_selected_ref") == localvarstring("bwViewKey")', panel)
            self.assertIn('localvarint("bwViewLevel") - 1, 17)', panel)

    def test_completed_weapon_saves_once_without_explicit_save_or_class_switch(self):
        front = UI[ui.FRONT].decode("ascii")

        def menu(name):
            return front.split(f'menuDef {{ name "{name}"', 1)[1].split('menuDef {', 1)[0]

        edit = menu("bw_editor")
        self.assertNotIn('name "bw_save"', front)
        self.assertNotIn("Save Class", front)
        self.assertIn('text "Select Class"', edit)
        self.assertIn(ui.accept_class(), edit.split('name "bw_key_bw_original"', 1)[1].split("itemDef", 1)[0])
        self.assertIn(ui.put("select", 0), ui.accept_class())
        self.assertEqual(ui.accept_class().count('open "bw_write";'), 1)
        self.assertIn(ui.stage(True), menu("bw_write"))
        for slot, picker in (("p", "bw_primary"), ("s", "bw_secondary")):
            restore = menu(picker).split('name "bw_key_bw_restore"', 1)[1].split('itemDef', 1)[0]
            self.assertEqual(restore.count(ui.accept_class()), 2)
            self.assertIn("execKeyInt 200", restore)
            self.assertEqual(menu(picker).count(ui.accept_class()), restore.count(ui.accept_class()))
            self.assertIn(ui.accept_class(), ui.finish_slot(slot))
            self.assertNotIn('bw_write', menu("bw_list_" + next(iter(ui.match_families(slot)))))
        for key in guns.PROFILES:
            actions = ui.transfer(key, "none", "none")
            if key in ui.SECONDARY:
                self.assertIn(ui.finish_slot("s"), actions)
            else:
                self.assertIn('open "bw_paint";', actions)
                self.assertNotIn("bw_write", actions)
        paint = [row for row in menu("bw_paint").splitlines() if ui.finish_slot("p") in row]
        self.assertEqual(len(paint), 9)
        for row in paint:
            click, rest = ui.arsenal_scroll.event(row, "execKeyInt 200")
            action, _ = ui.arsenal_scroll.event(rest, "action")
            self.assertEqual(click.count(ui.finish_slot("p")), 1)
            self.assertEqual(action.count(ui.finish_slot("p")), 1)
            self.assertIn(action, click)
        self.assertNotIn("bw_write", menu("bw_stage"))

    def test_in_match_weapon_families_fit_and_reach_every_profile(self):
        front = UI[ui.FRONT].decode("ascii")

        def menu(name):
            return front.split(f'menuDef {{ name "{name}"', 1)[1].split('menuDef {', 1)[0]

        observed = []
        self.assertEqual(set(ui.MATCH_FAMILIES), set(ui.CATEGORIES))
        for field in ("p", "s"):
            slot = "bw_primary" if field == "p" else "bw_secondary"
            picker = menu(slot)
            self.assertIn('name "bw_restore"', picker)
            for family, title in ui.match_families(field).items():
                name = "bw_list_" + family
                choices = menu(name)
                self.assertIn(f'open "{name}";', picker)
                self.assertIn(f'text "{title}"', picker)
                self.assertIn(f'!menuisopen("{name}")', picker)
                self.assertIn(f'!menuisopen("{name}")', menu("bw_editor"))
                self.assertIn(f'close "{name}";', ui.finish_slot(field))
                self.assertLessEqual(choices.count("itemDef") + 30, 246)
                keys = sorted(ui.CATEGORIES[family][1].split(), key=ui.career.LEVELS.get)
                self.assertEqual(re.findall(r'name "bw_pick_(\w+)"', choices), keys)
                self.assertEqual("bw_scroll_down" in choices, len(keys) > ui.arsenal_preview.WINDOW)
                for gun in keys:
                    self.assertIn(f'setFocus "bw_pick_{gun}";', choices)
                    self.assertIn(f'open "{ui.category_fit(gun)}";', choices)
                    observed.append(gun)
        self.assertEqual(sorted(observed), sorted(guns.PROFILES))

    def test_attachment_challenges_and_compatibility_are_independent(self):
        front = UI[ui.FRONT].decode("ascii")
        offered = ui.catalog()[2]
        self.assertEqual(set(ui.MOUNT_NOTES), set(offered) - {"none"})
        self.assertEqual(ui.mount_task("mp932", "xmags")[:2], ("marksman", 6))
        self.assertEqual(ui.mount_task("m14ebr", "fmj")[:2], ("marksman", 3))
        self.assertEqual(ui.mount_task("augrifle", "grip")[:2], ("marksman", 1))
        self.assertEqual(ui.mount_task("mp5compact", "thermal")[:2], ("acog", 1))
        self.assertEqual(ui.mount_task("scar556", "heartbeat")[:2], ("silencer", 1))
        self.assertIsNone(ui.mount_task("ak74u", "xmags"))
        for name, group, parts in ui.mount_groups():
            if group[0] not in guns.PROFILES:
                self.assertNotIn(f'menuDef {{ name "{name}"', front)
                continue
            block = front.split(f'menuDef {{ name "{name}"', 1)[1].split("menuDef", 1)[0]
            self.assertIn('tablelookup("mp/attachmentTable.csv", 4, localvarstring("bwPart"), 6)', block)
            self.assertIn('max(1, localvarint("bwGoal"))', block)
            self.assertEqual(block.count('text "Conflict"'), len(parts))
            for part in parts:
                label, = [line for line in block.splitlines() if f'name "bw_fit_{part}"' in line]
                self.assertIn(f'setFocus "bw_key_bw_fit_{part}";', label)
                row, = [line for line in block.splitlines() if f'name "bw_key_bw_fit_{part}"' in line]
                self.assertIn("execKeyInt 200", row)
                for gun in group:
                    # Some mounted IW4x additions have no tier table.
                    task = ui.mount_task(gun, part)
                    if task:
                        self.assertEqual(task, ui.mount_task(group[0], part))
                        self.assertIn('tablelookup("mp/unlocktable.csv", 0,', row)
                        self.assertIn('tablelookup("mp/allChallengesTable.csv", 0,', row)
                        self.assertNotIn('getplayerdata("challengeProgress",', row)
                        self.assertIn('dvarint("bwd_prestige") == getplayerdata("prestige")', row)
                        self.assertIn('dvarint("bwd_" + dvarstring("bwe_gun"))', row)
                        if task[0] != "marksman":
                            self.assertIn('dvarint("bwq_" + dvarstring("bwe_gun"))', row)
                        self.assertIn(task[2], row)
                self.assertIn("isitemunlocked(", row)
                self.assertIn("mp/attachmentCombos.csv", row)
                self.assertNotIn("setplayerdata", row.lower())

    def test_strike_progression_is_playable_at_every_level(self):
        _, _, _, _, choices, preferred = ui.catalog()
        starters = ui.starter_lists()
        self.assertEqual(starters.keys(), preferred.keys())
        self.assertEqual({name: choices[name].unlock for name in (
            "uav", "radar", "scavenger", "coldblooded", "heartbreaker", "detectexplosive",
            "advanced", "jugger", "osprey", "escort")}, {
                "uav": 4, "radar": 4, "scavenger": 13, "coldblooded": 25, "heartbreaker": 29,
                "detectexplosive": 37, "advanced": 30, "jugger": 53, "osprey": 66, "escort": 68})
        for key, reward in choices.items():
            self.assertTrue(4 <= reward.unlock <= 100)
            line = next(s for s in UI[ui.FRONT].decode("ascii").splitlines()
                        if s.startswith(f'itemDef {{ name "bw_offer_{key}"'))
            self.assertIn(reward.name, line)
            if 'setFocus "bw_key_' in line:
                line = next(s for s in UI[ui.FRONT].decode("ascii").splitlines()
                            if s.startswith(f'itemDef {{ name "bw_key_bw_offer_{key}"'))
                self.assertIn("execKeyInt 200", line)
                self.assertEqual(line.count(f'if ( {ui.eligible(key, reward)} )'), 2)
            self.assertIn(f'if ( {ui.eligible(key, reward)} )', line)
            if key in ui.PAID:
                self.assertIn('open "bw_unlock";', line)
                self.assertNotIn(f'setDvar "bwu_{key}" 1;', line)
        for kind in starters:
            for rank in range(4, 101):
                pick = preferred[kind]
                if max(choices[k].unlock for k in pick) > rank:
                    pick = starters[kind]
                self.assertEqual(len(set(pick)), 3)
                self.assertTrue(all(choices[k].kind == kind and choices[k].unlock <= rank for k in pick))
                if kind != "specialist":
                    self.assertEqual(len({choices[k].cost for k in pick}), 3)

    def test_editor_package_uses_no_foreign_assets_or_test_commands(self):
        self.assertEqual(set(UI), {ui.FRONT, ui.MATCH, ui.SYNC, ui.PACKET, ui.LIVE, ui.match_menu.PATH})
        self.assertEqual(UI, ui.files())
        for key, data in UI.items():
            self.assertTrue(data.startswith(ui.HEADER.encode("ascii")))
            # Only wrap the stock weapon action. Even that macro must
            # never introduce a new call or nominate a player data field.
            lines = data.splitlines()
            for line in lines:
                if b"setplayerdata" not in line.lower():
                    continue
                self.assertRegex(line, rb'^#(?:define setPlayerData if .* setplayerdata|undef setPlayerData)$')
                self.assertNotIn(b'setplayerdata(', line.lower().replace(b" ", b""))
            self.assertFalse(any(token in data.lower() for token in (
                b"giveweapon", b"setperk", b"bw_arsenal_test", b"bind ", b"vstr ")))
            for command in re.findall(r'exec(?:now)? "([^"]+)"', data.decode("ascii"), re.I):
                if command in ("bwNextRow", "bwPrevRow"):
                    self.assertIn(key, (ui.FRONT, ui.match_menu.PATH))
                    wheel = 205 if command == "bwNextRow" else 206
                    label = f'execNow "{command}"'
                    binding = f'execKeyInt {wheel} {{ {label}; }}'
                    self.assertEqual(data.count(label.encode()), data.count(binding.encode()))
                elif command in ("bwCheckRowHit", "bwCheckRowHit list"):
                    self.assertEqual(key, ui.FRONT)
                    label = f'execNow "{command}";'.encode("ascii")
                    self.assertEqual(data.count(label), data.count(b'execKeyInt 200 { ' + label))
                elif key == ui.match_menu.PATH:
                    self.assertRegex(command, r"^cmd bwballot [012]$")
                else:
                    self.assertRegex(command, r"^setfromdvar bw[a-z]_\w+ bw[a-z]_\w+$")
        # A slot which was only saved in the overlay has no visible native
        # row. Its action is limited to the corresponding stock class token.
        match = UI[ui.MATCH].decode("ascii").lower()
        self.assertEqual(match.count("scriptmenuresponse"), len(ui.CLASSES))
        self.assertEqual(re.findall(r'scriptmenuresponse "(\w+)";', match),
                         [f"custom{n + 1}" for n in range(len(ui.CLASSES))])
        self.assertIn(b'#include "ui_mp/cac_popup.menu"', UI[ui.FRONT])
        self.assertIn(b'#include "ui_mp/scriptmenus/changeclass.menu"', UI[ui.MATCH])

    def test_complete_offer_and_preset_framing(self):
        groups, names, att, levels, rewards, _ = ui.catalog()
        self.assertEqual((len(names), len(rewards)), (133, 58))
        self.assertEqual(sum(map(len, groups.values())), 160)
        self.assertEqual(set(names), set(itertools.chain.from_iterable(groups.values())))
        self.assertEqual(Counter(k for _, keys, _ in ui.mount_groups() for k in keys), Counter(names.keys()))
        for _, keys, options in ui.mount_groups():
            if options:
                self.assertEqual(len({k in ui.SECONDARY for k in keys}), 1)
            self.assertTrue(set(options).issubset(att))
            for key in set(keys) & levels.keys():
                variants = set(itertools.chain.from_iterable(guns.variants(guns.PROFILES[key])))
                self.assertEqual(set(options), variants)
        front = UI[ui.FRONT].decode("ascii")
        for i in range(15):
            self.assertIn(f'name "bw_class_{i}"', front)
            self.assertIn(f'scriptMenuResponse "start_{i}"'.encode("ascii"), UI[ui.SYNC])
            self.assertIn(f'scriptMenuResponse "slot_{i}"'.encode("ascii"), UI[ui.PACKET])
            for f in "xyz":
                self.assertNotIn(f"setfromdvar bwa_{f}{i} ", front)
                self.assertNotIn(f"setfromdvar bwe_{f} bwh_{f}{i}", front)
            for f in ui.CLASS_FIELDS:
                self.assertIn(f"setfromdvar bwa_{f}{i} bwe_{f}", front)
                self.assertIn(f"setfromdvar bwe_{f} bwh_{f}{i}", front)
        for k in names:
            count = 2 if k in levels else 0
            self.assertEqual(front.count(f'name "bw_pick_{k}"'), count)
        for k in rewards:
            self.assertIn(f'name "bw_offer_{k}"', front)
        responses = re.findall(r'scriptMenuResponse "([^"]+)"', UI[ui.PACKET].decode())
        self.assertEqual(len(responses), len(set(responses)))
        self.assertIn("package", responses)
        for f in ui.ORDER:
            allowed = (set("12345678") | {"none"} if f == "v" else
                       set(rewards) if f in "xyz" else
                       {k for k in names if (k in ui.SECONDARY) == (f == "s")} | {"none"}
                       if f in "ps" else set(att))
            self.assertEqual({r[2:] for r in responses if r.startswith(f + "_")}, allowed)
        self.assertEqual({key[4:] for key in responses if key.startswith("buy_")}, set(ui.PAID))
        self.assertTrue({"x_moab", "y_moab", "z_moab", "buy_moab"} <= set(responses))

    def test_native_class_preview_and_explicit_pick(self):
        _, labels, _, _, choices, _ = ui.catalog()
        rows = ui.match_preview(labels)
        self.assertIn('localvarint("classIndex")', rows)
        self.assertNotIn(ui.SLOT, rows)
        self.assertNotIn("Classic MW2", rows)
        self.assertNotIn("bw_set_classic", UI[ui.FRONT].decode("ascii"))
        for key in labels:
            if key != ui.parent(key):
                self.assertIn(f'== "{key}"', rows)
        for source in ("bwh", "bwa"):
            self.assertIn(f'setLocalVarString bwReadSource "{source}_";', rows)
        for field in ui.CLASS_FIELDS:
            self.assertIn(f'localvarstring("bwReadSource") + "{field}" + string(localvarint("classIndex"))', rows)
        self.assertIn('dvarint("bwa_dirty"', rows)
        # Native loadout locals provide the entire preview. Package rows
        # on this menu used to obscure the perks and deathstreak.
        self.assertNotIn("bw_choose", UI[ui.MATCH].decode("ascii"))
        self.assertNotIn("bw_set_", rows)
        for label in ("Assault", "Support", "Specialist"):
            self.assertIn(f'text "{label}"', ui.package_picker(choices))
        self.assertIn(b'name "bw_equip"', UI[ui.FRONT])
        self.assertIn(ui.MATCHED.encode(), UI[ui.FRONT])
        for n in range(15):
            self.assertIn(f'scriptMenuResponse "select_{n}"'.encode("ascii"), UI[ui.SYNC])
        block = LINK.split("\nselectClass( index )", 1)[1].split("\nmatchField(", 1)[0]
        self.assertIn("applied = self fetch( index );", block)
        self.assertLess(block.index("!applied"), block.index('self notify( "menuresponse"'))
        self.assertIn('game["menu_changeclass"]', block)
        self.assertIn('level.classMap[response] != index', block)
        self.assertNotIn("setplayerdata", block.lower())

    def test_player_choice_is_latest_and_keeps_native_spawn_rules(self):
        handler = LINK.split("\npickClass( response )\n", 1)[1].split("\nresolveChoice(", 1)[0]
        self.assertIn("self thread resolveChoice(", handler)
        self.assertNotIn("self fetch(", handler)
        resolve = LINK.split("\nresolveChoice( response, team, order )\n", 1)[1].split("\nrequest(", 1)[0]
        locked = resolve.split("if ( !self classAvailable( index ) )", 1)[1].split("self fetch( index );", 1)[0]
        self.assertIn("level.forceclassselection != response", locked)
        self.assertIn('self openpopupmenu( game["menu_changeclass_" + team] );', locked)
        self.assertIn("return;", locked)
        self.assertNotIn("level.bw_class", locked)
        self.assertLess(resolve.index("self fetch( index )"), resolve.index("order != self.bw_choice"))
        self.assertLess(resolve.index("order != self.bw_choice"), resolve.index("self [[ level.bw_class ]]"))
        for gate in ('self.team != team', 'self.pers["team"] != team', '!self.hasSpawned',
                     '!self.waitingToSpawn', 'self.sessionstate == "spectator"', 'game["state"] == "playing"',
                     '::maySpawn()', '::isInKillcam()', '!isdefined( self.bw_replay )'):
            self.assertLess(resolve.index(gate), resolve.index('self.pers["primary"] = undefined'))
        self.assertNotIn('endon( "joined_team" )', resolve)
        self.assertNotIn('endon( "joined_spectators" )', resolve)
        self.assertNotIn("::spawnClient(", resolve)
        self.assertNotIn("setplayerdata", resolve.lower())

    def test_class_focus_tracks_only_the_owner_across_deaths(self):
        resolve, publish = LINK.split("\npublishFocus()\n", 1)
        self.assertIn('if ( order == self.bw_choice )\n\t\tself publishFocus();', resolve)
        self.assertLess(resolve.rindex("self [[ level.bw_class ]]"), resolve.rindex("self publishFocus()"))
        publish = publish.split("\nrequest(", 1)[0]
        self.assertIn('selected = self.pers["class"];', publish)
        self.assertIn("self classAvailable( level.classMap[selected] )", publish)
        self.assertIn('self setclientdvar( "bwa_focus", selected );', publish)
        self.assertNotIn("spectatorclient", publish.lower())
        self.assertNotIn("setplayerdata", publish.lower())
        arsenal = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
        connections, status = arsenal.split("\nclassStatus()\n", 1)
        self.assertLess(connections.index("player istestclient()"), connections.index('player thread classStatus()'))
        self.assertIn('self waittill( "spawned_player" );\n\t\tself maps\\mp\\bots\\_bw_classlink::publishFocus();', status)
        self.assertIn("player thread hideRespawnInfoInMenus();", connections)
        hint = connections.split("\nhideRespawnInfoInMenus()\n", 1)[1]
        for field in ("lowerMessage", "lowerTimer"):
            self.assertIn(f"self.{field}.hidewheninmenu = true;", hint)
        self.assertIn("level.objPoints[name].hidewheninmenu = true;", hint)
        self.assertNotIn(".alpha", hint)
        self.assertNotIn("setwaypoint", hint.lower())
        self.assertEqual(arsenal.count('"bwa_focus", ""'), 2)
        self.assertNotIn("bwa_focus", status.split("\nwatchExit( reason )", 1)[1])

    def test_menu_response_fallback_is_bounded_to_known_player_choices(self):
        reply = LINK.split("\nwatchChoice( response )\n", 1)[1].split("\nnextChoice()", 1)[0]
        self.assertIn('self waittillmatch( "menuresponse", game["menu_changeclass"], response )', reply)
        self.assertIn('self.bw_retried_at == gettime()', reply)
        self.assertIn("self.bw_chosen_at >= at", reply)
        self.assertIn("level.forceclassselection", reply)
        self.assertIn("self classAvailable( level.classMap[response] )", reply)
        self.assertEqual(reply.count('self notify( "menuresponse", game["menu_changeclass"], response )'), 1)
        self.assertNotIn("spawnClient", reply)
        self.assertIn('self thread watchChoice( "class" + i )', LINK)
        self.assertIn('self thread watchChoice( "custom" + ( i + 1 ) )', LINK)

    def test_native_preview_respects_unused_slots_without_mutating_the_profile(self):
        _, labels, *_ = ui.catalog()
        rows = ui.extra_rows()
        self.assertEqual(len(rows), len(ui.CLASSES))
        for n, (prestige, row) in enumerate(zip(ui.CLASSES, rows)):
            self.assertIn(f'!getplayerdata("customClasses", {n}, "inUse")', row)
            self.assertIn(f'getplayerdata("prestige") >= {prestige}', row)
            self.assertIn(f'scriptMenuResponse "custom{n + 1}";', row)
            self.assertIn(f'setlocalvarint classIndex {n};', row)
            self.assertIn(f'dvarint("bwa_dirty{n}")', row)
            for key in "xyz":
                self.assertNotIn(f'"bwh_{key}{n}"', row)
                self.assertNotIn(f'"bwa_{key}{n}"', row)
            for key in "ps":
                for namespace in ("bwh", "bwa"):
                    self.assertIn(f'dvarstring("{namespace}_{key}{n}") != "none"', row)
        read = ui.match_preview(labels)
        for key in labels:
            if key != ui.parent(key):
                self.assertIn(f'== "{key}"', read)
                self.assertIn(f'"{ui.arsenal_preview.preview_key(key)}";', read)
        self.assertIn('specialty_onemanarmy', read)
        self.assertIn('specialty_secondarybling', read)
        self.assertNotIn("setdvar", read.lower())
        # Opening a menu from the native focus callback can re-enter it.
        self.assertNotIn('open "', read + "".join(rows))
        self.assertIn("#undef if", UI[ui.MATCH].decode("ascii"))

    def test_perk_changes_protect_the_stored_class_and_each_editor_view(self):
        front = UI[ui.FRONT].decode("ascii")
        packet = UI[ui.PACKET].decode("ascii")
        match = UI[ui.MATCH].decode("ascii")
        self.assertIn('#include "ui_mp/scriptmenus/onemanarmy.menu"', match)
        for button in ("bw_choose", "bw_quick_rewards", "bw_edit"):
            self.assertEqual(ui.pause_buttons().count(f'name "{button}"'), 1)
            self.assertNotIn(f'name "{button}"', match)
        self.assertIn("specialty_onemanarmy", match)
        self.assertIn('text "One Man Army"', front)
        self.assertIn(f'disabled when ( {ui.blocked("s")} )', front)
        self.assertIn(ui.blocked("s", 'localvarint("classIndex")'), match)
        for f in "bscd":
            self.assertIn(ui.blocked(f), ui.stage(False))
            self.assertIn(ui.blocked(f), ui.stage(True))
            self.assertIn(ui.blocked(f, 'localvarint("bwPacketSlot")'), packet)
            self.assertEqual(packet.count(f'scriptMenuResponse "{f}_none"'), 1)
        self.assertNotIn("bwa_dirty0\" 1", ui.stage(False))
        self.assertNotIn("setfromdvar bwa_", ui.stage(False))
        self.assertNotIn("setfromdvar bwh_", front)
        self.assertIn("specialty_secondarybling", ui.blocked("d"))
        self.assertNotIn("specialty_secondarybling", ui.blocked("b"))
        self.assertIn("specialty_onemanarmy", ui.blocked("s"))
        self.assertNotIn("savedMounts", LINK.split("\naccept( cmd )", 1)[1].split("\nmirror(", 1)[0])
        self.assertIn("savedMounts", LINK.split("\nrestoreOne(", 1)[1])
        self.assertIn("canBling", LINK.split("\nrecord( index )", 1)[1].split("\npublish(", 1)[0])

    def test_pending_lobby_slots_use_independent_validated_transfers(self):
        packet = UI[ui.PACKET].decode("ascii")
        self.assertIn('dvarint("bwa_scan")', packet)
        self.assertIn('setLocalVarInt bwPacketSlot', packet)
        self.assertNotIn('bwSlot', packet)
        for i in range(len(ui.CLASSES)):
            self.assertEqual(packet.count(f'scriptMenuResponse "pending_{i}"'), 1)
            self.assertIn(f'!= {i} && dvarint("bwa_dirty{i}") && dvarstring("bwa_p{i}") != ""', packet)
        importer = LINK.split("\nimportLobby( pending )", 1)[1].split("\nhasTurn()", 1)[0]
        self.assertIn("!isdefined( self.bw_requested[i] ) && self classAvailable( i )", importer)
        self.assertIn("self fetch( i );", importer)
        self.assertNotIn("selectClass", importer)
        self.assertNotIn("self accept(", importer)
        self.assertIn('self endon( "bw_packet_done" )', LINK.split("\npendingSlot(", 1)[1].split("checkLobby(", 1)[0])
        collector = LINK.split("\ncollect( index )", 1)[1].split("\nreceive( reply )", 1)[0]
        self.assertIn("scan = !isdefined( self.bw_scanned );", collector)
        self.assertEqual(collector.count("self checkLobby( batch );"), 2)
        self.assertGreater(collector.rindex("self checkLobby( batch );"), collector.index('self receive( "apply" )'))

    def test_connection_refreshes_missing_slots_without_acknowledging_client_drafts(self):
        load = LINK.split("\nrestore()", 1)[1].split("\nrestoreOne(", 1)[0]
        self.assertIn("self restoreOne( i, data )", load)
        self.assertEqual(load.count("self maps\\mp\\bots\\_bw_package::publish();"), 1)
        self.assertLess(load.index("_bw_unlocks::sync()"), load.index("_bw_package::publish()"))
        self.assertLess(load.index("_bw_package::publish()"), load.index("self restoreOne( i, data )"))
        self.assertIn("self publish( i, self record( i ), true );", load)
        publish = LINK.split("\npublish( index, raw, snapshot )", 1)[1].split("\nrestore()", 1)[0]
        snapshot, saved = publish.split("if ( snapshot )\n\t\treturn;")
        self.assertEqual(snapshot.count("self setclientdvars("), 1)
        for field in "xyz":
            self.assertNotIn(f'"bwh_{field}" + index', snapshot)
        for i, field in enumerate("pabscdxyzv"):
            if field in "xyz":
                continue
            self.assertIn(f'"bwh_{field}" + index, raw[{i}]', snapshot)
        self.assertNotIn("bwa_", snapshot)
        self.assertNotIn("filewrite", snapshot)
        self.assertIn('self setclientdvar( "bwa_dirty" + index, 0 )', saved)

    def test_batched_replies_and_disk_boundaries(self):
        self.assertIn('self waittillmatch( "menuresponse", "bw_packet", token )', LINK)
        self.assertIn("batch.fields.size != 9", LINK)
        self.assertIn("!batch.addressed", LINK)
        self.assertIn("while ( !self hasTurn() )", LINK)
        self.assertIn("return ahead < 3;", LINK)
        self.assertIn("self.bw_ticket = undefined;", LINK)
        self.assertIn('self notify( "bw_packet_done" )', LINK)
        self.assertIn("self [[ level.bw_class ]]( response )", LINK)
        self.assertIn('issubstr( "0123456789abcdef", c )', LINK)
        self.assertIn("self accept( cmd )", LINK)
        self.assertNotIn("storagedump", LINK.lower())
        self.assertNotIn("storageclear", LINK.lower())
        self.assertIn("maps/mp/bots/_bw_classlink.gsc", build.SOURCES)


if __name__ == "__main__":
    unittest.main()
