"""Bounds for the actual IW4 recoil keys applied by the weapon generator."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import arsenal_profiles as guns
import strike_weapons


def midpoint(w, pos):
    return sum(w[pos + "ViewKickPitch" + end] for end in ("Min", "Max")) / 2


class RecoilTests(unittest.TestCase):
    def test_primary_bursts_can_settle_and_hip_fire_keeps_aim_drift(self):
        for key, info in guns.PROFILES.items():
            w = guns.definition(info, ())
            if w["weaponClass"] not in {"smg", "mg", "rifle"} or info.single:
                continue
            with self.subTest(key=key):
                self.assertLess(w["adsViewKickPitchMin"], 0)
                drift = midpoint(w, "ads")
                self.assertGreater(drift, 6)
                self.assertLess(drift, 33)
                self.assertLess(w["adsGunKickPitchMax"], 24)
                self.assertAlmostEqual(drift, midpoint(w, "hip"), places=2)
                self.assertAlmostEqual(w["adsViewKickYawMin"] + w["adsViewKickYawMax"], 0)
                self.assertGreater(w["adsViewKickCenterSpeed"], 1400)

    def test_attachments_scale_both_axes_without_changing_recovery(self):
        for key, info in guns.PROFILES.items():
            base = guns.definition(info, ())
            for pair in guns.variants(info):
                factor = (1.12 if "rof" in pair else 1) * (0.76 if "grip" in pair else 1)
                w = guns.definition(info, pair)
                for pos in ("ads", "hip"):
                    for axis in ("ViewKickPitchMax", "ViewKickYawMin", "GunKickPitchMax", "GunKickYawMax"):
                        self.assertAlmostEqual(w[pos + axis], base[pos + axis] * factor, delta=0.012, msg=key)
                    for suffix in ("ViewKickCenterSpeed", "GunKickSpeedDecay"):
                        self.assertEqual(w[pos + suffix], base[pos + suffix], key)

    def test_special_equipment_and_slow_fire_remain_distinct(self):
        guided = strike_weapons.definition(False)
        rotary = strike_weapons.definition(True)
        self.assertLess(guided["adsGunKickPitchMax"], 0)
        self.assertGreater(midpoint(guided, "ads"), 50)
        self.assertLess(midpoint(rotary, "ads"), 14)
        self.assertLess(rotary["adsViewKickPitchMin"], 0)
        for key in ("stakeout", "s12", "ksg12", "l118a"):
            w = guns.definition(guns.PROFILES[key], ())
            self.assertGreater(midpoint(w, "ads"), 42)
            self.assertGreater(w["adsViewKickPitchMin"], 0)


if __name__ == "__main__":
    unittest.main()
