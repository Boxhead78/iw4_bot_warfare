"""Class pictures, feeds and read-only aliases on a synthetic stats table."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_menu as menu
import arsenal_preview as preview
import arsenal_profiles as profiles
import strike_assets as media
import strike_feed


class ClassPreview(unittest.TestCase):
    def setUp(self):
        parents = sorted({p.platform for p in profiles.PROFILES.values()})
        self.base = ("\r\n".join(["index,,,,name,,picture"] +
                                 [f"{i},,weapon_test,,{k},,weapon_{k}" for i, k in enumerate(parents)])).encode()

        example = (b'rect -64 (4 + (itemNum*20)) 336 20 1 1 group "mw2_popup_button" visible 1\n'
                   b'rect 162 (4 + (itemNum*20)) 40 20 1 1 visible when ( ( getplayerdata( "weaponNew" , weaponArg ) ) )\n'
                   b'rect 162 (4 + (itemNum*20)) 40 20 1 1 visible when ( ( isitemunlocked( weaponArg ) == 0 ) )\n')
        button, new, locked = example.splitlines()
        sample = (b'itemDef { ' + button + b' onFocus { play "mouse_over"; } leaveFocus { } '
                  b'action { if ( 1 ) { close self; } } } '
                  b'itemDef { ' + new + b' } itemDef { ' + locked + b' }')
        macros = b"".join(b"#define CAC_" + key + b"(itemNum,weaponArg) " + sample + b"\n"
                          for key in (b"PRIMARY_WEAPON", b"PRIMARY_WEAPON_W_GOLD", b"SECONDARY_WEAPON"))
        self.source = preview.Source(self.base, macros)

    def test_native_new_badge_waits_for_the_weapon_without_writing_player_data(self):
        front = menu.files()[menu.FRONT]
        plain = preview.menu(front, None)
        self.assertIn(b'CAC_PRIMARY_WEAPON(0,"m4")', plain)
        self.assertNotIn(b'BW_HIT_CAC_PRIMARY_WEAPON(', plain)
        self.assertNotIn(b'BW_KEY_CAC_PRIMARY_WEAPON(', plain)
        with self.assertRaises(ValueError):
            preview.menu(front, self.source)
        with patch.object(preview, "POPUP_SHA", sha256(self.source.popup).hexdigest()):
            result = preview.menu(front, self.source)
            self.assertEqual(result.count(b'isitemunlocked( weaponArg ) && ( getplayerdata( "weaponNew"'), 6)
            show, move = preview.row_window("itemNum")
            self.assertEqual(result.count(show.encode("ascii")), 21)
            self.assertEqual(result.count(move.encode("ascii")), 18)
            for name in (b"PRIMARY_WEAPON", b"PRIMARY_WEAPON_W_GOLD", b"SECONDARY_WEAPON"):
                self.assertIn(b"#define BW_HIT_CAC_" + name + b"(", result)
                self.assertIn(b"#define BW_KEY_CAC_" + name + b"(", result)
            self.assertNotIn(b'#include "ui_mp/emz_macros.inc"', result)
            self.assertEqual(result.count(b"setPlayerData"), front.count(b"setPlayerData"))
            with self.assertRaises(ValueError):
                preview.menu(result, self.source)

    def test_only_opening_an_unnamed_slot_for_edit_can_set_its_title(self):
        titles = preview.class_defaults()
        self.assertIn('setlocalvarstring bwSlotTitle0 "";', titles)
        for i in range(1, 16):
            prefix = f'setlocalvarstring bwSlotTitle{i} ( locstring("@CLASS_SLOT'
            postfix = str(i) + '")' if i <= 10 else f'1") + "{i - 10}"'
            self.assertIn(prefix + postfix + ' );', titles)
            self.assertIn(preview.class_name(i-1), menu.extra_rows()[i-1])
        self.assertNotIn("setplayerdata", titles.lower())
        sample = (b'onOpen { focusFirst; } action { open "menu_cac_assault"; } '
                  b'exp text ( getplayerdata( "customClasses" , itemNum , "name" ) ) '
                  b'setlocalvarstring loadoutClassName ( getplayerdata( "customClasses" , localvarint( "classIndex" ) , "name" ) );')
        source = self.source._replace(lobby=sample)
        front = menu.files()[menu.FRONT]
        self.assertIn(preview.class_name(14).encode(), front)
        self.assertIn(preview.class_name(menu.SLOT).encode(), front)
        with self.assertRaises(ValueError):
            preview.menu(front, source)
        with patch.multiple(preview, LOBBY_SHA=sha256(sample).hexdigest(),
                            POPUP_SHA=sha256(source.popup).hexdigest()):
            updated = preview.menu(front, source)
            self.assertEqual(updated.count(preview.class_name("itemNum").encode()), 1)
            write = b'setPlayerData( "customClasses", itemNum, "name", "localVarString" ( "bwEmptySlot" ) );'
            self.assertEqual(updated.count(write), 1)
            self.assertIn(b'action { if ( getplayerdata( "customClasses", itemNum, "name" ) == "" ) { ', updated)
            self.assertIn(write + b' } open "menu_cac_assault"; open "bw_editor_preview";', updated)
            self.assertEqual(updated.count(b'open "bw_editor_preview";'), 1)
            refresh = menu.match_preview(menu.catalog()[1], lobby=True)
            self.assertIn(menu.child("bw_editor_preview", refresh).encode("ascii"), updated)
            for forbidden in ("setplayerdata", "setdvar", "scriptmenuresponse", "exec ", "execnow "):
                self.assertNotIn(forbidden, refresh.lower())
            self.assertNotIn(b'bwEmptySlot', menu.files()[menu.MATCH])
            self.assertIn(preview.class_name('localvarint("classIndex")').encode(), updated)
            self.assertIn(titles.encode() + b' focusFirst;', updated)
            self.assertNotIn(preview.LOBBY.encode(), updated)
            with self.assertRaises(ValueError):
                preview.menu(front, source._replace(lobby=sample + b"!"))
        with self.assertRaises(ValueError):
            preview.name_rows(b"onOpen { }", preview.CLASS_MENU)

    def test_match_focus_only_visits_the_native_or_overlay_row(self):
        template = b'onOpen { focusfirst; } name "class_custom" action { scriptmenuresponse classname; }'
        out = preview.match_focus(template)
        self.assertIn(b'name classname', out)
        self.assertEqual(out.count(b"scriptmenuresponse"), 1)
        self.assertNotIn(b"setplayerdata", out.lower())
        for index in range(15):
            self.assertIn(f'setFocus "custom{index+1}"'.encode(), out)
            self.assertIn(f'setFocus "bw_unused_{index}"'.encode(), out)
        for index in range(5):
            self.assertIn(f'setFocus "class_choose_{index+1}"'.encode(), out)
        self.assertIn(b'isitemunlocked("sniper")', out)
        self.assertIn(b'isitemunlocked("demolitions")', out)
        with self.assertRaises(ValueError):
            preview.match_focus(out)

    def test_match_bounds_preserve_native_responses_and_hide_the_parent_during_edits(self):
        # The 4:3 parent rectangle can reject valid left-hand rows at 21:9.
        outer = b"rect 0 0 640 480 0 0"
        child = b"rect -64 128 336 20 1 1"
        footer = b"\t\titemDef\n\t\t{\n\t\t\trect -64 -20 336 20 1 3"
        sample = b" ".join((outer, child, b'action { scriptMenuResponse "custom3"; }'))
        title = b'exp text ( getplayerdata( "customClasses" , index , "name" ) ) '
        switcher = b"onRequestClose { } " + sample + title * 30
        sample = b'onOpen { focusfirst; } onEsc { } name "class_custom" ' + sample + title * 2
        pause = b'name "class" ' + outer + (footer + b"\n\t\t}\n") * 2
        team = outer + b' action { scriptMenuResponse "autoassign"; }'
        source = self.source._replace(pause=pause, classes=sample, switcher=switcher, team=team)
        files = menu.files()
        native = files[menu.MATCH]

        def make(value):
            return preview.match(native, value, menu.pause_buttons(), menu.pause_visible())

        self.assertEqual(native, make(None))
        with self.assertRaises(ValueError):
            make(source)
        with patch.multiple(preview, CLASS_SHA=sha256(sample).hexdigest(), ONE_SHA=sha256(switcher).hexdigest(),
                            PAUSE_SHA=sha256(pause).hexdigest(), TEAM_SHA=sha256(team).hexdigest()):
            result = make(source)
            self.assertLess(result.index(b'setFocus "custom15"'), result.index(b"#define if "))
            for count in (0, 2):
                changed = sample.replace(b"onEsc", b"onEsc " * count)
                with patch.object(preview, "CLASS_SHA", sha256(changed).hexdigest()):
                    with self.assertRaisesRegex(ValueError, "escape handler"):
                        make(source._replace(classes=changed))
            self.assertNotIn(outer, result)
            self.assertEqual(result.count(b"rect 0 0 640 480 4 4"), 4)
            self.assertEqual(result.count(child), native.count(child) + 2)
            for reply in (b'custom3', b'autoassign'):
                action = b'scriptMenuResponse "' + reply + b'";'
                self.assertEqual(result.count(action), native.count(action) + (2 if reply == b'custom3' else 1))
            self.assertEqual(result.count(b'name "bw_choose"'), 1)
            self.assertLess(result.index(b'name "bw_choose"'), result.index(footer))
            for panel in ("class_editor", "editor", "loadouts", "primary", "secondary", "paint", "unlock",
                          "specialist", "assault", "support", "arsenal"):
                self.assertIn(f'!menuisopen("bw_{panel}")', menu.pause_visible())
            for key in ("pause", "classes", "switcher", "team"):
                with self.assertRaises(ValueError):
                    make(source._replace(**{key: getattr(source, key) + b"!"}))
            with self.assertRaises(ValueError):
                preview.screen_bounds(child)

    def test_wide_layers_keep_original_buttons_and_reject_modified_assets(self):
        include = b'#include "ui_mp/popup_cac_background.inc"'
        row = b"rect -64 0 336 20 1 1"
        backdrop = b"rect -64 0 854 20 1 1\n" * 17 + row
        source = self.source._replace(backdrop=backdrop)
        self.assertEqual(preview.layers(include, None), include)
        with self.assertRaises(ValueError):
            preview.layers(include, source)
        with patch.object(preview, "BACKGROUND_SHA", sha256(backdrop).hexdigest()):
            result = preview.layers(include, source)
            self.assertEqual(result.count(b"rect 0 0 640 20 4 1"), 17)
            self.assertEqual(result.count(row), 1)
            self.assertNotIn(b"854", result)

    def test_numeric_lookup_and_parent_art_are_unchanged(self):
        with patch.object(preview, "SUPPORTED", sha256(self.base).hexdigest()):
            package = preview.files(self.source)
        self.assertEqual(preview.FILES, set(package))
        base = package[preview.TABLE]
        self.assertTrue(base.startswith(self.base + b"\r\n"))
        extra = base[len(self.base):].decode("ascii").strip().splitlines()
        self.assertEqual(len(extra), len(profiles.PROFILES))
        raw_rows = [line.split(",") for line in extra]
        self.assertTrue(all(len(r) == 27 and not r[0].isdigit() and r[1] == "" and r[2] == "preview"
                            for r in raw_rows))
        rows = {r[4]: r for r in raw_rows}
        strings = package[preview.TEXT].decode("ascii")
        selected = menu.match_preview(menu.catalog()[1])
        for key, info in profiles.PROFILES.items():
            name = preview.preview_key(key)
            self.assertIn(f'"{name}";', selected)
            row = rows[name]
            self.assertEqual(row[0], name)
            self.assertEqual(row[7:9], ["specialty_locked", "specialty_new"])
            self.assertEqual(row[22:27], list(preview.ratings(info)))
            self.assertTrue(all(0 < int(v) <= 100 for v in row[22:27]))
            self.assertIn(f'REFERENCE "{row[3]}"\nLANG_ENGLISH "{info.label}"', strings)
            self.assertEqual([x for x in row[11:22] if x], list(profiles.profile_options(info)))
            if info.view.startswith("bw_"):
                self.assertEqual(row[6], "card_" + info.view)
                self.assertIn(row[6], media.PORTRAITS)
            else:
                self.assertEqual(row[6], "weapon_" + info.platform)

    def test_mounted_source_must_match(self):
        self.assertEqual(preview.files(None), {})
        with self.assertRaises(ValueError):
            preview.files(self.source)
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as root:
            a, b = Path(root) / "a", Path(root) / "b"
            with zipfile.ZipFile(a, "x") as z:
                z.writestr(preview.TABLE, self.base)
                z.writestr(preview.POPUP, self.source.popup)
            with zipfile.ZipFile(b, "x") as z:
                z.writestr(preview.TABLE, self.base + b"\n")
            self.assertEqual(preview.read([a]), self.source)
            with self.assertRaises(ValueError):
                preview.read([b])
            with zipfile.ZipFile(b, "a") as z:
                z.writestr(preview.POPUP, self.source.popup)
            with self.assertRaises(ValueError):
                preview.read([a, b])

    def test_dedicated_art_has_no_parent_camouflage_or_kill_icon(self):
        menu_text = menu.files()[menu.FRONT].decode("ascii")
        from career import LEVELS
        names = " ".join(menu.CATEGORIES["handgun_secondary"]).split()
        gold = sorted(names, key=LEVELS.get).index("deserteaglegold")
        self.assertIn(f'CAC_SECONDARY_WEAPON_W_GOLD({gold},"deserteaglegold")', menu_text)
        labels = menu.catalog()[1]
        self.assertEqual(set(media.INVENTORY), {p.view for p in profiles.PROFILES.values()
                                               if p.view.startswith("bw_")})
        with patch.object(strike_feed, "KNOWN", sha256(strike_feed.CALL).hexdigest()):
            hook = strike_feed.files(strike_feed.CALL)[strike_feed.HOOK].decode("ascii")
        for key, info in profiles.PROFILES.items():
            if info.view not in media.INVENTORY:
                continue
            self.assertIn(f'level.bw_feed["{key}"] = "{profiles.weapon_name(key, ())}";', hook)
            self.assertEqual(menu.art(key), f'"card_{info.view}"')
            field = "s" if key in menu.SECONDARY else "p"
            for editing, expected in ((True, 1), (False, 2)):
                entries = [(test, art, label) for test, art, label, dynamic in
                           menu.card_rows(field, labels, editing)
                           if dynamic and f'== "{key}"' in test]
                self.assertEqual(len(entries), expected)
                for test, art, label in entries:
                    self.assertIn(test, menu_text)
                    self.assertIn(art, menu_text)
                    self.assertIn(label, menu_text)
                    self.assertIn('"bw_view_" + ', art)
                    self.assertTrue(art.endswith(", 6)"))
                    self.assertTrue(label.endswith(", 3)"))
            self.assertNotIn("unlock_" + info.view, media.PORTRAITS)
            self.assertEqual(media.PORTRAITS["card_" + info.view], (512, 256))
            for mounts in profiles.variants(info):
                spec = profiles.definition(info, mounts)
                self.assertEqual(spec["gunModel"], "viewmodel_" + info.view)
                self.assertEqual(spec["worldModel"], "weapon_" + info.view)
                if key in menu.SECONDARY:
                    self.assertNotIn("gunModel2", spec)
                    self.assertNotIn("worldModel2", spec)
                else:
                    for i, camo in enumerate(profiles.CAMO, 2):
                        self.assertEqual(spec[f"gunModel{i}"], f"viewmodel_{info.view}_{camo}")
                        self.assertEqual(spec[f"worldModel{i}"], f"weapon_{info.view}_{camo}")
                for field in ("hudIcon", "ammoCounterIcon", "killIcon"):
                    self.assertEqual(spec[field], "hud_" + info.view)
                    self.assertEqual(spec[field + "Ratio"], str(media.INVENTORY[info.view][1]) + ":1")
                if spec["weaponClass"] == "smg":
                    pose = "pistol" if key in {"mac11", "pm63", "b23r", "kap40", "fmg9"} else "smg"
                    self.assertEqual(spec["playerAnimType"], pose)
                if key == "service":
                    self.assertEqual(spec["fireType"], "Single Shot")
                    self.assertEqual(spec["weaponClass"], "pistol")
                    self.assertEqual("tag_xmags" not in spec["hideTags"], "xmags" in mounts)
                    self.assertEqual(spec["fireSoundPlayer"], "weap_usp45sd_fire_plr" if "silencer" in mounts
                                     else "weap_m1911colt45_fire_plr")

                elif info.platform in {"glock", "beretta393", "beretta", "usp", "coltanaconda"}:
                    self.assertEqual(spec["playerAnimType"], "pistol")
                    expected = "smg" if info.platform in {"glock", "beretta393"} else "pistol"
                    self.assertEqual(spec["weaponClass"], "spread" if key == "executioner" else expected)
                    if key == "executioner":
                        self.assertEqual((spec["clipSize"], spec["shotCount"]), (5, 8))
                    if info.platform == "coltanaconda":
                        self.assertEqual(spec["viewShellEjectEffect"], "")
                        self.assertEqual(spec["reloadAnim"], spec["reloadEmptyAnim"])
                        self.assertNotIn("silencer", mounts)
                        self.assertNotIn("xmags", mounts)
                    else:
                        self.assertEqual("tag_xmags" not in spec["hideTags"], "xmags" in mounts)

                elif info.platform in {"barrett", "wa2000"}:
                    self.assertEqual((spec["weaponClass"], spec["ammoCounterClip"]), ("sniper", "ShortMagazine"))
                    self.assertEqual(spec["fireType"], "Single Shot")
                    self.assertFalse(spec.get("boltAction"))
                    self.assertFalse(spec.get("segmentedReload"))
                    self.assertFalse(info.cycle_ms)
                    self.assertNotIn("rechamberAnim", spec)
                    self.assertNotIn("reloadStartAnim", spec)
                    self.assertEqual(spec["adsOverlayReticle"], "crosshair")
                    self.assertGreaterEqual(spec["minPlayerDamage"] * spec["locHead"], 100)
                    self.assertEqual(spec["playerDamage"] * spec["locTorsoUpper"] >= 100,
                                     "silencer" not in mounts and key not in {"svuas", "rsass"})
                    self.assertEqual(spec["reloadAnim"], f"viewmodel_{info.animation}_reload")
                    self.assertEqual(spec["reloadEmptyAnim"], f"viewmodel_{info.animation}_reload_empty")
                    aim = {"wa2000_hb_open": "wa2000", "barrett": "barrett", "m14ebr": "m14ebr_scope"}
                    self.assertEqual(spec["adsUpAnim"], f"viewmodel_{aim[info.animation]}_ads_up")
                    self.assertEqual("tag_silencer" in spec["hideTags"], "silencer" not in mounts)
                    self.assertEqual("tag_xmags" in spec["hideTags"], "xmags" not in mounts)
                elif key in {"l118a", "l96a1", "msr", "ballista", "dsr50"}:
                    self.assertEqual((spec["weaponClass"], spec["ammoCounterClip"]), ("sniper", "ShortMagazine"))
                    self.assertEqual(spec["fireType"], "Single Shot")
                    self.assertTrue(spec["boltAction"])
                    self.assertFalse(spec.get("segmentedReload"))
                    self.assertNotIn("reloadStartAnim", spec)
                    carrier = "wa2000_hb_open" if key == "dsr50" else "cheytac"
                    self.assertEqual(spec["reloadAnim"], "viewmodel_" + carrier + "_reload")
                    self.assertEqual(spec["reloadEmptyAnim"], "viewmodel_" + carrier + "_reload_empty")
                    self.assertTrue(spec["adsRechamberAnim"].endswith("cheytac_rechamber_ads"))
                    self.assertLess(spec["rechamberBoltTime"], spec["rechamberTime"])
                    self.assertLess(spec["reloadTime"], spec["reloadEmptyTime"])
                    tags = set(spec["hideTags"].splitlines())
                    self.assertEqual("tag_silencer" in tags, "silencer" not in mounts)
                    self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)
                    self.assertFalse({"tag_sight_on", "tag_red_dot"} & tags)
                    self.assertEqual(spec["adsOverlayReticle"], "crosshair")
                    self.assertGreaterEqual(spec["playerDamage"]*spec["locHead"], 100)
                    self.assertEqual(spec["playerDamage"]*spec["locTorsoUpper"] >= 100,
                                     "silencer" not in mounts)
                elif key in {"olympia", "hs10", "ksg", "ksg12", "s12", "usas12", "m1216"}:
                    path = "rifle" if key == "ksg" else "spread"
                    self.assertEqual((spec["weaponClass"], spec["ammoCounterClip"]), (path, "Shotgun"))
                    if key == "ksg":
                        self.assertEqual((spec["shotCount"], spec["rifleBullet"]), (1, 0))
                        self.assertAlmostEqual(spec["adsSpread"], .052)
                    trigger = {"usas12": "Full Auto", "m1216": "4-Round Burst"}.get(key, "Single Shot")
                    self.assertEqual(spec["fireType"], trigger)
                    self.assertEqual(bool(spec.get("boltAction")), key in {"ksg", "ksg12"})
                    shells = key in {"ksg", "ksg12", "hs10"}
                    self.assertEqual(bool(spec.get("segmentedReload")), shells)
                    if shells:
                        self.assertEqual(spec["reloadAmmoAdd"], 1)
                        self.assertEqual(spec["reloadStartAdd"], int(key == "hs10"))
                        self.assertIn("reloadEndAnim", spec)
                    self.assertEqual(spec["shotCount"], {"ksg": 1, "usas12": 9}.get(key, 8))
                    self.assertEqual(spec["playerDamage"] > 100, key == "ksg")
                    if "silencer" in mounts:
                        self.assertLess(float(spec["maxDamageRange"]), info.range_start)
                    if key == "olympia":
                        self.assertFalse({"silencer", "reflex", "xmags"} & set(mounts))
                        self.assertEqual(spec["clipSize"], 2)
                        self.assertNotIn("viewShellEjectEffect", spec)
                    else:
                        tags = set(spec["hideTags"].splitlines())
                        self.assertEqual("tag_red_dot" in tags, "reflex" not in mounts)
                        self.assertEqual("tag_sight_on" in tags, "reflex" in mounts)
                        self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)
                        self.assertEqual("tag_silencer" in tags, "silencer" not in mounts)
                elif key in {"w1200", "stakeout", "r870", "r700"}:
                    pump = key != "r700"
                    self.assertEqual((spec["weaponClass"], spec["ammoCounterClip"]),
                                     ("spread", "Shotgun") if pump else ("sniper", "ShortMagazine"))
                    self.assertEqual(spec["fireType"], "Single Shot")
                    self.assertEqual(spec["shotCount"], 8 if pump else 1)
                    self.assertEqual(spec["segmentedReload"], 1)
                    self.assertEqual((spec["reloadStartAdd"], spec["reloadAmmoAdd"]), (0, 1))
                    self.assertLess(spec["rechamberBoltTime"], spec["rechamberTime"])
                    self.assertTrue(spec["reloadStartAnim"].endswith("reload_in" if pump else "reload_intro"))
                    self.assertTrue(spec["reloadAnim"].endswith("reload_loop"))
                    self.assertTrue(spec["reloadEndAnim"].endswith("reload_out"))
                    tags = set(spec["hideTags"].splitlines())
                    self.assertEqual("tag_silencer" in tags, "silencer" not in mounts)
                    self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)
                    if pump:
                        self.assertEqual("tag_sight_on" in tags, "reflex" in mounts)
                        self.assertEqual("tag_red_dot" in tags, "reflex" not in mounts)
                        self.assertEqual("reddot_" in spec["adsUpAnim"], "reflex" in mounts)
                        self.assertTrue(spec["adsSpread"] > 0)
                    else:
                        self.assertFalse({"tag_sight_on", "tag_red_dot"} & tags)
                        self.assertEqual(spec["adsOverlayShader"], "scope_overlay_m40a3")
                        self.assertEqual(spec["adsOverlayReticle"], "crosshair")
                        self.assertGreaterEqual(spec["playerDamage"]*spec["locHead"], 100)
                        self.assertEqual(spec["playerDamage"]*spec["locTorsoUpper"] >= 100,
                                         "silencer" not in mounts)
                elif key in {"rpk", "hk21", "stoner63", "qbb", "mg36", "hamr", "mk48", "lsat", "m60", "pkp", "mk46"}:
                    belt = key in {"mk48", "lsat", "m60", "pkp", "mk46"}
                    self.assertEqual(spec["weaponClass"], "mg")
                    self.assertEqual(spec["playerAnimType"], "mg")
                    self.assertEqual(spec["ammoCounterClip"], "Beltfed" if belt else "ShortMagazine")
                    self.assertEqual(spec["fireType"], "Full Auto")
                    tags = set(spec["hideTags"].splitlines())
                    self.assertEqual("tag_red_dot" in tags, "reflex" not in mounts)
                    self.assertEqual("tag_sight_on" in tags, "reflex" in mounts)
                    self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)
                    self.assertEqual("tag_box_feed" in tags, "xmags" in mounts and not belt and key != "stoner63")
                    self.assertEqual(spec["reloadAnim"], "viewmodel_" + info.animation + "_" +
                                     {"rpd": "attachment_reload", "sa80lmg": "reload_empty"}.get(info.animation, "reload"))
                    self.assertEqual("reflex" in spec["adsUpAnim"], "reflex" in mounts)
                    if key == "hamr":
                        self.assertEqual(spec["adsGunKickReducedKickBullets"], 7)
                elif key in {"m60e4", "m249saw"}:
                    self.assertEqual((spec["weaponClass"], spec["ammoCounterClip"]), ("mg", "Beltfed"))
                    self.assertEqual(spec["clipSize"], 150 if "xmags" in mounts else 100)
                    self.assertEqual(spec["fireType"], "Full Auto")
                    clip = ("viewmodel_rpd_attachment_reload" if key == "m60e4" else
                            "viewmodel_m240_hb_reload")
                    self.assertEqual((spec["reloadAnim"], spec["reloadEmptyAnim"]), (clip, clip))
                    ads = info.platform + ("_reflex" if "reflex" in mounts else "")
                    self.assertEqual(spec["adsUpAnim"], f"viewmodel_{ads}_ads_up")
                    alias = "lmgsilenced" if "silencer" in mounts else info.sound
                    self.assertEqual(spec["fireSoundPlayer"], f"weap_{alias}_fire_plr")
                    tags = set(spec["hideTags"].splitlines())
                    self.assertEqual("tag_red_dot" in tags, "reflex" not in mounts)
                    self.assertEqual("tag_sight_on" in tags, "reflex" in mounts)
                    self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)

                elif key in {"g3", "g36c", "skorpion", "mp44", "m14classic"}:
                    self.assertEqual(spec["fireType"], "Single Shot" if key in {"g3", "m14classic"} else "Full Auto")
                    self.assertEqual(spec["weaponClass"], "smg" if key == "skorpion" else "rifle")
                    sd = {"skorpion": "skorpionsd", "m14classic": "snipersilenced"}.get(key, "m4silenced")
                    loud = "m14sniper" if key == "m14classic" else key
                    self.assertEqual(spec["fireSoundPlayer"], f"weap_{sd}_fire_plr" if "silencer" in mounts
                                     else f"weap_{loud}_fire_plr")
                    tags = set(spec["hideTags"].splitlines())
                    self.assertEqual("tag_red_dot" in tags, "reflex" not in mounts)
                    self.assertEqual("tag_sight_on" in tags, "reflex" in mounts)
                    self.assertEqual("tag_xmags" in tags, "xmags" not in mounts)
