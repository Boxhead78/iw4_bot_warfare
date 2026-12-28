"""Field media checks for the exact archive installed by deploy.py."""
from array import array
from pathlib import Path
import io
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
    def test_loose_model_is_not_a_valid_atlas_binding(self):
        names = [b"mc/" + page.encode("ascii") + b"\0" for page in media.PAGES]
        sample = b"".join(names)
        media.check_page_bindings(sample)
        with self.assertRaisesRegex(ValueError, "bw_galil"):
            media.check_page_bindings(sample + b"mc/bw_galil\0")
        with self.assertRaisesRegex(ValueError, "Missing material sheets"):
            media.check_page_bindings(b"".join(names[1:]))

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

    def test_launcher_blast_is_independent_of_class_models(self):
        from unittest.mock import patch
        launcher = strike_weapons.definition(False)
        belt = strike_weapons.definition(True)
        self.assertNotIn("damageConeAngle", belt)
        self.assertEqual(launcher["damageConeAngle"], 180)
        self.assertGreater(launcher["explosionRadius"], launcher["explosionRadiusMin"])
        self.assertGreater(launcher["explosionInnerDamage"], launcher["explosionOuterDamage"])
        self.assertGreater(launcher["explosionOuterDamage"], 0)
        with patch.dict(strike_weapons.profiles.PROFILES, clear=True):
            self.assertEqual(launcher, strike_weapons.definition(False))
            self.assertEqual(belt, strike_weapons.definition(True))

    def test_match_controls_reference_local_ui_images_and_package_no_pixels(self):
        import zipfile
        payload = zlib.decompress(media.distribution.read(media.RUNTIME, "mod.ff")[21:])
        with zipfile.ZipFile(io.BytesIO(media.distribution.read(media.RUNTIME, "bw_assets.iwd"))) as archive:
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

    def test_motion_uses_full_translation_for_each_first_person_finish(self):
        # A zero XModel scale still renders and rotates normally. It also
        # makes a moving magazine stay in the well on the local client.
        import re
        payload = zlib.decompress(media.distribution.read(media.RUNTIME, "mod.ff")[21:])
        media.check_page_bindings(payload)
        expected = {"viewmodel_" + arm for arm in media.ARM_MODELS}
        expected.update(("bw_plate_carrier", "bw_recon_carrier"))
        expected.update(f"viewmodel_{arm}_{finish}" for arm in media.arsenal_finishes.COAT
                        for finish in media.arsenal_finishes.SLOTS)
        found = set()
        for match in re.finditer(rb"(viewmodel_bw_\w+|bw_(?:plate|recon)_carrier)\0", payload):
            name = match[1].decode("ascii")
            if name not in expected:
                continue
            # The pinned x86 IW4 writer emits the inline name immediately
            # after its 304-byte XModel. Ignore any references elsewhere.
            start = match.start() - 304
            marker, joints, roots, _, _, scale = struct.unpack_from("<I4Bf", payload, start)
            if marker == 0xFFFFFFFF and joints and roots == 1:
                self.assertEqual(scale, 1.0, name)
                self.assertNotIn(name, found)
                found.add(name)
        self.assertEqual(found, expected)

    def test_loose_rounds_and_reticles_only_exist_in_the_first_person_model(self):
        import re
        import arsenal_profiles as arms
        payload = zlib.decompress(media.distribution.read(media.RUNTIME, "mod.ff")[21:])
        for joint in (b"bullet_joint", b"j_reload_plate"):
            self.assertIn(joint + b"\0", payload)
        # Compare emitted surface counts in both orientations. A round
        # held by the local hand needs one independent surface. A dropped
        # item shares the rig but must have no round outside the breech.
        counts = {}
        skeletons = {}
        for match in re.finditer(rb"((?:viewmodel|weapon)_bw_\w+)\0", payload):
            marker, joints, roots, surfaces = struct.unpack_from("<I3B", payload, match.start() - 304)
            if marker == 0xFFFFFFFF and joints and roots == 1:
                name = match[1].decode("ascii")
                counts[name] = surfaces
                skeletons[name] = joints
        # A flexible belt adds fourteen pivots but stays attached in both
        # views. The carried loader rests fully inside the chambers.
        # The second carrier of extracted cases is first-person only.
        for prefix in ("viewmodel_", "weapon_"):
            self.assertEqual(skeletons[prefix + "bw_rotary"], 20)
        self.assertEqual(counts["viewmodel_bw_rotary"], counts["weapon_bw_rotary"])
        for prefix, surfaces in (("viewmodel_", 3), ("weapon_", 2)):
            self.assertEqual(skeletons[prefix + "bw_cylinder"], 6)
            self.assertEqual(counts[prefix + "bw_cylinder"], surfaces)
        self.assertIn(b",mc/mtl_weapon_red_dot2\0", payload)
        self.assertNotIn(b"weapon_red_dot_reflexsight\0", payload)
        for profile in arms.PROFILES.values():
            if not profile.authored:
                continue
            model = profile.view
            hands = int(model in {"bw_w1200", "bw_stakeout", "bw_r870", "bw_r700", "bw_ksg",
                                  "bw_ksg12", "bw_hs10", "bw_usas12", "bw_s12"})
            if profile.platform in {"coltanaconda", "ranger"}:
                hands = 2
            if profile.animation == "fal":
                # Inserted box, its extended counterpart and the alternate HK21 feed.
                hands = 3 if model == "bw_hk21" else 2
            options = set(arms.profile_options(profile))
            if model == "bw_m14ebr":
                # Its regular optic is built in and is replaced by thermal.
                self.assertNotIn("acog", options)
                self.assertNotIn("tag_acog_2", arms.definition(profile, ())["hideTags"])
                self.assertIn("tag_acog_2", arms.definition(profile, ("thermal",))["hideTags"])
                options.add("acog")
            # The reticles and tracker glass belong to the local player.
            # The thermal overlay is drawn by the game after aiming.
            glass = len(options & {"reflex", "eotech", "acog", "heartbeat"})
            if model in arms.FULL_KITS:
                for feature, material in (
                    ("eotech", "mtl_weapon_red_dot3"),
                    ("acog", "mtl_weapon_acog_2_reticle"),
                    ("heartbeat", "mtl_motion_tracker_screen"),
                ):
                    if feature in options:
                        self.assertIn(b",mc/" + material.encode("ascii") + b"\0", payload)
            names = [model]
            if model in media.arsenal_finishes.COAT:
                names += [model + "_" + finish for finish in media.arsenal_finishes.SLOTS]
            for name in names:
                self.assertEqual(counts["viewmodel_" + name], counts["weapon_" + name] + hands + glass, name)

    def test_weapon_detail_checks_both_rgb565_endpoints(self):
        edge = 512
        sizes = [32 + sum(8 * max(1, (1 << i) // 4)**2 for i in range(edge.bit_length() - skip))
                 for skip in range(4)]
        raw = bytearray(sizes[0])
        struct.pack_into("<4sIBB3H4I", raw, 0, b"IWi\x08", 0x100, 11, 0, edge, edge, 1, *sizes)
        key = "images/bw_check.iwi"

        def endpoints(values):
            for i, pos in enumerate(range(sizes[1], sizes[0], 128)):
                struct.pack_into("<HH", raw, pos, *values(i))
            media.check_compressed(bytes(raw), edge, key)

        # Keep the low byte fixed while varying red and green.
        endpoints(lambda i: ((1 + i % 240) << 8, i % 181))
        # A flat block or a small repeated table should fail, even if the
        # first endpoint uses a wide spread of low bytes.
        for pattern in (lambda i: (0, 0), lambda i: (i % 173, 0), lambda i: (0x1234, i)):
            with self.assertRaisesRegex(ValueError, "color detail"):
                endpoints(pattern)

    def test_sampler_order_matches_the_iw4_renderer(self):
        # The renderer cannot look up the second sampler of an unsorted
        # table reliably. Exercise the serialized x86 table as installed.
        packed = zlib.decompress(media.distribution.read(media.RUNTIME, "mod.ff")[21:])
        def sampler(key, kind):
            tag = 0
            for c in key.lower():
                tag = (tag * 33 ^ ord(c)) & 0xFFFFFFFF
            return struct.pack("<IccBB", tag, key[:1].encode(), key[-1:].encode(), 0x14, kind)
        spec, color = sampler("specularMap", 8), sampler("colorMap", 2)
        self.assertEqual(packed.count(spec), len(media.ARM_MODELS) - 3 * len(media.PAGES))
        for table in packed.split(spec)[1:]:
            self.assertEqual(table[4:12], color)
        for tag in ("tag_flash", "tag_brass", "tag_barrel_rotate", "j_gun", "j_grenade_round"):
            self.assertIn(tag.encode() + b"\0", packed)

    def test_compass_uses_the_correct_silhouette_and_side_per_aircraft(self):
        import zipfile

        import strike_contacts as contacts
        seen = set()
        silhouettes = set()
        source = media.distribution.read(media.RUNTIME, "bw_assets.iwd")
        with zipfile.ZipFile(io.BytesIO(source)) as archive:
            for name in contacts.KINDS:
                asset = contacts.vehicle_text(name).decode().split("\\")
                self.assertEqual(asset[0], "VEHICLEFILE")
                vehicle = dict(zip(asset[1::2], asset[2::2], strict=True))
                self.assertEqual(vehicle["turretWeaponName"] == "cobra_player_minigun_mp", name == "osprey")
                self.assertEqual("highEngineSnd" in vehicle, name not in ("osprey", "escort"))
                planes = []
                for side, field in (("friend", "compassFriendlyIcon"), ("hostile", "compassEnemyIcon")):
                    key = vehicle[field]
                    self.assertEqual(key, contacts.label(name, side))
                    image = archive.read(f"images/{key}.iwi")
                    self.assertEqual(image, contacts.texture(name, side))
                    planes.append(image[35::4])
                    seen.add(key)
                silhouettes.add(planes[0])
                self.assertGreater(sum(planes[0]), 120 * 255)
                if name == "stealthhelo":
                    self.assertFalse(any(planes[1]))
                else:
                    self.assertEqual(*planes)
        self.assertEqual(seen, set(contacts.GLYPHS))
        self.assertEqual(len(seen), 12)
        self.assertEqual(len(silhouettes), 6)

    def test_release_covers_artwork_geometry_and_audio(self):
        self.assertEqual(set(media.validate()), set(media.FILES))
        self.assertEqual(set(HULLS), set(media.FIELD_MODELS) - set(media.ARM_MODELS))
        self.assertEqual(len(media.ICONS), 32)
        data = media.distribution.read(media.RUNTIME, "mod.ff")
        self.assertEqual(data[13:21], bytes(8))
        payload = zlib.decompress(data[21:])
        names = [*media.ICONS.values(), *media.PORTRAITS, *HULLS, *audio.CUES, "bw_field",
                 "bw_hound_idle", "bw_hound_trot", "bw_hound_run", "bw_hound_bark",
                 "bw_rcxd_stop", "bw_rcxd_drive", "bw_rcxd_reverse", "bw_dragon_spin",
                 "bw_operator_eye", "tag_player", "bw_osprey_spin", *media.strike_contacts.GLYPHS,
                 "bw_scout_spin", "bw_rover_drive", "bw_rover_stop", "bw_rover_reverse",
                 *media.strike_radio.NAMES,
                 *("bw_" + kind + "_mp" for kind in media.strike_contacts.KINDS)]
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
