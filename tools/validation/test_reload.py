"""A weapon's ready rounds, reserve, sound events and reload timing must agree."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import arsenal_profiles as guns
import arsenal_reload as acts
import strike_weapons as streaks


def unpack(data):
    fields = data.decode("ascii").split("\\")
    assert fields[0] == "WEAPONFILE" and len(fields) % 2 == 1
    return dict(zip(fields[1::2], fields[2::2]))


class ReloadContract(unittest.TestCase):
    def test_issue_uses_base_magazine_and_never_grants_free_ammunition_for_xmags(self):
        for key, info in guns.PROFILES.items():
            first = guns.definition(info, ())
            for combo in guns.variants(info):
                w = guns.definition(info, combo)
                with self.subTest(key=key, combo=combo):
                    self.assertEqual(w["clipSize"], info.capacity("xmags" in combo))
                    self.assertLessEqual(w["clipSize"], w["startAmmo"])
                    self.assertLess(w["startAmmo"], w["maxAmmo"])
                    for name in ("startAmmo", "maxAmmo"):
                        self.assertEqual(w[name], first[name])

    def test_box_and_cluster_insert_on_contact_in_both_reload_states(self):
        for key in ("m1216", "s12", "usas12"):
            info = guns.PROFILES[key]
            add = acts.seating_ms(info)
            for duration, frames in ((info.reload, 66), (info.empty, 86)):
                self.assertAlmostEqual(add, 50 * duration / frames, delta=1.0, msg=key)

    def test_issue_matches_measured_mw2_families(self):
        # Expected values are (clip, initial spare, maximum spare).
        for key, normal, extended in (
            ("type25", (30, 60, 180), (40, 50, 180)),
            ("g36c", (30, 60, 180), (45, 45, 180)),
            ("service", (7, 14, 42), (10, 11, 42)),
            ("mp932", (32, 64, 192), (48, 48, 192)),
            ("r700", (4, 12, 36), (6, 10, 36)),
            ("l118a", (5, 15, 40), (7, 13, 40)),
            ("dsr50", (5, 15, 40), (7, 13, 40)),
            ("r870", (8, 24, 64), (11, 21, 64)),
            ("w1200", (7, 21, 56), (10, 18, 56)),
            ("ksg", (14, 42, 112), (20, 36, 112)),
            ("ksg12", (12, 36, 96), (16, 32, 96)),
            ("usas12", (6, 6, 24), (9, 3, 24)),
            ("hs10", (4, 16, 40), (6, 14, 40)),
            ("s12", (10, 10, 40), (14, 6, 40)),
            ("m1216", (16, 16, 64), (20, 12, 64)),
            ("m249saw", (100, 100, 300), (150, 50, 300)),
            ("m60e4", (100, 100, 300), (150, 50, 300)),
        ):
            for combo, expected in (((), normal), (("xmags",), extended)):
                w = guns.definition(guns.PROFILES[key], combo)
                self.assertEqual(
                    (w["clipSize"], w["startAmmo"] - w["clipSize"], w["maxAmmo"]), expected, (key, combo)
                )

    def test_first_person_reload_survives_the_raw_weapon_serializer(self):
        files = guns.weapon_files()
        for key, info in guns.PROFILES.items():
            for combo in guns.variants(info):
                gun = guns.weapon_name(key, combo)
                fields = unpack(files["weapons/mp/" + gun])
                with self.subTest(gun=gun):
                    self.assertEqual(fields["inheritsPerks"], "1")
                    self.assertTrue(fields["reloadSound"].endswith("_npc"))
                    self.assertTrue(fields["reloadEmptySound"].endswith("_npc"))
                    if fields.get("segmentedReload") == "1":
                        if key == "hs10":
                            self.assertEqual(fields["notetrackSoundMap"], acts.player_notes(info))
                            self.assertEqual(fields["reloadAmmoAdd"], "1")
                            self.assertEqual(fields["reloadStartAdd"], "1")
                            self.assertLess(float(fields["reloadStartAddTime"]), float(fields["reloadStartTime"]))
                            for event in ("start", "loop", "end"):
                                self.assertIn(f"weap_m4benelli_{event}_plr", fields["notetrackSoundMap"])
                            continue
                        self.assertNotIn("notetrackSoundMap", fields)
                        for part in ("Start", "", "Empty", "End"):
                            self.assertTrue(fields["reload" + part + "SoundPlayer"].endswith("_plr"))
                        self.assertEqual(fields["reloadAmmoAdd"], "1")
                        self.assertEqual(fields["reloadStartAdd"], "0")
                        continue
                    table = fields["notetrackSoundMap"]
                    self.assertNotIn("\r", table)
                    self.assertEqual(table, acts.player_notes(info))
                    entries = [line.split(" ") for line in table.splitlines()]
                    self.assertLessEqual(len(entries), 16)
                    self.assertEqual(len(dict(entries)), len(entries))
                    for src, dst in entries:
                        for name in (src, dst):
                            self.assertRegex(name, r"^weap_[a-z0-9_]+_plr$")
                            self.assertNotIn("_fire_", name)
                    self.assertTrue(any("clipin" in src for src, dst in entries))
                    self.assertTrue(any("clipout" in src for src, dst in entries))

    def test_notes_are_bound_to_the_mounted_multiplayer_hand_actions(self):
        for key, action in (
            ("type25", "tavor_clipin"),
            ("type25", "tavor_chamber"),
            ("service", "usp45_lift"),
            ("g3", "fnfal_clipin"),
            ("g36c", "m4carbine_chamber_close"),
            ("skorpion", "mp5k_chamber"),
            ("mp44", "fnfal_chamber"),
            ("m60e4", "rpd_close"),
            ("m249saw", "rpd_clipin"),
            ("dsr50", "cheytac_bolt_open"),
        ):
            d = guns.definition(guns.PROFILES[key], ())
            notes = dict(e.split() for e in d["notetrackSoundMap"].splitlines())
            event = "weap_" + action + "_plr"
            self.assertEqual(notes[event], event)

    def test_normal_and_empty_reload_commit_before_the_end(self):
        for key, info in guns.PROFILES.items():
            for combo in guns.variants(info):
                d = guns.definition(info, combo)
                add = d["reloadAddTime"]
                self.assertGreater(add, 0)
                self.assertLess(add, min(d["reloadTime"], d["reloadEmptyTime"]), (key, combo))
        for key, ms in (("type25", 1411), ("m249saw", 4553), ("g36c", 1278), ("r700", 271), ("w1200", 338)):
            self.assertAlmostEqual(guns.definition(guns.PROFILES[key], ())["reloadAddTime"], ms / 1000)

    def test_issued_weapons_are_finite_and_have_independent_events(self):
        for compact in (True, False):
            files = streaks.files(compact=compact)
            for name, start, spares, event in (
                (streaks.BELT, 150, 0, "rpd_close"),
                (streaks.LAUNCHER, 6, 6, "m79_clipin"),
            ):
                fields = unpack(files["weapons/mp/" + name])
                self.assertEqual(int(fields["startAmmo"]), start + spares)
                self.assertEqual(int(fields["clipSize"]), start)
                self.assertEqual(fields["noAmmoPickup"], "1")
                self.assertEqual(fields["inheritsPerks"], "0")
                self.assertIn("weap_" + event + "_plr", fields["notetrackSoundMap"])
            war = unpack(files["weapons/mp/" + streaks.LAUNCHER])
            self.assertEqual(war["reloadTime"], "2.4")
            self.assertAlmostEqual(float(war["reloadAddTime"]), round(2400 * 58 / 93) / 1000)


if __name__ == "__main__":
    unittest.main()
