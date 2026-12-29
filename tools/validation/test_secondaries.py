"""Independent checks for the optional, locally built secondary package."""
from pathlib import Path
import math
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import arsenal_menu as menu
import arsenal_secondaries as side

BO = ("law72", "chinalake", "ballistic", "strela", "crossbow")
REMAINING = ("smaw", "fhj18", "m320", "xm25")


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
        self.assertEqual(tuple(side.ITEMS), BO + REMAINING)
        self.assertEqual([x.level for x in side.ITEMS.values()], [16, 27, 37, 44, 53, 62, 74, 84, 94])
        self.assertEqual(side.offered(reversed(BO)), BO)
        for invalid in [("law72", "law72"), ("missing",)]:
            with self.assertRaises(ValueError):
                menu.catalog(secondaries=invalid)
        for keys in [BO, BO + REMAINING, ("xm25",)]:
            groups, names, _, levels, *_ = menu.catalog(secondaries=keys)
            self.assertEqual(set(side.ITEMS).intersection(names), set(keys))
            for key in keys:
                item = side.ITEMS[key]
                self.assertEqual(names[key], item.label)
                self.assertEqual(item.level, levels[key])
                self.assertEqual([name for name, guns in groups.items() if key in guns], [item.game])
                self.assertEqual(menu.parent(key), item.platform)
                self.assertTrue(menu.is_secondary(key))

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
                    self.assertIn(f'setDvar "bwe_s" "{key}"', line)
                    self.assertIn('setDvar "bwe_c" "none"', line)
                    self.assertIn('setDvar "bwe_d" "none"', line)
                    self.assertNotIn("menu_challenge_details", line)
                if entries:
                    self.assertEqual(sum('open "bw_commit_s"' in row for row in entries), 1)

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
            for key in keys:
                self.assertIn(f'name "bw_key_bw_pick_{key}"', popup)
            self.assertEqual(popup.count("BW_HIT_CAC_SECONDARY_WEAPON("), 5)
            self.assertEqual(popup.count("BW_KEY_CAC_SECONDARY_WEAPON("), 5)
            self.assertIn(f"setLocalVarInt bwGunTop {len(keys) + 5 - 9};", popup)

    def test_staged_activation_preserves_the_progress_sheet(self):
        data = fixture(BO + REMAINING)
        before = data.copy()
        for keys in [BO, ("smaw", "xm25"), BO + REMAINING]:
            out = side.augment(data, keys)
            self.assertEqual(before, data)
            index = out["mp/bw_bling.csv"].decode("ascii").splitlines()
            self.assertEqual(index[1], "secondary," + "|".join(side.ITEMS))
            self.assertEqual(len(index), 11)
            for row, key in zip(index[2:], side.ITEMS, strict=True):
                item = side.ITEMS[key]
                self.assertEqual(row.split(","), [
                    "side_" + key, item.platform, str(item.level), item.label, item.game, str(int(key in keys))])
                self.assertEqual(f"card_bw_{key}".encode() in out["mp/statstable.csv"], key in keys)
                self.assertEqual(side.raw_name(key).encode() in out["scripts/mp/bw_feed.gsc"], key in keys)
            self.assertTrue(out["scripts/mp/bw_feed.gsc"].endswith(b"}\n"))
            self.assertTrue(out["localizedstrings/bw_arms.str"].endswith(b"ENDMARKER\n"))
            with self.assertRaises(ValueError):
                side.augment({**data, **out}, keys)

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
        ]:
            data = fixture(BO)
            entry = "weapons/mp/" + side.raw_name(key)
            self.assertIn(old.encode(), data[entry])
            data[entry] = data[entry].replace(old.encode(), bad.encode())
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                side.augment(data, BO)

    def test_notifications_keep_separate_weapon_ids(self):
        pairs = side.augment(fixture(side.ITEMS), side.ITEMS)
        notice = pairs["mp/splashtable.csv"].decode("ascii").splitlines()[1:]
        tasks = pairs["mp/bw_awards.csv"].decode("ascii").splitlines()[1:]
        tags = {line.partition(",")[0] for line in notice}
        self.assertEqual(len(tags), len(notice))
        self.assertEqual(tags, {line.partition(",")[0] for line in tasks})
        for row in tasks:
            name, _, weapon, _, reference, *_ = row.split(",")
            key = name.split("_")[1]
            self.assertEqual(weapon, "BW_WEAPON_" + key.upper())
            self.assertTrue(reference.endswith("_" + side.ITEMS[key].platform))
            self.assertEqual("BW_GOAL_AIRCRAFT" in row, side.ITEMS[key].platform == "stinger")
            if "HEADSHOTS" in row:
                self.assertEqual(key, "ballistic")
