"""Local handling is additive. Tests require no game files or proprietary recordings."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arsenal_profiles as profiles
import field_bindings
import field_handling as hands
import field_local
import field_native as native


def unpack(raw):
    name, *pairs = raw.decode("ascii").split("\\")
    if name != "WEAPONFILE":
        raise ValueError("Invalid fixture")
    return dict(zip(pairs[::2], pairs[1::2], strict=True))


class HandlingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classic = field_bindings.load(profiles.PROFILES)
        cls.expected = profiles.PROFILES.keys() - cls.classic.keys()
        cls.plan = hands.load(cls.expected)
        cls.definitions = profiles.weapon_files(compact=True, recordings=True, classic=True)
        with patch.object(native, "files", return_value={}) as mount:
            cls.actual = profiles.weapon_files(
                compact=True, recordings=True, classic=True, handling_game=Path(".")
            )
        mount.assert_called_once_with(Path("."), cls.plan["installed"])

    def test_explicit_and_complete(self):
        with self.assertRaises(ValueError):
            profiles.weapon_files(compact=True, recordings=True, handling_game=Path("."))
        self.assertEqual(
            len(
                {
                    field_local.LOCAL_SHA,
                    field_local.LOCAL_AUDIO_SHA,
                    field_local.LOCAL_CLASSIC_SHA,
                    field_local.LOCAL_HANDLING_SHA,
                    field_local.PUBLIC_SHA,
                }
            ),
            5,
        )
        self.assertEqual(set(self.definitions), set(self.actual))
        self.assertEqual((len(self.actual), len(self.expected), len(self.classic)), (1093, 53, 37))
        self.assertEqual(sum(len(x["clips"]) for x in self.plan["profiles"].values()), 556)
        self.assertEqual(len(self.plan["installed"]), sum(native.EXPECTED.values()))
        with self.assertRaises(ValueError):
            hands.load(self.expected | {"future_weapon"})

    def test_all_attachment_combinations(self):
        reviewed, quiet = 0, set()
        for uid in self.expected:
            model = profiles.PROFILES[uid]
            action = self.plan["profiles"][uid]
            seen = set()
            for at in profiles.variants(model, extended=True):
                key = "weapons/mp/" + profiles.weapon_name(uid, at)
                before = unpack(self.definitions[key])
                after = unpack(self.actual[key])
                reviewed += 1
                self.assertEqual(
                    {
                        k: v
                        for k, v in before.items()
                        if not k.endswith("Anim") and k not in action["main"] and k not in action["silent"]
                    },
                    {
                        k: v
                        for k, v in after.items()
                        if not k.endswith("Anim") and k not in action["main"] and k not in action["silent"]
                    },
                )
                for k, v in before.items():
                    if k.endswith("Anim") and v and k not in hands.KEEP:
                        seen.add(v)
                        self.assertEqual(after[k], action["clips"][v])
                choices = action["main"]
                if "silencer" in at:
                    choices = action["silent"]
                    quiet.add(uid)
                    self.assertNotEqual(choices["fireSoundPlayer"], action["main"]["fireSoundPlayer"])
                for k in hands.FIRE:
                    self.assertEqual(after[k], choices[k])
                self.assertLess(float(after["reloadAddTime"]), float(after["reloadTime"]))
            self.assertEqual(seen, set(action["clips"]))
        self.assertEqual(reviewed, 650)
        self.assertEqual(self.expected - quiet, {"mp412", "executioner"})

    def test_no_old_insert_on_empty(self):
        changed = 0
        for uid in self.classic:
            for at in profiles.variants(profiles.PROFILES[uid], extended=True):
                key = "weapons/mp/" + profiles.weapon_name(uid, at)
                if self.definitions[key] == self.actual[key]:
                    continue
                changed += 1
                self.assertIn(uid, {"w1200", "hs10", "stakeout"})
                w = unpack(self.actual[key])
                self.assertEqual(w["reloadStartAdd"], "1")
                for suffix in ("Anim", "Sound", "SoundPlayer", "Time"):
                    self.assertEqual(w["reloadEmpty" + suffix], w["reload" + suffix])
        self.assertEqual(changed, 33)

    def test_existing_weapons_and_alternate(self):
        inventory = self.plan["installed"]
        for stem, amount in native.EXPECTED.items():
            self.assertEqual(sum(key.startswith("weapons/mp/" + stem + "_") for key in inventory), amount)
        self.assertIn("weapons/mp/gl_ak47classic_mp", inventory)
        self.assertEqual(inventory["weapons/mp/dragunov_mp"]["reloadAddTime"], "1.92")
        self.assertEqual(inventory["weapons/mp/peacekeeper_mp"]["reloadAddTime"], "1.22")
        self.assertEqual(inventory["weapons/mp/ak74u_mp"]["reloadAddTime"], "1.75")
        for entry in inventory.values():
            self.assertTrue(hands.FIRE.issubset(entry))
            self.assertTrue(
                all(
                    k.endswith(("Sound", "SoundPlayer", "SoundPlayerAkimbo"))
                    or k in {"notetrackSoundMap", "reloadAddTime"}
                    for k in entry
                )
            )

    def test_roundtrip_and_reject_wrong_input(self):
        raw = b"WEAPONFILE\\x\\value\\fireSound\\before\\x\\duplicate\\unknown\\\xff"
        self.assertEqual(native.apply(raw, {"fireSound": "bw_cf_112"}), raw.replace(b"before", b"bw_cf_112"))
        for changes in ({"x": "1"}, {"clipSize": "60"}, {"fireSound": "x\\y"}, {"someSound": "abc"}):
            with self.assertRaises(ValueError):
                native.apply(raw, changes)
        with patch.object(native, "native_files", return_value={"other": raw}), self.assertRaises(ValueError):
            native.files(Path("."), self.plan["installed"])

    def test_reject_invalid_bindings(self):
        for field, value in (
            ("clipSize", 63),
            ("fireSound", "some_alias"),
            ("notetrackSoundMap", "x y"),
            ("reloadAddTime", 0),
            ("fireSound", "bw_cf_11\\name"),
        ):
            pairs = copy.deepcopy(self.plan)
            pairs["profiles"]["type25"]["main"][field] = value
            with self.assertRaises(ValueError):
                hands.validate(pairs, self.expected)
        card = copy.deepcopy(self.plan["profiles"]["type25"])
        with self.assertRaises(ValueError):
            hands.apply({"reloadAnim": "viewmodel_unknown"}, card, ())
        card["silent"] = {}
        with self.assertRaises(ValueError):
            hands.apply({}, card, ("silencer",))
