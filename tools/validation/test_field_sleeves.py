"""Synthetic view-hand checks. No supplied poses or audio required."""

import math
import struct
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_classic_pose as hand
import field_feed as motion
import field_sleeves as sleeves

ZERO = (0.0, 0.0, 0.0)
I = (0.0, 0.0, 0.0, 1.0)


def example(web=2.0, side="le"):
    table = hand.Reel()
    body = bytearray(88)
    struct.pack_into("<ff", body, 40, 30, 1)
    names = {
        "tag_torso": (0.0, 0.0, 1.0),
        "tag_weapon": (2.0, 3.0, 1.0),
        "j_shoulder_" + side: (1.0, 1.0, -2.0),
        "j_elbow_" + side: (3.0, 0.0, 0.0),
        "j_wrist_" + side: (0.0, 3.0, 0.0),
        "j_index_" + side + "_1": (0.5, 0.0, 0.0),
        "j_webbing_ri": (web, 1.0, 1.0),
    }
    note = table.slot("test_reload")
    clip = hand.Clip(
        head=bytes(body),
        frames=18,
        notes=[(note, 0.5)],
        rotations={table.slot(key): None for key in names},
        positions={table.slot(key): [(0, value)] for key, value in names.items()},
    )
    return table, motion.Motion(table, clip)


class GloveTests(unittest.TestCase):
    def test_move_only_fixed_attachment(self):
        reel, original = example()
        _, target = example(-3.0)
        fitted = sleeves.fit_webbing(original, target)
        self.assertIs(fitted.rotations, original.source.rotations)
        self.assertIs(fitted.notes, original.source.notes)
        idx = reel.lookup["j_webbing_ri"]
        self.assertEqual(fitted.positions, {**original.source.positions, idx: [(0, (-3.0, 1.0, 1.0))]})
        self.assertEqual(original.p("j_webbing_ri", 0), (2.0, 1.0, 1.0))
        self.assertIs(sleeves.fit_webbing(motion.Motion(reel, fitted), target), fitted)

    def test_dont_flatten_motion_or_guess_unknown_rigs(self):
        reel, original = example()
        _, reference = example(-3.0)
        _, positive = example(3.0)
        index = reel.lookup["j_webbing_ri"]
        data = original.source
        changes = {
            **data.positions,
            index: [(0, (2.0, 1.0, 1.0)), (14, (2.0, 2.0, 1.0)), (18, (2.0, 1.0, 1.0))],
        }
        animated = motion.Motion(reel, replace(data, positions=changes))
        with self.assertRaisesRegex(ValueError, "changes position"):
            sleeves.fit_webbing(animated, reference)
        with self.assertRaisesRegex(ValueError, "fixed glove"):
            sleeves.fit_webbing(original, animated)
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            sleeves.fit_webbing(original, positive)
        del original.names["j_webbing_ri"]
        with self.assertRaisesRegex(ValueError, "Missing"):
            sleeves.fit_webbing(original, reference)

    def test_deduplicate_shared_keys_and_fail_before_writing(self):
        reel, pose = example()
        _, glove = example(-2.0)
        key = "viewmodel_bw_h_asp_1"
        second = "viewmodel_bw_h_asp_2"
        profiles = {
            "asp": {"main": {"idleAnim": key, "emptyIdleAnim": key, "fireSoundPlayer": "test_sample"}}
        }
        reel.store(key, pose.source)
        prev = dict(reel.actions)
        with patch.object(sleeves, "native_glove", return_value=glove):
            self.assertEqual(sleeves.classic(reel, profiles, None), 1)
            self.assertNotEqual(prev, reel.actions)
            self.assertEqual(sleeves.classic(reel, profiles, None), 0)
            reel.store(second, pose.source)
            prev = dict(reel.actions)
            with self.assertRaisesRegex(ValueError, "Unassigned"):
                sleeves.classic(reel, profiles, None)
            self.assertEqual(prev, reel.actions)

        def retime(pose, uid, stage):
            return replace(pose.source, notes=[]) if stage == "fireAnim" else sleeves.fit_webbing(pose, glove)

        with self.assertRaisesRegex(ValueError, "changed timing"):
            sleeves.update_actions(reel, {second: ("asp", "raiseAnim"), key: ("asp", "fireAnim")}, retime)
        self.assertEqual(prev, reel.actions)


