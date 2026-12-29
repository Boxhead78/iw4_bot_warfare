"""Only the locked-open slide is retargeted on empty pistol reloads."""

import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from field_bolt import Clip
from field_feed import Motion
from field_slide import lock_open, slide_curve


class SlideTests(unittest.TestCase):
    def test_release_respects_both_seats_and_stops(self):
        source = [-3.02, -3.02, -3.02, -3.02, -1.52, -0.02]
        positions = slide_curve(source, 2, 4, 10, -2.0, 0)
        self.assertEqual(len(positions), 11)
        self.assertEqual(positions[:7], [-2.0] * 7)
        self.assertEqual(positions[7:], [-1.5, -1.0, -0.5, 0])

    def test_preserves_motion_and_events(self):
        zone = SimpleNamespace(slots=["", "j_bolt", "j_wrist_le", "tag_clip", "seat", "close"])
        old = Clip(
            b"", 6, [(4, 0.4), (5, 0.8)], {1: None, 2: None, 3: None},
            {1: [(0, (-2, 1, 0)), (3, (-5, 0, 0)), (6, (0, 0, 0))],
             2: [(0, (1, 2, 3))], 3: [(0, (4, 5, 6))]},
        )
        source = Clip(
            b"", 4, [], {1: None},
            {1: [(0, (-3, 0, 0)), (3, (-3, 0, 0)), (4, (0, 0, 0))]},
        )
        fixed = lock_open(zone, old, Motion(zone, source), 2, 2)
        self.assertEqual(fixed.notes, old.notes)
        self.assertEqual(fixed.frames, old.frames)
        self.assertEqual(fixed.rotations, old.rotations)
        self.assertEqual(fixed.positions[2], old.positions[2])
        self.assertEqual(fixed.positions[3], old.positions[3])
        self.assertEqual(old.positions[1][1][1][0], -5)
        for t, p in fixed.positions[1]:
            self.assertEqual(p[1:], Motion(zone, old).p("j_bolt", t)[1:])
            self.assertEqual(p[0], min(0, max(-2, t - 6)))
        again = lock_open(zone, fixed, Motion(zone, source), 2, 2)
        self.assertEqual(again, fixed)

    def test_rejects_unrelated_or_unsafe_tracks(self):
        for source in ([-1, -2, 0], [1, 1, 0], [0, 0, 0], [-1, -1, 0, -1, 0], [math.nan, -1, 0]):
            with self.subTest(source=source), self.assertRaises(ValueError):
                slide_curve(source, 1, 1, 2, -2, 0)
        for a, b in ((0, 1), (2, 1), (1, 2), (-1, 1), (1, 0)):
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                slide_curve([-1, -1, 0], a, b, 2, -2, 0)


if __name__ == "__main__":
    unittest.main()
