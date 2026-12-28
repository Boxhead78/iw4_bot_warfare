"""Local handling is additive. Tests require no game files or proprietary recordings."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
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

    def test_exact_sound_companion_is_selected_by_zone(self):
        field = Path("combined") / "mod.ff"
        for stamp in (field_local.LOCAL_HANDLING_SHA, field_local.LOCAL_TRANSFER_SHA):
            self.assertIsNone(field_local.sound_plan(field, stamp))
        package = field_local.sound_plan(field, field_local.LOCAL_SOUND_SHA)
        self.assertEqual(package, field.with_name("weapon_handling.json"))
        # A previous plan must not silently fall back to the old cues.
        with self.assertRaisesRegex(ValueError, "reviewed handling"):
            hands.load(self.expected, hands.PLAN)
        with self.assertRaisesRegex(ValueError, "complete local"):
            hands.load(self.expected, hands.PLAN / "absent.json")
        with self.assertRaisesRegex(ValueError, "full sound plan"):
            profiles.weapon_files(compact=True, recordings=True, classic=True, sound_plan=package)
        with self.assertRaisesRegex(ValueError, "full sound plan"):
            profiles.weapon_files(compact=True, recordings=True, classic=True,
                                  handling_game=Path("."), sound_plan=package, events=True)

    def test_prepared_sound_plan_drives_both_attachment_paths(self):
        altered = copy.deepcopy(self.plan)
        key = next(k for k, row in altered["profiles"].items() if row["silent"])
        card = altered["profiles"][key]
        for mode, code in (("main", "bw_cf_7001"), ("silent", "bw_cf_8102")):
            card[mode]["fireSoundPlayer"] = code
        raw = json.dumps(altered).encode("ascii")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve() / "weapon_handling.json"
            path.write_bytes(raw)
            with patch.object(hands, "SOUND_PLAN_SHA", hashlib.sha256(raw).hexdigest()), patch.object(
                native, "files", return_value={}
            ):
                new = profiles.weapon_files(
                    compact=True, recordings=True, classic=True, handling_game=Path("."), sound_plan=path
                )
                path.write_bytes(raw + b"\n")
                with self.assertRaises(ValueError):
                    hands.load(self.expected, path)
        self.assertEqual(new.keys(), self.actual.keys())
        world = player = 0
        for uid, profile in profiles.PROFILES.items():
            for at in profiles.variants(profile, extended=True):
                name = "weapons/mp/" + profiles.weapon_name(uid, at)
                actual = unpack(new[name])
                expected = unpack(self.actual[name])
                if uid == key:
                    expected["fireSoundPlayer"] = "bw_cf_8102" if "silencer" in at else "bw_cf_7001"
                if expected.get("firstRaiseAnim") and expected.get("raiseSound"):
                    if not expected.get("firstRaiseSound"):
                        expected["firstRaiseSound"] = expected["raiseSound"]
                        world += 1
                    if uid in hands.PLAIN_FIRST_DRAW and not expected.get("firstRaiseSoundPlayer"):
                        expected["firstRaiseSoundPlayer"] = expected["raiseSoundPlayer"]
                        player += 1
                self.assertEqual(actual, expected, name)
        self.assertEqual((world, player), (801, 394))

    def test_action_supplement_is_explicit_and_changes_only_the_cue_map(self):
        with self.assertRaisesRegex(ValueError, "transferred"):
            profiles.weapon_files(compact=True, recordings=True, classic=True, events=True)
        with patch.object(native, "files", return_value={}):
            new = profiles.weapon_files(
                compact=True, recordings=True, classic=True, handling_game=Path("."), events=True
            )
        self.assertEqual(self.actual.keys(), new.keys())
        changed = 0
        for key, raw in new.items():
            if raw == self.actual[key]:
                continue
            changed += 1
            base, trial = unpack(self.actual[key]), unpack(raw)
            sound = trial.pop("notetrackSoundMap")
            old = base.pop("notetrackSoundMap")
            self.assertEqual(base, trial)
            self.assertTrue(sound.startswith(old + "\n"))
            self.assertLessEqual(len(sound.splitlines()), 16)
            self.assertEqual(len(set(sound.splitlines())), len(sound.splitlines()))
        self.assertEqual(changed, 377)
        recipe = copy.deepcopy(self.plan["profiles"])
        hands.with_events(recipe)
        self.assertNotEqual(recipe, self.plan["profiles"])
        with self.assertRaises(ValueError):
            hands.with_events(recipe)

    def test_sound_updates_keep_existing_weapons_and_action_timings(self):
        for case in ("installed", "timing", "bindings", "attachments"):
            data = copy.deepcopy(self.plan)
            profiles = data["profiles"].values()
            row = next(r for r in profiles if r["silent"] and len(r["clips"]) >= 2)
            if case == "installed":
                data["installed"].pop(next(iter(data["installed"])))
            elif case == "timing":
                row["main"]["reloadAddTime"] += 0.01
            elif case == "bindings":
                a, b = list(row["clips"])[:2]
                clips = row["clips"]
                clips[a], clips[b] = clips[b], clips[a]
            else:
                row["silent"] = {}
            raw = json.dumps(data).encode("ascii")
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                path = Path(directory).resolve() / "weapon_handling.json"
                path.write_bytes(raw)
                with (
                    patch.object(hands, "SOUND_PLAN_SHA", hashlib.sha256(raw).hexdigest()),
                    self.assertRaisesRegex(ValueError, "sound update changes"),
                ):
                    hands.load(self.expected, path)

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
                    field_local.LOCAL_TRANSFER_SHA,
                    field_local.LOCAL_SOUND_SHA,
                    field_local.PUBLIC_SHA,
                }
            ),
            7,
        )
        self.assertEqual(set(self.definitions), set(self.actual))
        self.assertEqual((len(self.actual), len(self.expected), len(self.classic)), (1111, 53, 39))
        self.assertEqual(sum(len(x["clips"]) for x in self.plan["profiles"].values()), 556)
        self.assertEqual(len(self.plan["installed"]), sum(native.EXPECTED.values()))
        with self.assertRaises(ValueError):
            hands.load(self.expected | {"future_weapon"})

    def test_native_lift_is_scoped_to_first_draw_profile(self):
        cue = "weap_pp2000_lift_plr"
        pair = {"notetrackSoundMap": f"{cue} {cue}"}
        hands.validate_fields("pp90m1", pair, False)
        with self.assertRaises(ValueError):
            hands.validate_fields("pm9", pair, False)
        with self.assertRaises(ValueError):
            hands.validate_fields("pp90m1", {"notetrackSoundMap": f"{cue} bw_cf_7175"}, False)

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

    def test_limit_rechamber_track_to_the_interval(self):
        for frames, rate, window in ((28, 30, 0.628), (30, 30, 0.556), (35, 30, 0.933)):
            adjusted = hands.cycle_rate(frames, rate, window)
            self.assertAlmostEqual(frames / adjusted, window)
            self.assertEqual(hands.cycle_rate(frames, adjusted, window), adjusted)
        self.assertEqual(hands.cycle_rate(28, 30, 0.933), 30)
        self.assertEqual(hands.cycle_rate(14, 30, 0.672), 30)
        for args in ((0, 30, 0.5), (28, 0, 1), (10, 30, float("nan")), (28, 30, 0.1)):
            with self.assertRaises(ValueError):
                hands.cycle_rate(*args)

    def test_draw_has_one_sound_per_perspective(self):
        for uid in ("mg36", "m14classic", "ksg12", "mp412", "g3"):
            with self.subTest(uid=uid):
                item = {"raiseSound": "world", "raiseSoundPlayer": "owner"}
                hands.first_draw(item, uid)
                self.assertEqual(len(item), 2)
                item["firstRaiseAnim"] = "draw"
                hands.first_draw(item, uid)
                self.assertEqual(item["firstRaiseSound"], "world")
                if uid in {"mp412", "g3"}:
                    self.assertNotIn("firstRaiseSoundPlayer", item)
                else:
                    self.assertEqual(item["firstRaiseSoundPlayer"], "owner")
                item["firstRaiseSound"] = "custom"
                item["firstRaiseSoundPlayer"] = "special"
                before = item.copy()
                hands.first_draw(item, uid)
                self.assertEqual(before, item)

    def test_draw_does_not_invent_missing_sounds(self):
        fields = {"firstRaiseAnim": "draw", "raiseSoundPlayer": "owner"}
        hands.first_draw(fields, "s12")
        self.assertNotIn("firstRaiseSound", fields)
        self.assertEqual(fields["firstRaiseSoundPlayer"], "owner")
        hands.first_draw(fields, "s12")
        self.assertEqual(len(fields), 3)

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
