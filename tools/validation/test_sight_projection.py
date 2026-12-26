import math
import unittest

from sight_projection import MARKS, projection


class SightGeometry(unittest.TestCase):
    @staticmethod
    def pairs(w=1280, h=720, tilt=0):
        points = {}
        for x, half, z, _, key in MARKS:
            k = 875 / (x + 4)
            offset = 3.64 + 0.016 * (x+0.0635) - z
            points[key] = [((w-1)/2 + k*(xpos*math.cos(tilt)-offset*math.sin(tilt)),
                            (h-1)/2 + k*(xpos*math.sin(tilt)+offset*math.cos(tilt)))
                           for xpos in (half, -half)]
        return points

    def test_axis_follows_the_animated_camera_at_different_screen_sizes(self):
        for size in ((1280, 720), (1024, 768), (1920, 1080)):
            for tilt in (0, 0.024, -0.024):
                pairs = self.pairs(*size, tilt)
                for key in pairs:
                    pairs[key].reverse()
                base, rise, count, residual = projection(pairs, *size)
                self.assertAlmostEqual(base, 3.64)
                self.assertAlmostEqual(rise, 0.016)
                self.assertEqual(count, 5)
                self.assertLess(residual, 1e-8)

    def test_incomplete_or_inconsistent_fits_are_rejected(self):
        pairs = self.pairs()
        pairs["laser"] = [(x, y+94) for x, y in pairs["laser"]]
        self.assertIsNone(projection(pairs, 1280, 720))
        del pairs["laser"]
        del pairs["rose"]
        self.assertEqual(projection(pairs, 1280, 720)[2], 3)
        del pairs["blue"]
        self.assertIsNone(projection(pairs, 1280, 720))
        self.assertIsNone(projection(self.pairs(tilt=0.25), 1280, 720))
        self.assertIsNone(projection(self.pairs(), 1024, 768))
