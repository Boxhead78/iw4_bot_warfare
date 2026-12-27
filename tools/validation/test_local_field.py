"""Local field assets are optional. Tests use synthetic inputs only."""
from pathlib import Path
import math
import struct
import sys
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import field_local as local
import field_maps
import field_rotary
import strike_weapons


class LocalFieldTests(unittest.TestCase):
    def test_only_local_build_requests_the_extra_motion(self):
        ordinary = strike_weapons.files()
        custom = strike_weapons.files(compact=True)
        self.assertEqual(ordinary.keys(), custom.keys())
        self.assertEqual(len(custom), 2)
        for key, data in custom.items():
            if key.endswith(strike_weapons.LAUNCHER):
                self.assertEqual(ordinary[key], data)
                continue
            decoded = data
            for action in field_rotary.ACTIONS:
                name = field_rotary.label(action).encode()
                self.assertIn(name, data)
                decoded = decoded.replace(name, field_rotary.source(action).encode())
            self.assertEqual(ordinary[key], decoded)
            self.assertEqual(data.count(b"viewmodel_bw_rotary_fire"), 2)
            self.assertEqual(data.count(b"viewmodel_bw_rotary_ads_fire"), 2)

    def test_every_map_including_original_hosts_uses_the_local_alias(self):
        files = field_maps.files(compact=True)
        self.assertEqual(set(files), {field_maps.TABLE})
        rows = [r.split(",") for r in files[field_maps.TABLE].decode("ascii").splitlines()[1:]]
        self.assertEqual([r[0] for r in rows], sorted(field_maps.rotation()))
        self.assertTrue(all(r[1:] == ["bw_patrol", "so_takeover_estate"] for r in rows))
        with self.assertRaises(ValueError):
            field_maps.files(b"unrecognized", compact=True)

    def test_private_asset_names_are_absent_from_the_public_order(self):
        normal, expanded = local.base_order(), local.local_order()
        self.assertEqual(len(set(normal)), len(normal))
        self.assertEqual(len(set(expanded)), len(expanded))
        extra = set(expanded) - set(normal)
        self.assertEqual([e for e in expanded if e not in extra], normal)
        self.assertIn("xanim,viewmodel_bw_bolt_reload_empty", extra)
        self.assertIn("xmodel,bw_patrol_shepherd", extra)
        self.assertIn("xmodel,body_complete_sp_juggernaut", extra)
        for clip in local.DOG_MOVES:
            self.assertIn("xanim,bw_patrol_" + clip, extra)
        for key in field_rotary.ACTIONS:
            self.assertIn("xanim,viewmodel_bw_rotary_" + key, extra)
        self.assertFalse(any("german_shepherd_" in s for s in expanded))

    def test_unknown_zone_formats_and_overreads_fail_closed(self):
        data = struct.pack("<I", 32) + bytes(68)
        header = b"IWffu100" + struct.pack("<I", 276) + bytes(9)
        self.assertEqual(local.payload(header + zlib.compress(data)), data)
        for bad in (b"", b"bad" + header[3:] + zlib.compress(data), header + zlib.compress(data[:-1])):
            with self.assertRaises(ValueError):
                local.payload(bad)
        with self.assertRaises(ValueError):
            local.Block(b"raw").take(4)

    def test_bolt_issue_uses_optional_empty_reload_and_only_on_the_right_platform(self):
        import arsenal_profiles as guns

        stock = guns.weapon_files()
        local_files = guns.weapon_files(compact=True)
        changed = {key for key, body in stock.items() if local_files[key] != body}
        expected = set()
        for key in ("l118a", "l96a1", "ballista", "msr"):
            for options in guns.variants(guns.PROFILES[key]):
                expected.add("weapons/mp/" + guns.weapon_name(key, options))
        retargeted = set()
        for gun in ("olympia", "hs10", "ksg", "ksg12", "m1216"):
            for options in guns.variants(guns.PROFILES[gun]):
                path = "weapons/mp/" + guns.weapon_name(gun, options)
                retargeted.add(path)
                if gun == "m1216":
                    self.assertIn(b"\\reloadAnim\\viewmodel_bw_cluster_reload", local_files[path])
                    self.assertIn(b"\\reloadEmptyAnim\\viewmodel_bw_cluster_empty", local_files[path])
                self.assertIn(b"viewmodel_bw_", local_files[path])
                self.assertIn(b"\\reloadStartAnim\\viewmodel_bw_" if gun in {"hs10", "ksg", "ksg12"} else
                              b"\\fireAnim\\viewmodel_bw_index_fire" if gun == "m1216" else
                              b"\\reloadAnim\\viewmodel_bw_stack_reload", local_files[path])
        self.assertEqual(changed, expected | retargeted)
        for key in expected:
            normal = b"\\reloadEmptyAnim\\viewmodel_cheytac_reload_empty"
            local_clip = b"\\reloadEmptyAnim\\viewmodel_bw_bolt_reload_empty"
            self.assertEqual(stock[key], local_files[key].replace(local_clip, normal))

    def test_bolt_actions_preserve_clip_and_bolt_and_only_one_end_marker(self):
        import field_bolt as motion

        zone = object.__new__(local.Zone)
        zone.slots = ["", "tag_clip", "j_bolt", "hand", "clipin", "bolt_open", "end"]
        still = (0, 0, 0, 32767)
        origin = (0., 0., 0.)
        closed = [(0, still)]
        home = [(0, origin)]
        mag = motion.Clip(bytes(88), 68, [(4, 47/68), (6, 1)],
                          {1: closed, 2: None, 3: closed},
                          {1: [*home, (31, (0., 0., -5.)), (68, origin)], 2: None, 3: home})
        bolt = motion.Clip(bytes(88), 28, [(5, 7/28), (6, 1)],
                           {1: None, 2: [(0, still), (7, (2350, 0, 0, 32683)), (28, still)],
                            3: [(0, (0, 0, 0, -32767))]},
                           {1: None, 2: [*home, (7, (1., 0., 0.)), (28, origin)], 3: home})
        total = motion.compose(zone, mag, bolt)
        self.assertEqual([(k, round(t*116)) for k, t in total.notes], [(4, 47), (5, 88), (6, 116)])
        self.assertEqual(total.rotations[3], closed)
        self.assertEqual(dict(total.positions[1])[31], (0., 0., -5.))
        self.assertEqual(dict(total.positions[2])[88], (1., 0., 0.))
        packed = motion.pack(total)
        self.assertEqual(packed[17:27], bytes((0, 0, 1, 0, 2, 1, 1, 1, 0, 3)))
        self.assertIn(b"viewmodel_bw_bolt_reload_empty\0", packed)
        self.assertEqual(struct.unpack_from("<H", packed, 14), (116,))
        bolt.frames += 1
        with self.assertRaises(ValueError):
            motion.compose(zone, mag, bolt)

    def test_rotary_carry_and_sight_cancel_at_full_aim(self):
        correction = field_rotary.OFFSET
        body = (-4.6318, 0., -1.377)
        shoulder = field_rotary.shift_torso(body, correction)
        expected = (-3.6609, 3.9111, .603)
        lift = [(0, (0., 0., 0.)), (6, tuple(x * .5 for x in expected)), (13, expected)]
        rise = field_rotary.aim(lift, correction, True)
        fall = field_rotary.aim(list(reversed(lift)), correction, False)
        self.assertEqual(rise, list(reversed(fall)))
        self.assertEqual(rise[0], lift[0])
        for x, y, a, b in zip(body, expected, shoulder, rise[-1][1]):
            self.assertAlmostEqual(x + y, a + b)
        with self.assertRaises(ValueError):
            field_rotary.shift_torso((0., 0., 0.), correction)
        with self.assertRaises(ValueError):
            field_rotary.aim(lift, correction, False)
        with self.assertRaises(ValueError):
            field_rotary.install({"idleAnim": "wrong"})

    def test_rotary_aim_can_be_stored_without_short_range_position_keys(self):
        import field_bolt as motion

        meta = bytearray(88)
        meta[68:72] = b"\xff" * 4
        clip = motion.Clip(meta, 13, [], {1: [(0, (0, 0, 0, 32767)), (13, (0, 0, 0, 32767))]},
                           {1: [(0, (0., 0., 0.)), (13, (-2.96, 6.27, 2.8))]})
        encoded = motion.pack(clip, field_rotary.label("ads_up"))
        self.assertEqual(encoded[68:72], bytes(4))
        self.assertEqual(encoded[22:26], bytes((0, 1, 0, 0)))
        self.assertEqual(struct.unpack_from("<H", encoded, 10), (0,))
        self.assertEqual(struct.unpack_from("<I", encoded, 32), (14,))

    def test_motion_keeps_old_tracks_and_their_translation_indices(self):
        # One animated orientation, one static translation, 141 stationary tracks.
        # A dense test clip catches off-by-one errors in both translation groups.
        zone = object.__new__(local.Zone)
        zone.slots = ["", *(f"item_{i}" for i in range(142)), "tag_barrel_rotate"]
        label = b"viewmodel_m240_hb_fire\0"
        meta = bytearray(132)
        meta[:4] = b"\xff" * 4
        struct.pack_into("<6H", meta, 4, 144, 1, 3, 0, 0, 9)
        meta[17:27] = bytes([141, 0, 1, 0, 0, 0, 0, 1, 141, 142])
        struct.pack_into("<Iff", meta, 36, 0, 30, 30/9)
        struct.pack_into("<I", meta, 32, 8)
        older = struct.pack("<142H", *range(1, 143))
        values = struct.pack("<3f", 1.25, 2.5, 3.75)
        keys = struct.pack("<8h", 0, 0, 0, 32767, 1, 2, 3, 32767)
        zone.b = bytes(meta) + label + older + bytes([0, 9, *range(142)]) + b"\x01\0" + values + keys
        encoded = local.rotor_fire(zone, False)
        start = 88 + len(b"viewmodel_bw_rotary_fire\0")
        self.assertEqual(encoded[start:start+284], older)
        self.assertEqual(encoded[start+284:start+286], struct.pack("<H", 143))
        self.assertEqual(encoded[26], 143)
        self.assertEqual(struct.unpack_from("<3H", encoded, 4), (155, 2, 3))
        self.assertEqual(encoded[start+286:start+298], bytes([0, 9, *range(10)]))
        self.assertEqual(encoded[start+298:start+441], bytes(range(143)))
        self.assertEqual(encoded[start+445:start+457], values)
        self.assertEqual(encoded[start+457:start+473], keys)
        spin = list(struct.iter_unpack("<4h", encoded[start+473:]))
        self.assertEqual(len(spin), 10)
        for i, (x, y, z, w) in enumerate(spin):
            self.assertEqual((y, z), (0, 0))
            self.assertAlmostEqual(math.hypot(x, w), 32767, delta=1)
            phase = math.pi * i / (6 * .052 * 30)
            self.assertAlmostEqual(x/32767, math.sin(phase), places=4)
            self.assertAlmostEqual(w/32767, math.cos(phase), places=4)
        with patch.object(zone, "slots", ["", "tag_barrel_rotate"]):
            with self.assertRaises(ValueError):
                local.rotor_fire(zone, False)

    def test_insert_before_fixed_rotations_remaps_both_translation_kinds(self):
        # The new rotational track sits between one dynamic and two fixed
        # rotations. Translation channels arrive in a different order and
        # can contain their own timeline bytes.
        zone = object.__new__(local.Zone)
        zone.slots = ["", *(f"item_{i}" for i in range(142)), "tag_barrel_rotate"]
        label = b"viewmodel_m240_hb_ads_fire\0"
        meta = bytearray(132)
        meta[:4] = b"\xff" * 4
        meta[17:27] = bytes([139, 0, 1, 0, 2, 1, 0, 1, 140, 142])
        tags = struct.pack("<142H", *range(1, 143))
        offsets = bytes([0, 9, 141, 0, 4, 9, 140, *range(140)])
        sizes = struct.pack("<10H", 1, *range(8), 2)
        struct.pack_into("<6H", meta, 4, len(offsets), 10, 9, 9, 0, 9)
        struct.pack_into("<IIff", meta, 32, 8, 0, 30, 30/9)
        translations = struct.pack("<9f", *range(9))
        tail = bytes(range(9))
        zone.b = bytes(meta) + label + tags + offsets + sizes + translations + bytes(16) + tail
        result = local.rotor_fire(zone, True)
        start = 88 + len(b"viewmodel_bw_rotary_ads_fire\0")
        expected = [*range(1, 141), 143, 141, 142]
        self.assertEqual(list(struct.unpack_from("<143H", result, start)), expected)
        offset = start + 286
        moved = bytes([0, 9, *range(10), 142, 0, 4, 9, 141, *range(140), 140])
        self.assertEqual(result[offset:offset+len(moved)], moved)
        offset += len(moved)
        self.assertEqual(result[offset:offset+22], sizes[:2] + b"\x09\x00" + sizes[2:])
        self.assertEqual(result[offset+22:offset+58], translations)
        self.assertTrue(result.endswith(tail))
