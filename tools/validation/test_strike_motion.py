"""Check the packed rover motion, after the linker reorders the joints."""

import math
import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_bolt
import field_feed as motion
import field_local
import strike_assets as media


def read_rig(data, label):
    n = struct.unpack_from("<I", data, 40)[0]
    pos = 56 + 4 * n
    slots = []
    for (offset,) in struct.iter_unpack("<I", data[56:pos]):
        if not offset:
            slots.append("")
        else:
            end = data.index(0, pos)
            slots.append(data[pos:end].decode("ascii"))
            pos = end + 1
    marker = label.encode("ascii") + b"\0"
    if data.count(marker) != 1:
        raise ValueError(f"{label} must occur exactly once")
    start = data.index(marker)
    zone = SimpleNamespace(b=data, slots=slots)
    clip = field_bolt.decode(zone, data[start - 88 : start], start + len(marker))
    return motion.Motion(zone, clip)


class RunningGear(unittest.TestCase):
    def test_pads_travel_together_without_animated_child_translations(self):
        data = field_local.payload(media.distribution.read(media.RUNTIME, "mod.ff"))
        radius = 4.25
        height = 4.78
        half = math.pi * radius
        loop = 6 * half
        # The source XAnim quantizes sin(a/2) to signed 16-bit. A joint
        # nearest 180 degrees loses angular precision. A shoe must still
        # stay within its designed running clearance, including the seam.
        clearance = loop / 36 - 2.09

        def tangent(at):
            d = at % loop
            if d <= 2 * half:
                return 0
            if d <= 3 * half:
                return (d - 2 * half) / radius
            if d <= 5 * half:
                return math.pi
            return math.pi + (d - 5 * half) / radius
        for direction, sign in (("drive", 1), ("reverse", -1), ("stop", 0)):
            rig = read_rig(data, "bw_rover_" + direction)
            self.assertEqual(len(rig.names), 113)
            self.assertEqual(rig.source.frames, 54 if sign else 2)
            self.assertEqual(struct.unpack_from("<f", rig.source.head, 40)[0], 114 if sign else 20)
            # IW4 script models ignore non-root translation channels. The two
            # links must resolve every position by rotation alone.
            self.assertTrue(all(len(v or []) < 2 for v in rig.source.positions.values()))
            for i in range(36):
                index = str(i + 5)
                a, b, pad = ("tag_" + s + index for s in ("link_a_", "link_b_", "motor_"))
                for f in rig.frames:
                    tolerance = clearance if 0 < f < rig.source.frames and sign else 0.00001
                    q = rig.r(a, f)
                    elbow = motion.add(rig.p(a, 0), motion.apply(q, rig.p(b, 0)))
                    q = motion.product(q, rig.r(b, f))
                    x, y, z = motion.add(elbow, motion.apply(q, rig.p(pad, 0)))
                    self.assertLess(abs(y), 0.002)
                    angle = math.atan2(abs(x) - half, z - height)
                    distance = min(abs(x), half)
                    self.assertAlmostEqual(math.hypot(abs(x) - distance, z - height), radius, delta=tolerance)
                    if abs(x) > half:
                        at = (2 * half + radius * angle) if x > 0 else (6 * half - radius * angle)
                    elif z > height:
                        at = half + x
                    else:
                        at = 4 * half - x
                    expected = loop * (i / 36 + sign * f / rig.source.frames)
                    self.assertAlmostEqual(math.remainder(at - expected, loop), 0, delta=tolerance)
                    total = motion.product(q, rig.r(pad, f))
                    normal = motion.apply(total, (0.0, 0.0, 1.0))
                    tilt = tangent(expected) - tangent(loop * i / 36)
                    self.assertLess(math.dist(normal, (math.sin(tilt), 0, math.cos(tilt))), 0.02)
