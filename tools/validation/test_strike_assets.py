"""Field media checks for the exact archive installed by deploy.py."""
from array import array
from pathlib import Path
import math
import struct
import sys
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import strike_assets as media
from strike_collision import HULLS, box, dot, face
import strike_sounds as audio
import strike_weapons


class FieldAssets(unittest.TestCase):
    def test_first_person_and_player_meshes_match_hand_clips_and_badges(self):
        for belt, rig, cue, badge in (
            (True, "bw_rotary", "viewmodel_m240_hb_", "deathmachine"),
            (False, "bw_cylinder", "viewmodel_m79_", "warmachine"),
        ):
            spec = strike_weapons.definition(belt)
            self.assertIn(rig, media.ARM_MODELS)
            self.assertEqual(spec["gunModel"], "viewmodel_" + rig)
            self.assertEqual(spec["worldModel"], "weapon_" + rig)
            self.assertEqual(spec["hideTags"], "")
            self.assertNotIn("turretBarrelSpinEnabled", spec)
            self.assertTrue(spec["fireAnim"].startswith(cue))
            for key in ("hudIcon", "ammoCounterIcon", "killIcon"):
                self.assertEqual(spec[key], media.ICONS[badge])
                self.assertEqual(spec[key + "Ratio"], "1:1")

    def test_match_controls_reference_local_ui_images_and_package_no_pixels(self):
        import zipfile
        payload = zlib.decompress((media.RUNTIME / "mod.ff").read_bytes()[21:])
        with zipfile.ZipFile(media.RUNTIME / "bw_assets.iwd") as archive:
            for key, (name, width, height, fmt) in media.MENU_BINDINGS.items():
                binding, source = media.binding(key)
                self.assertIn(key.encode() + b"\0", payload)
                self.assertIn(name.encode() + b"\0", payload)
                self.assertEqual(binding["textures"][0]["image"], name)
                self.assertEqual(struct.unpack_from("<Bx2H", source, 8), (fmt, width, height))
                self.assertEqual(struct.unpack_from("<I", source, 16)[0], len(source))
                self.assertFalse(any(source[32:]))
                self.assertNotIn("images/" + name + ".iwi", archive.namelist())
                self.assertNotIn(source, payload)

    def test_sampler_order_matches_the_iw4_renderer(self):
        # The renderer cannot look up the second sampler of an unsorted
        # table reliably. Exercise the serialized x86 table as installed.
        packed = zlib.decompress((media.RUNTIME / "mod.ff").read_bytes()[21:])
        def sampler(key, kind):
            tag = 0
            for c in key.lower():
                tag = (tag * 33 ^ ord(c)) & 0xFFFFFFFF
            return struct.pack("<IccBB", tag, key[:1].encode(), key[-1:].encode(), 0x14, kind)
        spec, color = sampler("specularMap", 8), sampler("colorMap", 2)
        self.assertEqual(packed.count(spec), len(media.ARM_MODELS))
        for table in packed.split(spec)[1:]:
            self.assertEqual(table[4:12], color)
        for tag in ("tag_flash", "tag_brass", "tag_barrel_rotate", "j_gun", "j_grenade_round"):
            self.assertIn(tag.encode() + b"\0", packed)

    def test_release_covers_artwork_geometry_and_audio(self):
        self.assertEqual(set(media.validate()), set(media.FILES))
        self.assertEqual(set(HULLS), set(media.FIELD_MODELS) - set(media.ARM_MODELS))
        self.assertEqual(len(media.ICONS), 32)
        data = (media.RUNTIME / "mod.ff").read_bytes()
        self.assertEqual(data[13:21], bytes(8))
        payload = zlib.decompress(data[21:])
        names = [*media.ICONS.values(), *media.PORTRAITS, *HULLS, *audio.CUES, "bw_field",
                 "bw_hound_idle", "bw_hound_trot", "bw_hound_run", "bw_hound_bark",
                 "bw_rcxd_stop", "bw_rcxd_drive", "bw_rcxd_reverse", "bw_dragon_spin"]
        for arm in media.ARM_MODELS:
            names.extend(("viewmodel_" + arm, "weapon_" + arm))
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
