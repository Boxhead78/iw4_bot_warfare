"""Independent, synthetic round trips for local IW4 hand animations."""

from types import SimpleNamespace
import struct
import unittest

import field_bolt as motion


class HandTracks(unittest.TestCase):
    def decode(self, raw):
        zone = SimpleNamespace(b=raw, slots=["", "hand", "clip", "bolt", "cue"])
        return motion.decode(zone, raw[:88], 89 + len(motion.LABEL))

    def test_idle_without_variable_tracks_or_time_division(self):
        clip = motion.Clip(bytes(88), 0, [], {1: None, 2: [(0, (0, 0, 0, 32767))]},
                           {1: [(0, (1., 2., 3.))], 2: None})
        data = motion.pack(clip)
        self.assertEqual(struct.unpack_from("<ff", data, 40), (30., 0.))
        self.assertEqual(struct.unpack_from("<10i", data, 48), (-1, -1, -1, -1, 0, 0, 0, 0, 0, 0))
        result = self.decode(data)
        self.assertEqual(result.positions, clip.positions)
        self.assertEqual(result.rotations, clip.rotations)
        self.assertEqual(result.frames, 0)
        self.assertEqual(result.notes, [])

    def motion(self, frames, count):
        times = [round(index * frames / (count - 1)) for index in range(count)]
        return motion.Clip(
            bytes(88), frames, [(4, .25), (4, .75)],
            {1: [(t, (t, -t, 0, 32760)) for t in times], 2: None, 3: None},
            {1: [(0, (.5, .25, 1.))], 2: [(t, (.025 * t, 3., 0.)) for t in times],
             3: [(t, (1.7 * t / frames, 2., .1)) for t in times]},
        )

    def test_short_long_sparse_dense_and_index_boundaries(self):
        for frames, count in ((255, 256), (256, 64), (256, 65), (300, 257),
                              (300, 258), (512, 513), (820, 715)):
            with self.subTest(frames=frames, count=count):
                clip = self.motion(frames, count)
                data = motion.pack(clip, fps=60)
                index_count, = struct.unpack_from("<I", data, 36)
                self.assertEqual(index_count, count * 3 if frames >= 256 and count > 64 else 0)
                decoded = self.decode(data)
                self.assertEqual(decoded.rotations, clip.rotations)
                self.assertEqual(decoded.notes, clip.notes)
                for key in clip.positions:
                    actual = decoded.positions[key]
                    self.assertEqual(len(actual), len(clip.positions[key]))
                    for (t, point), (wanted, original) in zip(actual, clip.positions[key]):
                        self.assertEqual(t, wanted)
                        for a, b in zip(point, original):
                            self.assertAlmostEqual(a, b, delta=.004)

    def test_invalid_span_or_corrupt_long_table(self):
        clip = self.motion(421, 333)
        data = bytearray(motion.pack(clip))
        # Last frame is also recorded in the compact lookup index.
        data[-2:] = struct.pack("<H", 410)
        with self.assertRaisesRegex(ValueError, "index"):
            self.decode(data)
        clip.rotations[1][1] = clip.rotations[1][0]
        with self.assertRaisesRegex(ValueError, "span"):
            motion.pack(clip)
        with self.assertRaises(ValueError):
            motion.pack(self.motion(90, 43), fps=0)
