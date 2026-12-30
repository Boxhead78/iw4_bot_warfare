"""Synthetic poses and weapon definitions. No player or game data needed."""

import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import classic_sprint as sprint
from field_bolt import Clip
from field_feed import Motion


Q = (0., 0., 0., 1.)


def action(distance, *, loop=False, wrong=False):
    points = {"tag_weapon": (distance, 0., 0.), "tag_clip": (0., 0., -2.)}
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
