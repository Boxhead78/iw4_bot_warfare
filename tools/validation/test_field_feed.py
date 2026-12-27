"""Synthetic action tests. No game files or proprietary tracks are required."""

import math
import unittest
from types import SimpleNamespace

import field_bolt
import field_feed as motion


class FeedTest(unittest.TestCase):
    def assertVector(self, p, q):
        self.assertAlmostEqual(math.dist(p, q), 0.0, places=5)

    def test_elbow_follows_the_loading_hand_without_stretching(self):
        straight = (0.0, 0.0, 0.0, 1.0)
        initial = motion.unit((0.0, 0.0, 1.0, 1.0))
        fingers = motion.unit((0.0, 1.0, 2.0, 3.0))
        for shift in (-4.0, 0.0, 5.0):
            wrist = (11.0, 6.0, shift)
            upper, lower = (10.0, 0.0, 0.0), (9.0, 0.0, 0.0)
            a, b, c = motion.reach((straight, initial, fingers), (upper, lower), wrist, "test")
            elbow = motion.apply(a, upper)
            arm = motion.apply(motion.product(a, b), lower)
            self.assertAlmostEqual(math.hypot(*elbow), 10.0)
            self.assertAlmostEqual(math.hypot(*arm), 9.0)
            self.assertVector(motion.add(elbow, arm), wrist)
            self.assertVector(motion.product(motion.product(a, b), c), motion.product(initial, fingers))
        with self.assertRaisesRegex(ValueError, "out of reach"):
            motion.reach((straight, initial, fingers), (upper, lower), (25.0, 0.0, 0.0), "test")

    def test_index_preserves_the_impulse_then_advances_one_tube(self):
        zone = SimpleNamespace(slots=["", "tag_weapon", "j_reload_plate", "end", "weap_spas12_open_plr"])
        start = (0, 0, 0, 32767)
        clip = field_bolt.Clip(
            bytes(88), 4, [(3, 1.0)], {1: [(0, start), (4, start)]}, {1: [(0, (0, 0, 0)), (4, (1.0, 0.0, 0.0))]}
        )
        firing = motion.index_group(zone, clip)
        self.assertEqual(firing.frames, 14)
        self.assertEqual(firing.notes, [(4, 5 / 14), (3, 1.0)])
        self.assertEqual(firing.positions[1][:2], clip.positions[1])
        self.assertEqual(firing.rotations[1][:2], clip.rotations[1])
        self.assertIsNone(firing.positions[2])
        for frame in range(6):
            self.assertVector(motion.along(firing.rotations[2], frame, True), (0.0, 0.0, 0.0, 1.0))
        end = motion.along(firing.rotations[2], 14, True)
        self.assertVector(motion.apply(end, (0.0, 1.0, 0.0)), (0.0, 0.0, 1.0))
        self.assertEqual(clip.frames, 4)
        self.assertNotIn(2, clip.rotations)

    def test_all_actions_have_separate_names_and_supported_rates(self):
        labels = {motion.label(key) for key in motion.ACTIONS}
        self.assertEqual(len(labels), 11)
        self.assertTrue(all(x.startswith("viewmodel_bw_") for x in labels))
        self.assertEqual({rate for _, _, rate in motion.ACTIONS.values()}, {24, 30})

    def test_limits_and_source_layout_are_checked(self):
        clip = field_bolt.Clip(bytes(88), 256, [], {}, {})
        with self.assertRaises(ValueError):
            field_bolt.pack(clip)
        clip.frames = 14
        for bad in (0, 121):
            with self.assertRaises(ValueError):
                field_bolt.pack(clip, fps=bad)
        with self.assertRaises(ValueError):
            field_bolt.pack(clip, label="not_a_hand_action")
        with self.assertRaises(ValueError):
            motion.index_group(SimpleNamespace(slots=[]), clip)
