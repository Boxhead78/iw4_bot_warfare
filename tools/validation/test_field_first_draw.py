"""Verify the opt-in prepared first-raise track without any game assets."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
import field_first_draw as draw
import field_handling
import field_native


def encode(fields, native=False):
    data = "WEAPONFILE" + "".join(f"\\{k}\\{v}" for k, v in fields.items())
    if native:
        data += "\\guidedMissileType\\None" * 2
    return data.encode("ascii")


class FirstLiftTests(unittest.TestCase):
    def test_existing_profile_matrix(self):
        with patch.object(field_native, "files", return_value={}):
            files = arsenal_profiles.weapon_files(
                compact=True, recordings=True, classic=True, handling_game=Path(".")
            )
        targets = draw.targets()
        self.assertEqual(len(draw.PROFILES), 63)
        self.assertEqual(len(targets), 707)
        reviewed = 0
        for path, uid in targets.items():
            if uid not in draw.PROFILES:
                continue
            _, values = draw.unpack(files[path], uid)
            field_handling.first_draw(values, uid)
            old = encode(values)
            new = draw.update(uid, old)
            _, actual = draw.unpack(new, uid)
            self.assertEqual(draw.update(uid, new), new)
            self.assertEqual(actual["firstRaiseAnim"], draw.label(uid))
            self.assertEqual(actual["firstRaiseSoundPlayer"], "")
            marked = values["firstRaiseSoundPlayer"]
            labels = actual["notetrackSoundMap"].splitlines()
            self.assertEqual(labels[-1], f"{marked} {marked}")
            self.assertEqual(labels[:-1], values["notetrackSoundMap"].splitlines())
            self.assertLessEqual(len(labels), 16)
            self.assertEqual({k for k in actual if values[k] != actual[k]},
                             {"firstRaiseSoundPlayer", "firstRaiseAnim", "notetrackSoundMap"})
            reviewed += 1
        self.assertEqual(reviewed, 704)

    def test_shared_regular_and_quick_raises_and_other_options_are_unchanged(self):
        for uid, (source, _) in draw.NATIVE.items():
            row = {
                "raiseAnim": source,
                "quickRaiseAnim": source,
                "firstRaiseAnim": source,
                "raiseSound": "bw_cf_013",
                "firstRaiseSound": "",
                "firstRaiseSoundPlayer": "bw_cf_014",
                "notetrackSoundMap": "other bw_cf_051",
            }
            if uid == "m40a3":
                row.update(
                    segmentedReload="1", reloadStartAdd="1", reloadAmmoAdd="1",
                    reloadTime="0.43333", reloadStartTime="1.13", reloadEndTime="0.76666",
                    reloadStartAnim="viewmodel_M40a3_reload_intro", reloadAnim="viewmodel_M40a3_reload_loop",
                    reloadEndAnim="viewmodel_M40a3_reload_out",
                    reloadStartSound="", reloadSound="bw_cf_993",
                    reloadEmptySound="bw_cf_993", reloadEndSound="",
                )
            old = encode(row, native=True)
            data = draw.update(uid, old)
            _, result = draw.unpack(data, uid)
            self.assertEqual(result["firstRaiseSound"], row["raiseSound"])
            self.assertEqual(draw.update(uid, data), data)
            if uid == "m40a3":
                self.assertEqual(
                    [result[k] for k in ("reloadStartSound", "reloadSound", "reloadEmptySound", "reloadEndSound")],
                    ["bw_cf_066", "bw_cf_065", "bw_cf_065", "bw_cf_067"],
                )
                for key in ("reloadStartTime", "reloadStartSound", "reloadEndSound", "reloadSoundPlayer"):
                    for base in (row, result):
                        with self.subTest(key=key), self.assertRaises(ValueError):
                            draw.update(uid, encode({**base, key: "stale"}))
            self.assertEqual(result["raiseAnim"], source)
            self.assertEqual(result["quickRaiseAnim"], source)
            self.assertEqual(data.count(b"\\guidedMissileType\\None"), 2)
            for key, wrong in (
                ("firstRaiseAnim", "foreign"),
                ("firstRaiseSoundPlayer", "bw_cf_015"),
                ("notetrackSoundMap", "other bw_cf_014"),
                ("notetrackSoundMap", "a sample\na sample"),
                ("notetrackSoundMap", "\n".join(f"a{i} sample" for i in range(16))),
            ):
                with self.subTest(key=key, bad=wrong), self.assertRaises(ValueError):
                    draw.update(uid, encode({**row, key: wrong}))
            with self.assertRaises(ValueError):
                draw.update(uid, old + b"\\raiseAnim\\stray")

    def test_peacekeeper_cue_map_and_contact(self):
        uid = "peacekeeper"
        row = dict(
            firstRaiseAnim="viewmodel_peacekeeper_grip_first_raise",
            reloadAnim="viewmodel_peacekeeper_grip_fastmag_quick",
            reloadEmptyAnim="viewmodel_peacekeeper_grip_fastmag_empty_quick",
            reloadTime="2", reloadEmptyTime="2.5", reloadAddTime="1.22",
            reloadSound="bw_cf_999", reloadSoundPlayer="bw_cf_999",
            reloadEmptySound="bw_cf_1000", reloadEmptySoundPlayer="bw_cf_1000",
            notetrackSoundMap="melee_knife_stab melee_knife_stab",
        )
        result = draw.update(uid, encode(row, native=True))
        _, fields = draw.unpack(result, uid)
        self.assertEqual(result, draw.update(uid, result))
        for key in ("reloadSound", "reloadEmptySound"):
            self.assertEqual(fields[key], row[key])
            self.assertEqual(fields[key + "Player"], "")
        notes = dict(row.split() for row in fields["notetrackSoundMap"].splitlines())
        self.assertEqual(len(notes), 8)
        self.assertEqual(notes["weap_hk416_bolt_back"], "bw_cf_1006")
        self.assertEqual(notes["weap_m16_chamber_close_plr"], "bw_cf_586")
        for add in (2 * 28 / 54, 2.5 * 28 / 69):
            self.assertLess(abs(float(fields["reloadAddTime"]) - add), 0.012)
        for key in ("reloadTime", "reloadEmptyTime", "reloadAddTime", "reloadSoundPlayer"):
            with self.assertRaises(ValueError):
                draw.update(uid, encode({**row, key: "stale"}))


if __name__ == "__main__":
    unittest.main()
