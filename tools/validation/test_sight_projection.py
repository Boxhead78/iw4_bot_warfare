import math
import unittest

from sight_projection import MARKS, projection, red_center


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

    def test_red_glow_rejects_neutral_light_and_uses_pixel_centers(self):
        for w, h in ((1280, 720), (1024, 768), (1920, 1080)):
            dots = {(x, y): (255, 90, 90) for x in (w//2-2, w//2-1)
                    for y in (h//2+1, h//2+2)}
            dots[(2, 1)] = (255, 0, 0)
            hit = red_center(w, h, lambda pt: dots.get(pt, (244, 224, 172)))
            self.assertEqual(hit, (4, -1, 2, 255))
            self.assertIsNone(red_center(w, h, lambda pt: (119, 1, 1)))

    def test_isolated_red_gear_does_not_move_the_dot(self):
        points = {(639+n, 356+n): (255, 104, 87) for n in range(5)}
        points.update({(620, 350+n): (210, 80, 57) for n in range(4)})

        def read(xy):
            return points.get(xy, (235, 220, 202))

        self.assertEqual(red_center(1280, 720, read), (5, 1.5, -1.5, 255))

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
