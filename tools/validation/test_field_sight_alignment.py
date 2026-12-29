"""Sight alignment on synthetic tracks and stock-free weapon fixtures."""

from dataclasses import replace
from math import atan2, cos, degrees, radians, sin
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_profiles
from field_bolt import Clip
from field_feed import Motion, apply, dot
import field_sight_alignment as align


ZONE = SimpleNamespace(slots=("", "tag_ads", "unused", "sight_note"))


def encode(fields):
    return ("WEAPONFILE" + "".join(f"\\{k}\\{v}" for k, v in fields.items())).encode("ascii")


def fixture(frames=13):
    # A non-identity input catches rotations applied about the wrong frame.
    a = radians(16) * 0.5
    yaw = (0, 0, round(32767 * sin(a)), round(32767 * cos(a)))
    return Clip(
        b"", frames, [(3, 0.1), (3, 0.9)],
        {1: [(0, yaw), (frames, tuple(-x for x in yaw))]},
        {1: [(0, (1, 2, 3)), (frames, (2, 3, 4))]},
    )


class SightAlignmentTests(unittest.TestCase):
    def test_up_and_down_are_continuous(self):
        for sight, uid, (height, pitch) in (
            (sight, uid, calibration)
            for sight in ("reflex", "eotech")
            for uid, calibration in align.reviewed(sight).items()
        ):
            n = 12 if uid in {"hs10", "hk21"} else 13
            src = fixture(n)
            base = Motion(ZONE, src)
            a = Motion(ZONE, align.fit(ZONE, src, uid, "up", sight=sight))
            b = Motion(ZONE, align.fit(ZONE, src, uid, "down", sight=sight))
            for track in (a, b):
                self.assertEqual(track.source.notes, src.notes)
                self.assertEqual(track.source.frames, src.frames)
                self.assertEqual(set(track.source.rotations), {1})
                self.assertEqual(set(track.source.positions), {1})
            previous = 0.0
            for i in range(n + 1):
                up = a.p("tag_ads", i)
                before = base.p("tag_ads", i)
                down = b.p("tag_ads", n - i)
                self.assertEqual(up[:2], before[:2])
                dz = up[2] - before[2]
                self.assertAlmostEqual(dz, down[2] - base.p("tag_ads", n-i)[2])
                self.assertGreaterEqual(abs(dz), previous)
                previous = abs(dz)
                direction = a.r("tag_ads", i)
                self.assertAlmostEqual(dot(direction, b.r("tag_ads", n-i)), 1.0, places=7)
                actual = apply(direction, (0, 0, 1))
                degrees_y = degrees(atan2(actual[0], actual[2]))
                self.assertAlmostEqual(degrees_y, pitch * dz / height, delta=0.005)
                if i == 0:
                    self.assertAlmostEqual(dot(direction, base.r("tag_ads", 0)), 1.0)
                    self.assertEqual(dz, 0.0)
            self.assertAlmostEqual(dz, height)
            self.assertEqual(src, fixture(n))

    def test_attachment_pairs_and_idempotence(self):
        selected = align.targets()
        self.assertEqual(len(selected), 55)
        self.assertEqual(set(selected.values()), set(align.REFLEX))
        for uid, info in arsenal_profiles.PROFILES.items():
            for parts in arsenal_profiles.variants(info):
                path = "weapons/mp/" + arsenal_profiles.weapon_name(uid, parts)
                applies = uid in align.REFLEX and "reflex" in parts
                self.assertEqual(path in selected, applies)
                if not applies:
                    continue
                self.assertEqual(selected[path], uid)
                fields = {
                    "riseTime": "0.5", "idleAnim": "untouched", "descentTime": "0.11",
                    **{k: align.name(uid, d) for k, d in align.DIRECTIONS.items()},
                }
                updated = align.update(uid, encode(fields))
                fields.update({k: align.name(uid, d, fitted=True) for k, d in align.DIRECTIONS.items()})
                self.assertEqual(updated, encode(fields))
                self.assertEqual(align.update(uid, updated), updated)
                fields["adsUpAnim"] = align.name(uid, "up")
                with self.assertRaises(ValueError):
                    align.update(uid, encode(fields))

    def test_commando_holographic_uses_a_separate_pair(self):
        uid = "m4commando"
        sight = "eotech"
        selected = align.targets(sight=sight)
        self.assertEqual(len(selected), 5)
        self.assertEqual(set(selected.values()), {uid})
        self.assertFalse(selected.keys() & align.targets().keys())
        self.assertTrue(all("_eotech_" in key for key in selected))
        original = {k: align.name(uid, d, sight=sight) for k, d in align.DIRECTIONS.items()}
        corrected = {
            k: align.name(uid, d, fitted=True, sight=sight)
            for k, d in align.DIRECTIONS.items()
        }
        source = encode({**original, "idleAnim": "preserved"})
        output = encode({**corrected, "idleAnim": "preserved"})
        self.assertEqual(align.update(uid, source, sight=sight), output)
        self.assertEqual(align.update(uid, output, sight=sight), output)
        with self.assertRaises(ValueError):
            align.update(uid, source)
        with self.assertRaises(ValueError):
            align.name("galil", "up", sight=sight)
        with self.assertRaises(ValueError):
            align.targets(sight="thermal")
        stored = {}
        reel = SimpleNamespace(slot=ZONE.slots.index, store=stored.__setitem__)
        pairs = {key: fixture() for key in original.values()}
        align.assemble(ZONE, pairs, reel, sight=sight)
        self.assertEqual(set(stored), set(corrected.values()))
        for key in stored:
            self.assertEqual(stored[key].notes, fixture().notes)
        with self.assertRaises(ValueError):
            align.assemble(ZONE, pairs, reel)

    def test_only_the_approved_rail_inputs(self):
        with self.assertRaises(ValueError):
            align.name("stock", "up")
        with self.assertRaises(ValueError):
            align.name("fulluzi", "other")
        with self.assertRaises(ValueError):
            align.fit(ZONE, fixture(11), "galil", "up")
        clip = fixture()
        with self.assertRaises(ValueError):
            align.fit(ZONE, replace(clip, positions={1: [], 2: []}), "g11", "up")
        with self.assertRaises(ValueError):
            align.update("m4commando", b"WEAPONFILE\\adsUpAnim\\stock\\adsDownAnim\\stock")
        with self.assertRaises(ValueError):
            align.update("hk21", b"WEAPONFILE\\a\\1\\a\\1")
        with self.assertRaises(ValueError):
            align.assemble(ZONE, {}, None)


if __name__ == "__main__":
    unittest.main()