class SleeveTests(unittest.TestCase):
    def test_retract_keeps_wrist_and_bend(self):
        a, b = (3.0, 0.0, 0.0), (0.0, 3.0, 0.0)
        local = motion.unit((1.0, 1.0, 0.0, 2.0))
        arm = (I, I, local)
        for offset in ((1.0, 0.75, -0.4), (100.0, 129.0, 0.0), (-0.2, -0.4, 0.1)):
            with self.subTest(offset=offset):
                delta, (s, e, w) = sleeves.retract(arm, (a, b), offset)
                upper = motion.apply(s, a)
                lower = motion.apply(motion.product(s, e), b)
                self.assertLess(
                    math.dist(motion.add(delta, motion.add(upper, lower)), motion.add(a, b)), 1e-6
                )
                self.assertLess(math.dist(motion.product(motion.product(s, e), w), local), 1e-6)
                self.assertAlmostEqual(math.hypot(*upper), 3.0)
                self.assertAlmostEqual(math.hypot(*lower), 3.0)
                self.assertLess(math.hypot(*motion.add(upper, lower)), 6.0)
                self.assertGreater(motion.cross(upper, lower)[2], 0.0)

    def test_collinear_arms_and_unreachable_fold(self):
        a, b = (1.0, 0.0, 0.0), (0.0, 2.0, 0.0)
        for lengths, step in (
            ((a, a), a),
            ((a, (-1.0, 0.0, 0.0)), a),
            ((a, b), (-1.0, -2.0, 0.0)),
            ((a, b), (-2.0, -4.0, 0.0)),
        ):
            self.assertEqual(sleeves.retract((I, I, I), lengths, step), (ZERO, (I, I, I)))

    def test_support_sleeve_does_not_steer_the_gun(self):
        reel, initial = example()
        clip = sleeves.fit(initial, "pm63", "idleAnim")
        solved = motion.Motion(reel, clip)
        self.assertIs(clip.notes, initial.source.notes)
        self.assertNotEqual(solved.p("j_shoulder_le", 0), initial.p("j_shoulder_le", 0))
        for t in solved.frames:
            self.assertLess(math.dist(hand.wrist(initial, t, "le"), hand.wrist(solved, t, "le")), 0.001)
            self.assertAlmostEqual(
                1.0, abs(motion.dot(hand.armquat(initial, t, "le"), hand.armquat(solved, t, "le"))), places=6
            )
        for tag in ("tag_weapon", "j_index_le_1", "j_webbing_ri"):
            for name in ("rotations", "positions"):
                index = initial.names[tag]
                self.assertEqual(getattr(clip, name)[index], getattr(initial.source, name)[index])
        self.assertIs(sleeves.fit(initial, "asp", "idleAnim"), initial.source)
        self.assertIs(sleeves.fit(initial, "ksg", "reloadAnim"), initial.source)
        with self.assertRaisesRegex(ValueError, "incomplete sleeve"):
            sleeves.fit(initial, "olympia", "idleAnim")

    def test_closure_has_no_jump_at_either_cut(self):
        reel, original = example()
        moved = motion.Motion(reel, sleeves.fit(original, "ksg12", "reloadEndAnim"))
        for t in (0, 1, 2, 17, 18):
            self.assertEqual(original.p("j_shoulder_le", t), moved.p("j_shoulder_le", t))
        self.assertNotEqual(original.p("j_shoulder_le", 8), moved.p("j_shoulder_le", 8))


if __name__ == "__main__":
    unittest.main()
