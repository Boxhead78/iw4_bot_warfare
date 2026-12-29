"""The reach, insert and return use synthetic hands and one loose shell."""

import math
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_classic_pose as hand
import field_feed as motion
import field_shells as shells
from field_contacts import animated


def rig(n, offset=0.0, twist=False):
    book = hand.Reel()
    joints = {"tag_weapon": (1.0, 0.5, 1.0), "tag_torso": (0.0, 0.0, 0.0), "tag_clip": (0.0, 0.0, 0.0)}
    for side, sign in (("le", 1.0), ("ri", -1.0)):
        joints["j_shoulder_" + side] = (-1.0 + offset, 3.0 * sign, 0.0)
        joints["j_elbow_" + side] = (4.0, 2.0, -3.0)
        joints["j_wrist_" + side] = (6.0, 1.0, 3.0)
        joints["j_index_" + side + "_1"] = (1.0, 1.0, 1.0)
    rot = {book.slot(k): None for k in joints}
    if twist:
        rot[book.slot("j_wrist_ri")] = [(0, (0, 0, 23170, 23170))]
    clip = hand.Clip(
        head=bytes(88),
        frames=n,
        notes=[(book.slot("feed"), 0.6)],
        rotations=rot,
        positions={book.slot(k): [(0, v)] for k, v in joints.items()},
    )
    return motion.Motion(book, clip)


def palm(m, t, gate):
    delta = motion.sub(motion.add(gate, m.p("tag_clip", t)), hand.wrist(m, t, "ri"))
    return motion.apply(motion.inverse(hand.armquat(m, t, "ri")), delta)


def in_view(m, t, gate):
    return motion.add(
        m.p("tag_weapon", t), motion.apply(m.r("tag_weapon", t), motion.add(gate, m.p("tag_clip", t)))
    )


class ShellTests(unittest.TestCase):
    def test_from_receiver_to_palm(self):
        target, source = rig(26, 3.0, True), rig(26)
        at = 13
        held = palm(source, at, shells.FRONT_GATE)
        for uid in ("r870", "ksg12", "ksg"):
            with self.subTest(uid=uid):
                attached = animated(target, shells.mount_shell(target, source, uid, "reloadAnim"))
                self.assertLess(math.dist(palm(attached, at, shells.gate(uid)), held), 1e-5)
                for t in (0, 26):
                    self.assertEqual(attached.p("tag_clip", t), target.p("tag_clip", t))
                self.assertEqual(attached.source.notes, target.source.notes)
                self.assertAlmostEqual(
                    abs(motion.dot(attached.r("tag_clip", at), hand.armquat(target, at, "ri"))), 1.0, places=6
                )

    def test_continuous_inserts_and_empty_return(self):
        for uid in ("r870", "ksg", "ksg12"):
            with self.subTest(uid=uid):
                clips = []
                for stage, n in shells.STAGES.items():
                    pose = rig(n)
                    fitted = shells.fit(pose, pose, uid, stage)
                    self.assertEqual(fitted.notes, pose.source.notes)
                    self.assertEqual(fitted.frames, n)
                    m = animated(pose, fitted)
                    clips.append(m)
                    for tag in ("j_index_ri_1", "j_index_le_1"):
                        for t in m.frames:
                            self.assertLess(math.dist(m.p(tag, t), pose.p(tag, t)), 1e-6)
                entry, loop, out = clips
                gate = shells.gate(uid)
                for before, after in ((entry, loop), (loop, loop), (loop, out), (out, entry)):
                    end = before.source.frames
                    self.assertLess(math.dist(in_view(before, end, gate), in_view(after, 0, gate)), 0.003)
                    for side in ("le", "ri"):
                        self.assertLess(
                            math.dist(hand.wrist(before, end, side), hand.wrist(after, 0, side)), 0.003
                        )
                if uid in shells.PRESENT:
                    self.assertAlmostEqual(in_view(out, 14, gate)[2], -14.0, places=4)
                    self.assertGreater(in_view(loop, 14, gate)[2], in_view(out, 14, gate)[2])

    def test_mismatched_motion_fails(self):
        base = rig(26)
        for other, uid, stage in (
            (rig(25), "ksg", "reloadAnim"),
            (base, "other", "reloadAnim"),
            (base, "ksg", "reloadEmptyAnim"),
        ):
            with self.assertRaises(ValueError):
                shells.mount_shell(base, other, uid, stage)
        incomplete = rig(26)
        del incomplete.names["tag_clip"]
        with self.assertRaisesRegex(ValueError, "missing cartridge"):
            shells.mount_shell(base, incomplete, "ksg", "reloadAnim")

    def test_forward_pump_corrects_a_short_interval_only(self):
        original = rig(30)
        clip = shells.stakeout(original, "reloadStartAnim")
        m = animated(original, clip)
        idx = m.names["tag_clip"]
        self.assertEqual(replace(clip, positions=original.source.positions), original.source)
        for key in m.names.values():
            if key != idx:
                self.assertEqual(clip.positions[key], original.source.positions[key])
        self.assertLess(math.dist(palm(m, 10, (-0.238, 0.075, -2.833)), (-4.80, -1.27, -1.66)), 1e-6)
        for t in (0, 4, 18, 30):
            self.assertEqual(m.p("tag_clip", t), original.p("tag_clip", t))
        self.assertIs(shells.stakeout(original, "reloadEndAnim"), original.source)


if __name__ == "__main__":
    unittest.main()
