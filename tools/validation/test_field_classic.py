"""Coverage, opt-in and timing contracts for the local IW3/T5 build."""

from pathlib import Path
import copy
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles as profiles
import field_bindings as bindings
import field_local


def fields(raw):
    parts = raw.decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) != 1 + 2 * len(set(parts[1::2])):
        raise AssertionError("Invalid or repeated weapon field")
    return dict(zip(parts[1::2], parts[2::2], strict=True))


class ClassicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = bindings.load(profiles.PROFILES)
        cls.base = profiles.weapon_files(compact=True, recordings=True)
        cls.local = profiles.weapon_files(compact=True, recordings=True, classic=True)

    def test_opt_in_and_release_selection(self):
        for compact, recordings, extended in ((True, True, False), (False, True, True), (True, False, True)):
            with self.assertRaises(ValueError):
                profiles.weapon_files(compact=compact, recordings=recordings, extended=extended, classic=True)
        self.assertEqual(len({field_local.LOCAL_SHA, field_local.LOCAL_AUDIO_SHA,
                              field_local.LOCAL_CLASSIC_SHA, field_local.PUBLIC_SHA}), 4)
        self.assertEqual(self.local.keys(), self.base.keys())
        self.assertNotIn(b"bw_cf_", b"".join(self.base.values()))
        self.assertNotIn(b"viewmodel_bw_h_", b"".join(self.base.values()))

    def test_every_configuration_and_suppressor(self):
        clips = set()
        touched = 0
        self.assertEqual(len(self.plan), 39)
        for key, info in profiles.PROFILES.items():
            for at in profiles.variants(info):
                path = "weapons/mp/" + profiles.weapon_name(key, at)
                if key not in self.plan:
                    self.assertEqual(self.local[path], self.base[path], key)
                    continue
                touched += 1
                before, after = fields(self.base[path]), fields(self.local[path])
                entry = self.plan[key]
                expected = entry["main"].copy()
                if "silencer" in at:
                    expected.update(entry["silent"] or {key: before[key] for key in bindings.SHOT})
                self.assertEqual(after, {**before, **{k: str(v) for k, v in expected.items()}}, path)
                clips.update(v for k, v in after.items() if k.endswith("Anim") and v.startswith("viewmodel_bw_h_"))
                self.assertLessEqual(len(after["notetrackSoundMap"].splitlines()), 16)
                self.assertNotEqual(after["fireSound"], after["fireSoundPlayer"])
        self.assertEqual(touched, 461)
        self.assertEqual(len(clips), 476)

    def test_motion_plan_rejects_bad_cues(self):
        for key, value in (("idleAnim", "viewmodel_bw_h_psg1_5"),
                           ("fireSoundPlayer", "alien"), ("reloadAddTime", 0.0),
                           ("notetrackSoundMap", "bw_cf_003 bw_cf_004"),
                           ("notetrackSoundMap", "\n".join(f"bw_cf_{i:03d} bw_cf_{i:03d}" for i in range(17)))):
            entry = copy.deepcopy(self.plan["galil"])
            entry["main"][key] = value
            with self.assertRaises(ValueError):
                bindings.validate("galil", entry)

    def test_belt_cover_latch_and_separate_aperture(self):
        for key, seat, total in (("m60", 204, 281), ("m60e4", 214, 291), ("m249saw", 134, 155)):
            held = self.plan[key]["main"]["reloadAddTime"] * 1000
            self.assertAlmostEqual(held, profiles.PROFILES[key].reload * seat / total, delta=0.51)
        sliding = {"m249saw", "mk46", "mk48", "lsat"}
        for key in sliding | {"m60", "m60e4", "pkp"}:
            for at in profiles.variants(profiles.PROFILES[key]):
                path = "weapons/mp/" + profiles.weapon_name(key, at)
                hidden = fields(self.local[path])["hideTags"].splitlines()
                self.assertEqual("tag_rear_sight" in hidden, key in sliding and "reflex" in at)
                self.assertEqual("tag_red_dot" in hidden, "reflex" not in at)

    def test_individual_rounds(self):
        for key in ("w1200", "r700", "stakeout", "hs10"):
            row = self.plan[key]["main"]
            self.assertEqual(row["segmentedReload"], 1)
            self.assertEqual(row["reloadStartAdd"], 1)
            self.assertEqual(row["reloadAmmoAdd"], 1)
            self.assertLess(row["reloadStartAddTime"], row["reloadStartTime"])
            self.assertLess(row["reloadAddTime"], row["reloadTime"])
            self.assertGreater(row["reloadEndTime"], 0)
