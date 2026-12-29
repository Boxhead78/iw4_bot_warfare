"""Synthetic regression tests for visible mounts in the linked armory."""

import struct
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validation import weapon_mount_contact as check


FLOOR = np.array([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]])
RAIL = np.array([[[0.1, 0.1, -0.1], [0.1, 0.1, 0.6], [0.3, 0.4, 0.3]]])
TAGS = [("body", frozenset(["j_gun"])), ("housing", frozenset(["tag_red_dot"])),
        ("rail", frozenset(["tag_red_dot"])), ("glass", frozenset(["tag_red_dot"]))]
STATES = {frozenset(): "equipped", frozenset(["tag_red_dot"]): "plain"}


class Contact(unittest.TestCase):
    def test_intersection_and_gap_with_overlapping_boxes(self):
        for other in (FLOOR, FLOOR + [0.25, 0.25, 0], RAIL):
            self.assertTrue(check.touches(FLOOR, other))
            self.assertTrue(check.touches(other, FLOOR))
        for other in (FLOOR + [0.6, 0.6, 0], FLOOR + [0, 0, 0.002]):
            self.assertFalse(check.touches(FLOOR, other))
            self.assertFalse(check.touches(other, FLOOR))

    def test_zero_area_and_invalid_data(self):
        self.assertFalse(check.touches(FLOOR, np.zeros_like(FLOOR)))
        with self.assertRaises(ValueError):
            check.touches(FLOOR * np.nan, FLOOR)
        with self.assertRaises(ValueError):
            check.touches(FLOOR, np.ones((3, 3)))

    def test_rail_must_touch_both_receiver_and_housing(self):
        sight = np.vstack((FLOOR, FLOOR)) + [0, 0, 0.5]
        reticle = FLOOR + [0, 0, 0.7]
        parts = [FLOOR, sight, RAIL, reticle]
        self.assertEqual(check.inspect(TAGS, parts, STATES), (1, []))
        for shift in (-0.12, 0.12):
            with self.subTest(shift=shift):
                parts[2] = RAIL + [0, 0, shift]
                self.assertEqual(check.inspect(TAGS, parts, STATES), (1, [("equipped", "tag_red_dot", 1)]))

    def test_hidden_support_cannot_bridge_a_gap(self):
        tags = TAGS[:2] + [("rail", frozenset(["tag_adapter"]))]
        variants = {frozenset(): "mounted", frozenset(["tag_adapter"]): "detached"}
        mesh = [FLOOR, FLOOR + [0, 0, 0.5], RAIL]
        self.assertEqual(check.inspect(tags, mesh, variants), (2, [("detached", "tag_red_dot", 1)]))

    def test_mixed_mask_is_reported(self):
        with self.assertRaisesRegex(ValueError, "inconsistent surface mask"):
            check.inspect([("all", frozenset(["j_gun", "tag_red_dot"]))], [FLOOR], STATES)
    def test_adjacent_optic_is_not_a_valid_support(self):
        tags = TAGS[:2] + [("other", frozenset(["tag_thermal_scope"]))]
        mesh = [FLOOR, FLOOR + [0, 0, 0.5], RAIL]
        self.assertEqual(check.inspect(tags, mesh, {frozenset(): "both"}),
                         (2, [("both", "tag_red_dot", 1)]))

    def test_edge_contact_and_narrow_separation(self):
        for delta in (0, check.EPSILON / 2):
            self.assertTrue(check.touches(FLOOR, FLOOR + [1, 0, delta]))
        self.assertFalse(check.touches(FLOOR, FLOOR + [1, 0, 2 * check.EPSILON]))

    def test_tracker_housing_uses_its_visible_bracket(self):
        tags = TAGS[:1] + [("housing", frozenset(["tag_motion_tracker"])),
                           ("bracket", frozenset(["tag_heartbeat"]))]
        masks = {frozenset(): "attached", frozenset(["tag_heartbeat"]): "detached"}
        mesh = [FLOOR, FLOOR + [0, 0, 0.5], RAIL]
        self.assertEqual(check.inspect(tags, mesh, masks), (3, [("detached", "tag_motion_tracker", 1)]))
        mesh[1] = FLOOR
        self.assertEqual(check.inspect(tags, mesh, masks), (3, [("detached", "tag_motion_tracker", 1)]))


def linked(indices=(0, 1, 2)):
    header = bytearray(check.visibility.MODEL_SIZE)
    header[4:7] = bytes([1, 1, 1])
    raw = bytearray(35 + 4 + 36) + b"surface\0"
    h = bytearray(64)
    struct.pack_into("<HH", h, 2, 3, 1)
    struct.pack_into("<i", h, 12, -1)
    struct.pack_into("<i", h, 28, -1)
    raw.extend(h)
    raw.extend(b"".join(struct.pack("<3f20x", *p) for p in FLOOR[0]))
    raw.extend(struct.pack("<3H", *indices))
    return raw, header


class SurfaceReader(unittest.TestCase):
    def test_empty_or_invalid_vertices(self):
        raw, header = linked()
        raw[-102:-98] = struct.pack("<f", float("inf"))
        with self.assertRaisesRegex(ValueError, "Invalid vertex"):
            list(check._geometry(raw, 0, header))
        raw[-164:-160] = struct.pack("<HH", 3, 0)
        with self.assertRaisesRegex(ValueError, "Empty surface"):
            list(check._geometry(raw, 0, header))

    def test_positions(self):
        raw, header = linked()
        (faces,) = check._geometry(raw, 0, header)
        np.testing.assert_array_equal(faces, FLOOR)

    def test_bad_indices_and_truncation(self):
        raw, header = linked((1, 2, 3))
        with self.assertRaisesRegex(ValueError, "index outside"):
            list(check._geometry(raw, 0, header))
        with self.assertRaisesRegex(ValueError, "Truncated"):
            list(check._geometry(raw[:-1], 0, header))


if __name__ == "__main__":
    unittest.main()
