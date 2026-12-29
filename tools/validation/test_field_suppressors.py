"""Checks for the opt-in T5 suppressor supplement. No local game data needed."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
import field_suppressors


class SuppressorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = arsenal_profiles.weapon_files(compact=True, recordings=True, classic=True)
        cls.targets = field_suppressors.targets()

    def test_only_matching_weapons_and_only_two_shot_fields(self):
        names = {
            "asp": ("usp", ("fmj_silencer", "silencer_none", "silencer_xmags")),
            "pm63": ("uzi", ("fmj_silencer", "reflex_silencer", "silencer_none", "silencer_xmags")),
        }
        self.assertEqual(self.targets, {
            f"weapons/mp/{family}_{pair}_bw{uid}_mp": uid
            for uid, (family, pairs) in names.items()
            for pair in pairs
        })
        touched = set()
        for path, before in self.raw.items():
            after = field_suppressors.update(path, before)
            if before == after:
                continue
            uid = self.targets[path]
            keys = before.decode("ascii").split("\\")
            now = after.decode("ascii").split("\\")
            self.assertEqual(keys[0], "WEAPONFILE")
            self.assertEqual(keys[1::2], now[1::2])
            self.assertEqual(
                {field: new for field, old, new in zip(keys[1::2], keys[2::2], now[2::2], strict=True)
                 if old != new},
                {"fireSound": f"bw_w_{uid}_sd_world", "fireSoundPlayer": f"bw_w_{uid}_sd_owner"},
            )
            self.assertEqual(field_suppressors.update(path, after), after)
            touched.add(path)
        self.assertEqual(touched, set(self.targets))

    def test_reject_stale_mixed_and_malformed_rows(self):
        path = "weapons/mp/usp_silencer_none_bwasp_mp"
        row = self.raw[path]
        for old, new in [
            (b"\\silenced\\1", b"\\silenced\\0"),
            (b"weap_usp45sd_fire_npc", b"bw_w_asp_sd_world"),
            (b"weap_usp45sd_fire_plr", b"weap_skorpionsd_fire_plr"),
            (b"weap_usp45sd_fire_plr", b""),
            (b"WEAPONFILE", b"OTHER"),
        ]:
            with self.subTest(field=old, substitute=new), self.assertRaises(ValueError):
                field_suppressors.update(path, row.replace(old, new))
        for invalid in (
            b"\\extra", b"\\silenced\\1", b"\\lastShotSoundPlayer\\stale",
            b"\\lastShotSound\\stale", b"\\fireSoundPlayerAkimbo\\stale",
        ):
            with self.subTest(suffix=invalid), self.assertRaises(ValueError):
                field_suppressors.update(path, row + invalid)

    def test_other_aliases_must_be_preserved(self):
        for name in (
            "weapons/mp/usp_silencer_none_bwother_mp",
            "weapons/mp/usp_none_none_bwasp_mp",
            "weapons/mp/usp_silencer_none_bwasp_mp_extra",
            "weapons/mp/pm63_mp",
            "weapons/mp/uzi_silencer_xmags_mp",
            "ui_mp/uiscript.txt",
        ):
            self.assertEqual(field_suppressors.update(name, b"opaque"), b"opaque")


if __name__ == "__main__":
    unittest.main()
