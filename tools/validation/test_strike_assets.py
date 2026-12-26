"""Field media checks for the exact archive installed by deploy.py."""
from array import array
from pathlib import Path
import math
import sys
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import strike_assets as media
from strike_collision import HULLS, box, dot, face
import strike_sounds as audio


class FieldAssets(unittest.TestCase):
    def test_release_covers_artwork_geometry_and_audio(self):
        self.assertEqual(set(media.validate()), set(media.FILES))
        self.assertEqual(set(HULLS), set(media.FIELD_MODELS))
        self.assertEqual(len(media.ICONS), 32)
        data = (media.RUNTIME / "mod.ff").read_bytes()
        self.assertEqual(data[13:21], bytes(8))
        payload = zlib.decompress(data[21:])
        names = [*media.ICONS.values(), *HULLS, *audio.CUES, "bw_field",
                 "bw_hound_idle", "bw_hound_trot", "bw_hound_run", "bw_hound_bark",
                 "bw_rcxd_stop", "bw_rcxd_drive", "bw_rcxd_reverse", "bw_dragon_spin"]
        for name in names:
            self.assertIn(name.encode("ascii") + b"\0", payload, name)
        for key in audio.CUES:
            if key in audio.STREAMS:
                self.assertIn(b"amb_elements\0", payload)
                self.assertIn(audio.STREAMS[key].encode("ascii") + b"\0", payload)
                self.assertNotIn((key + ".wav").encode("ascii") + b"\0", payload)
                with self.assertRaises(ValueError):
                    audio.sample(key)
                continue
            self.assertIn((key + ".wav").encode("ascii") + b"\0", payload)
            sample = audio.sample(key)
            self.assertTrue(sample in payload, key)
            pcm = array("h", sample)
            if sys.byteorder != "little":
                pcm.byteswap()
            self.assertGreater(max(pcm), 6000)
            self.assertLess(min(pcm), -6000)
            self.assertLess(max(map(abs, pcm)), 32500)
            self.assertLess(abs(sum(pcm) / len(pcm)), 600)
            if audio.CUES[key][0]:
                self.assertEqual(len(pcm), audio.RATE * 2)
                self.assertLess(abs(pcm[0] - pcm[-1]), 11000)

    def test_all_hulls_face_outwards_and_never_collapse(self):
        for model, bodies in HULLS.items():
            for center, radius in bodies:
                b = box(center, radius)
                self.assertEqual(len(b["faces"]), 12, model)
                for f in b["faces"]:
                    self.assertTrue(all(map(math.isfinite, f)))
                    self.assertAlmostEqual(dot(f[:3], f[:3]), 1.0, places=5)
                    self.assertGreater(f[3] - dot(center, f[:3]), 0.0001)
        with self.assertRaises(ValueError):
            box((0, 0, 0), (1, 0, 1))
        with self.assertRaises(ValueError):
            face((0, 0, 0), (1, 2, 0), (2, 4, 0))

    def test_collision_plane_has_barycentric_coordinates(self):
        tri = [(4.5, 6, 14), (3, 5, 11), (-8, 2, 18)]
        f = face(*tri)
        for point, expected in zip(tri, [(0, 0), (1, 0), (0, 1)]):
            self.assertAlmostEqual(dot(point, f[:3]) - f[3], 0)
            self.assertAlmostEqual(dot(point, f[4:7]) - f[7], expected[0])
            self.assertAlmostEqual(dot(point, f[8:11]) - f[11], expected[1])


if __name__ == "__main__":
    unittest.main()
