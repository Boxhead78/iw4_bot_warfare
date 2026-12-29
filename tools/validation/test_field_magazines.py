"""Synthetic action tests for a single magazine reused during reload."""

import math
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_classic_pose as hand
import field_magazines as mags
from field_contacts import animated
from field_feed import Motion, add, apply, dot, inverse, product, sub


def example(stage, posed=False):
    n, drop, grip, seat = mags.CYCLES[stage]
    book = hand.Reel()
    names = [mags.GUN, mags.MAG, *mags.ARMS, *mags.DIGITS]
    rotations = {book.slot(k): None for k in names}
    positions = {book.slot(k): [(0, (0.0, 0.0, 0.0))] for k in names}
    for side in ("ri", "le"):
        positions[book.slot("j_shoulder_" + side)] = [(0, (2.0, -4.0 if side == "ri" else -3.0, -4.0))]
        positions[book.slot("j_elbow_" + side)] = [(0, (11.0, 0.0, 0.0))]
        positions[book.slot("j_wrist_" + side)] = [(0, (0.0, 9.0, 0.0))]
    positions[book.slot("tag_weapon")] = [(0, (12.0, 3.0, 1.0))]
    if posed:
        rotations[book.slot("tag_weapon")] = [(0, (0, 0, 8107, 31748))]
    positions[book.slot(mags.MAG)] = [
        (0, (0.0, 0.0, 0.0)),
        (drop - 3, (0.0, 0.0, 0.0)),
        (drop, (0.0, 0.0, -9.0)),
        (drop + 2, (0.0, 0.0, -10.0)),
        (grip, (0.0, 0.0, -7.0)),
        (seat, (0.0, 0.0, 0.0)),
        (n, (0.0, 0.0, 0.0)),
    ]
    rotations[book.slot("j_wrist_le")] = [
        (0, (0, 0, 0, 32767)),
        (drop + 9, (11003, 0, 0, 30866)),
        (grip, (0, 0, 0, 32767)),
    ]
    rotations[book.slot("j_index_le_1")] = [
        (0, (0, 0, 0, 32767)),
        (grip, (0, 8080, 0, 31756)),
        (n, (0, 0, 0, 32767)),
    ]
    body = bytearray(88)
    struct.pack_into("<ff", body, 40, 30, 1)
    clip = hand.Clip(bytes(body), n, [(book.slot("mag_in"), 0.62)], rotations, positions)
    return Motion(book, clip)


def relative(m, t):
    inv = inverse(hand.armquat(m, t, "le"))
    point = add(mags.PIVOT, m.p(mags.MAG, t))
    return apply(inv, sub(point, hand.wrist(m, t, "le"))), product(inv, m.r(mags.MAG, t))


class MagazineFit(unittest.TestCase):
    def test_drop_grip_and_transfer(self):
        for stage, (n, drop, grip, seat) in mags.CYCLES.items():
            for previous in (False, True):
                with self.subTest(stage=stage, previous=previous):
                    m = example(stage, previous)
                    fitted = animated(m, mags.carry(m, "m4commando", stage))
                    expected, angle = relative(m, grip)
                    # The old track has a valid seat and notes while it floats.
                    self.assertGreater(math.dist(relative(m, drop + 11)[0], expected), 1.0)
                    self.assertEqual(
                        (m.source.head, m.source.frames, m.source.notes),
                        (fitted.source.head, fitted.source.frames, fitted.source.notes),
                    )
                    self.assertLess(fitted.p(mags.MAG, drop + 6)[2], m.p(mags.MAG, drop + 6)[2] - 4)
                    for t in range(drop + 11, seat - 2):
                        pt, q = relative(fitted, t)
                        self.assertLess(math.dist(pt, expected), 0.006)
                        self.assertGreater(abs(dot(q, angle)), 0.99999)
                        self.assertGreater(
                            abs(dot(fitted.r("j_index_le_1", t), m.r("j_index_le_1", grip))), 0.99999
                        )
                    for t in (0, drop, grip, seat, n):
                        self.assertLess(math.dist(m.p(mags.MAG, t), fitted.p(mags.MAG, t)), 0.001)
                    for t in (0, n):
                        for k in m.names:
                            self.assertLess(math.dist(m.p(k, t), fitted.p(k, t)), 0.005)
                            self.assertGreater(abs(dot(m.r(k, t), fitted.r(k, t))), 0.99999)
                    with self.assertRaises(ValueError):
                        mags.carry(fitted, "m4commando", stage)

    def test_reject_incomplete_and_unknown_rigs(self):
        m = example("reloadAnim")
        with self.assertRaisesRegex(ValueError, "length"):
            mags.carry(m, "m4commando", "reloadEmptyAnim")
        del m.names["j_thumb_le_1"]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            mags.carry(m, "m4commando", "reloadAnim")

    def test_unrelated_actions_remain_identical(self):
        m = example("reloadAnim")
        self.assertIs(mags.carry(m, "m16classic", "reloadAnim"), m.source)
        self.assertIs(mags.carry(m, "m4commando", "fireAnim"), m.source)


if __name__ == "__main__":
    unittest.main()
