"""Verify the opt-in T6 effects without a game install or private recordings."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
import field_action_sounds as effects
import field_native


def mapping(raw):
    pairs = raw.decode("ascii").split("\\")
    return dict(zip(pairs[1::2], pairs[2::2], strict=True))


class ActionSounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(field_native, "files", return_value={}):
            cls.inputs = arsenal_profiles.weapon_files(
                compact=True, recordings=True, classic=True, handling_game=Path(".")
            )
        cls.targets = effects.targets()

    def test_exact_profiles_and_both_perspectives(self):
        ammo = {"ksg": 655, "pdw57": 566, "executioner": 716,
                "b23r": 593, "fiveseven": 593, "kap40": 593, "tac45": 593}
        counts = dict.fromkeys(ammo, 0)
        for path, before in self.inputs.items():
            raw = effects.update(path, before)
            if path not in self.targets:
                self.assertEqual(raw, before)
                continue
            uid = self.targets[path]
            counts[uid] += 1
            prev, new = mapping(before), mapping(raw)
            self.assertEqual(tuple(prev), tuple(new))
            self.assertEqual(raw, effects.update(path, raw))
            self.assertEqual(new["emptyFireSoundPlayer"], f"bw_cf_{ammo[uid]}")
            self.assertEqual(new["emptyFireSound"], f"bw_cf_{ammo[uid] + 1}")
            expected = set() if uid == "executioner" else {"emptyFireSoundPlayer", "emptyFireSound"}
            if uid not in {"ksg", "pdw57"}:
                self.assertEqual(new["meleeSwipeSoundPlayer"], "bw_w_t6_sidearm_owner")
                self.assertEqual(new["meleeSwipeSound"], "bw_w_t6_sidearm_world")
                expected.update(["meleeSwipeSound", "meleeSwipeSoundPlayer"])
            self.assertEqual({k for k in prev if prev[k] != new[k]}, expected)
        self.assertEqual(counts, {"ksg": 11, "pdw57": 11, "executioner": 2,
                                  "b23r": 11, "fiveseven": 7, "kap40": 11, "tac45": 7})
        self.assertEqual(len(self.targets), sum(counts.values()))

    def test_reject_stale_mixed_and_malformed_fields(self):
        path = "weapons/mp/beretta393_none_none_bwb23r_mp"
        before = self.inputs[path]
        for old, new in (
            (b"\\emptyFireSoundPlayer\\bw_cf_716", b"\\emptyFireSoundPlayer\\bw_cf_593"),
            (b"\\emptyFireSound\\bw_cf_717", b"\\emptyFireSound\\stale"),
            (b"\\meleeSwipeSound\\bw_cf_565", b"\\meleeSwipeSound\\bw_w_t6_sidearm_world"),
            (b"\\meleeSwipeSoundPlayer\\bw_cf_564", b"\\meleeSwipeSoundPlayer\\"),
            (b"WEAPONFILE", b"OTHER"),
        ):
            self.assertIn(old, before)
            with self.subTest(field=old), self.assertRaises(ValueError):
                effects.update(path, before.replace(old, new))
        for invalid in (b"\\extra", b"\\emptyFireSoundPlayer\\bw_cf_716"):
            with self.assertRaises(ValueError):
                effects.update(path, before + invalid)
        self.assertEqual(effects.update("weapons/mp/beretta393_mp", b"native"), b"native")

    def test_local_mix_and_delay(self):
        try:
            import numpy as np
            import scipy
        except ModuleNotFoundError:
            self.skipTest("Optional audio tools are unavailable")
        with self.assertRaises(ValueError):
            effects.render(bytes(2048))
        swing = np.zeros((3000, 2))
        cloth = np.ones((1000, 2))
        joined = effects._layer(swing, cloth)
        self.assertEqual(joined.shape, (3205, 2))
        self.assertFalse(joined[:2205].any())
        self.assertTrue((joined[2205:] == 1).all())

        # Independent noise packets exercise the local formatter, not any
        # material from the original games.
        rng = np.random.default_rng(42)
        clips = {i: rng.normal(0, 0.02, (n, 2)) for i, (_, n) in effects.SAMPLES.items()}
        with patch.object(effects, "_samples", return_value=clips):
            sounds, notes = effects.render(b"")
        self.assertEqual(tuple(sounds), effects.SWING)
        for i, (name, (takes, mix)) in enumerate(sounds.items()):
            self.assertEqual((mix["channel"], mix["rate"], mix["channels"]), (16 if i else 17, 22050, 1))
            self.assertEqual(len(takes), 3 if i else 6)
            self.assertEqual(len(set(takes)), len(takes))
            self.assertEqual({row["events"][0][0] for row in notes[name]}, {828, 829, 830})
            for row, packet in zip(notes[name], takes, strict=True):
                self.assertEqual(row["samples"] * 2, len(packet))
                x = np.frombuffer(packet, dtype="<i2") * (mix["gain"] / 32768)
                sums = np.concatenate(([0.0], np.cumsum(x ** 2)))
                for width, cap in ((1102, -19.96 if i else -21.62), (4410, -24.55 if i else -26.21)):
                    peak = np.max(sums[width:] - sums[:-width]) / width
                    self.assertGreater(peak, 0)
                    self.assertLessEqual(10 * np.log10(peak), cap + 0.01)
                self.assertEqual([offset for _, _, offset in row["events"]], [0] if i else [0, 50])
                if not i:
                    self.assertIn(row["events"][1][0], {976, 977})
                    self.assertTrue(150 <= row["events"][0][1] <= 250)
                    self.assertTrue(-88 <= row["events"][1][1] <= 50)


if __name__ == "__main__":
    unittest.main()
