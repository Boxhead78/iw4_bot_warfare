"""Synthetic poses and weapon definitions. No player or game data needed."""

import math
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import classic_sprint as sprint
from field_bolt import Clip
from field_feed import Motion


Q = (0., 0., 0., 1.)


def action(distance, *, loop=False, wrong=False):
    points = {"tag_weapon": (distance, 0., 0.), "tag_clip": (0., 0., -2.), "tag_torso": (0., 0., 0.)}
    for sign, side in ((1, "le"), (-1, "ri")):
        points.update(zip(sprint.ARMS[side], ((0., sign * 2., 0.), (3., sign * 2., 0.),
                                             (3., -sign * 2., 0.)), strict=True))
    if wrong:
        points["j_shoulder_ri"] = (7., 8., 2.)
    slots = ["", *points]
    head = bytearray(88)
    head[16] = int(loop)
    clip = Clip(bytes(head), 10, [(1, .2)], {i: None for i in range(1, len(slots))},
                {i: [(0, points[k])] for i, k in enumerate(slots) if i})
    return SimpleNamespace(slots=slots), clip


class Sprint(unittest.TestCase):
    def test_idle_joins_and_both_grips_survive_incorrect_source_pose(self):
        zone, rest = action(6)
        idle = Motion(zone, rest)
        self.assertIsNone(sprint.repair("test", idle, idle, idle, idle))
        bad = [Motion(zone, action(x, loop=i == 1, wrong=True)[1]) for i, x in enumerate((7, 9, 8))]
        self.assertTrue(sprint.discontinuous(idle, *bad))
        fixed = sprint.repair("test", idle, *bad)
        motions = [Motion(zone, clip) for clip in fixed]
        self.assertFalse(sprint.discontinuous(idle, *motions))
        for src, dst in zip(bad, motions, strict=True):
            self.assertEqual((src.source.head, src.source.notes, src.source.frames),
                             (dst.source.head, dst.source.notes, dst.source.frames))
            for t in dst.frames:
                for side in sprint.ARMS:
                    grip = sprint.relative(sprint.transform(idle, "tag_weapon"), sprint.wrist(idle, side))
                    target = sprint.compose(sprint.transform(dst, "tag_weapon", t), grip)
                    self.assertFalse(sprint.exceeds(target, sprint.wrist(dst, side, t), .005, .05))
                self.assertEqual(dst.p("tag_clip", t), idle.p("tag_clip", 0))

    def test_donor_spike_and_loop_reset_do_not_leak_into_the_join(self):
        rest = ((0., 0., 0.), Q)
        pose = ((1., 0., 0.), Q)
        bad = ((20., 0., 0.), (0., 0., 0., -1.))
        path = [bad] * 5 + [pose] * 21 + [bad] * 5
        start, run, end = sprint.continuous(rest, [pose] * 11, path, [pose] * 11, transferred=True)
        self.assertEqual((start[0], start[-1], end[0], end[-1]), (rest, run[0], run[-1], rest))
        self.assertTrue(all(math.dist(x, pose[0]) < 1e-6 for x, _ in run))
        self.assertEqual(len(run), len(path))

    def test_ksg12_stays_forward_even_if_a_continuous_sprint_recedes_through_the_camera(self):
        rest = ((11.6, -3.8, -4.8), Q)
        rear = ((-.3, 3., -2.), sprint.field_carry.tilt(-24., -15., 35.))
        loop = [(sprint.add(rear[0], (0., math.sin(math.pi * i / 10.), 0.)),
                 sprint.scale(rear[1], -1 if i % 2 else 1)) for i in range(20)] + [rear]
        start = [sprint.mix(rest, rear, i / 10.) for i in range(11)]
        paths = sprint.shotgun_stride(rest, (start, loop, start[::-1]))
        enter, run, leave = paths
        self.assertEqual([len(path) for path in paths], [11, 21, 11])
        self.assertEqual((enter[0], enter[-1], run[-1], leave[0], leave[-1]),
                         (rest, run[0], run[0], run[0], rest))
        self.assertGreater(math.dist(run[5][0], run[15][0]), .8)
        for path in paths:
            for weapon in path:
                self.assertGreater(weapon[0][0], 8.)
                self.assertAlmostEqual(math.hypot(*weapon[1]), 1.)
                grip, _ = sprint.compose(weapon, ((-6.7, -1.7, -2.3), Q))
                self.assertGreater(grip[0], 2.)
        for _, rotation in run:
            self.assertLess(sprint.apply(rotation, (1., 0., 0.))[2], -.1)
        zone, back = action(-.1)
        with self.assertRaisesRegex(ValueError, "first-person camera"):
            sprint.check_shotgun_view(Motion(zone, back))
        sprint.check_shotgun_view(Motion(zone, action(10.)[1]))

    def test_box_exchange_moves_sleeve_without_changing_grip_or_event(self):
        zone, raw = action(11.)
        points = raw.positions.copy()
        points[zone.slots.index("j_shoulder_le")] = [
            (0, (0., 7., -7.)), (30, (6., 3., -2.)), (60, (0., 7., -7.))]
        points[zone.slots.index("j_elbow_le")] = [(0, (4., 11., -3.))]
        points[zone.slots.index("j_wrist_le")] = [(0, (4., -3., -10.))]
        m = Motion(zone, replace(raw, frames=60, positions=points))
        new = Motion(zone, sprint.box_reload(m))
        self.assertLess(sprint.shoulder_margin(m, "le", 30), 0.)
        self.assertGreater(min(sprint.shoulder_margin(new, "le", t) for t in new.frames), 3.)
        self.assertEqual(new.source.notes, raw.notes)
        for t in m.frames:
            self.assertFalse(sprint.exceeds(sprint.wrist(m, "le", t), sprint.wrist(new, "le", t), .01, .1))
            for joint in ("tag_weapon", "tag_clip", *sprint.ARMS["ri"]):
                self.assertEqual(sprint.transform(m, joint, t), sprint.transform(new, joint, t))
        for t in (0, m.source.frames):
            self.assertEqual(m.p("j_shoulder_le", t), new.p("j_shoulder_le", t))

    def test_box_lift_keeps_the_upper_sleeve_below_the_camera_even_behind_the_eye(self):
        zone, raw = action(11.)
        points = dict(raw.positions)
        rest, lifted = (-3., 7., -8.), (-4., 5., 6.)
        # Leave the entry and exit at rest. The box rises in the middle.
        points[zone.slots.index("j_shoulder_le")] = [
            (0, rest), (18, rest), (38, lifted), (58, lifted), (78, rest), (96, rest)]
        points[zone.slots.index("j_elbow_le")] = [(0, (9., 2., -8.))]
        points[zone.slots.index("j_wrist_le")] = [(0, (11., -3., 1.))]
        m = Motion(zone, replace(raw, frames=96, positions=points))
        # Side clearance alone missed the fold across the eye at mid-lift.
        self.assertGreater(sprint.shoulder_margin(m, "le", 48), 5.5)
        fitted = Motion(zone, sprint.box_reload(m))
        self.assertLess(max(sprint.shoulder_position(fitted, "le", t)[2] for t in fitted.frames), -5.5)
        for t in m.frames:
            self.assertFalse(sprint.exceeds(sprint.wrist(m, "le", t), sprint.wrist(fitted, "le", t), .01, .1))

    def test_box_exchange_rejects_an_unrelated_reload_track(self):
        groups = {"mk46": ((), ["a", "b"])}
        a = b"WEAPONFILE\\reloadAnim\\viewmodel_bw_h_mk46_01\\reloadEmptyAnim\\viewmodel_bw_h_mk46_01"
        self.assertEqual(list(sprint.box_actions(groups, {"a": a, "b": a})), ["viewmodel_bw_h_mk46_01"])
        with self.assertRaisesRegex(ValueError, "Unrecognized box reload"):
            list(sprint.box_actions(groups, {"a": a, "b": a[:-1] + b"2"}))

    def test_only_complete_and_unambiguous_private_tracks_are_eligible(self):
        def weapon(*names):
            return ("WEAPONFILE" + "".join(f"\\{key}\\{name}" for key, name in
                                           zip(sprint.FIELDS, names, strict=True))).encode()
        stock = weapon("idle", "in", "loop", "out")
        tracks = [f"viewmodel_bw_h_demo_{i}" for i in range(3)]
        private = weapon("idle", *tracks)
        files = {"weapons/mp/stock": stock, "weapons/mp/demo": private, "weapons/mp/demo_acog": private + b"\\"}
        self.assertEqual(sprint.catalogue(files), {"demo": (("idle", *tracks),
                                                            ["weapons/mp/demo", "weapons/mp/demo_acog"])})
        for invalid in (weapon("other", *tracks), weapon("idle", *tracks[:2], "stock_exit")):
            with self.assertRaises(ValueError):
                sprint.catalogue({**files, "weapons/mp/broken": invalid})


if __name__ == "__main__":
    unittest.main()
