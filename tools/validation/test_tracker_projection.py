"""Synthetic panel measurements only. No game images or private data."""

import unittest
from importlib.util import find_spec

from tracker_projection import issues, measure


@unittest.skipUnless(find_spec("cv2") and find_spec("numpy"), "Frame reader is optional")
class TestHeartbeat(unittest.TestCase):
    @staticmethod
    def frame(size=(1280, 720), offset=0, origin=True, obstruction=False, duplicate=False):
        import numpy as np

        width, height = size
        im = np.zeros((height, width, 3), np.uint8)
        sy = height // 5
        sx = round(sy * 1.4)
        y, x = np.indices((sy, sx))
        ox, oy = width * 2 // 5, height * 2 // 3
        patch = im[oy : oy + sy, ox : ox + sx]
        patch[:] = (145, 135, 92)
        # A reference arc has its apex 13 percent down the active panel.
        at = 0.13 + offset + 0.198 * ((x / sx - 0.5) / 0.35) ** 2
        patch[(abs(x / sx - 0.5) < 0.35) & (abs(y / sy - at) < 0.013)] = (232, 247, 185)
        if origin:
            patch[(x - sx * 0.5) ** 2 + (y - sy * (0.86 + offset)) ** 2 <= (0.03 * sy) ** 2] = 252
        if obstruction:
            patch[sy * 2 // 3 :, sx // 4 : sx // 3] = 28
        if duplicate:
            im[oy : oy + sy, ox - sx - 5 : ox - 5] = patch
        return im

    def setUp(self):
        self.reference = measure(self.frame())

    def test_scaled_control(self):
        for size in [(1024, 768), (1280, 720), (1920, 1080), (3440, 1440)]:
            with self.subTest(size=size):
                self.assertEqual(issues(self.reference, measure(self.frame(size))), [])

    def test_glove_crossing_border(self):
        sample = measure(self.frame(obstruction=True))
        self.assertEqual(issues(self.reference, sample), ["obstruction"])

    def test_projection_stays_behind_frame(self):
        sample = measure(self.frame(offset=0.18))
        self.assertEqual(set(issues(self.reference, sample)), {"arc", "origin"})

    def test_missing_origin(self):
        sample = measure(self.frame(origin=False))
        self.assertEqual(issues(self.reference, sample), ["origin"])

    def test_duplicate_or_absent_panels(self):
        for image in [self.frame(duplicate=True), self.frame() * 0, None]:
            with self.assertRaises(ValueError):
                measure(image)

    def test_bad_control(self):
        for key in ["obstruction", "origin"]:
            bad = measure(self.frame(**{key: key == "obstruction"}))
            with self.assertRaises(ValueError):
                issues(bad, bad)


if __name__ == "__main__":
    unittest.main()
