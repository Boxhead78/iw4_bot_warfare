"""Firing motion and ammunition for individually reviewed MP definitions."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arsenal_profiles as profiles
import field_bindings


class LoadoutTests(unittest.TestCase):
    def test_ammunition_all_attachments(self):
        for uid, standard, extended, count in (("pm9", 32, 48, 11), ("falauto", 25, 34, 31), ("m8a1", 32, 40, 11)):
            info = profiles.PROFILES[uid]
            variants = list(profiles.variants(info, extended=True))
            self.assertEqual(len(variants), count)
            for pair in variants:
                with self.subTest(uid=uid, pair=pair):
                    row = profiles.definition(info, pair)
                    clip = extended if "xmags" in pair else standard
                    self.assertEqual(int(row["clipSize"]), clip)
                    self.assertEqual(int(row["startAmmo"]), 3 * standard)
                    self.assertEqual(int(row["maxAmmo"]), 6 * standard)

    def test_last_belt_round(self):
        info = profiles.PROFILES["m60"]
        row = field_bindings.load(profiles.PROFILES)["m60"]
        variants = list(profiles.variants(info, extended=True))
        self.assertEqual(len(variants), 11)
        for pair in variants:
            fields = profiles.definition(info, pair)
            field_bindings.apply(fields, row, pair)
            self.assertEqual(fields["lastShotAnim"], fields["fireAnim"])
            self.assertEqual(fields["adsLastShotAnim"], fields["adsFireAnim"])
            self.assertNotEqual(fields["fireAnim"], fields["adsFireAnim"])
            for name in ("fireAnim", "adsFireAnim"):
                self.assertTrue(fields[name].startswith("viewmodel_bw_h_m60_"))


if __name__ == "__main__":
    unittest.main()
