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
            self.assertEqual(ordinary[key], data.replace(b"viewmodel_bw_rotary_fire", b"viewmodel_m240_hb_fire")
                             .replace(b"viewmodel_bw_rotary_ads_fire", b"viewmodel_m240_hb_ads_fire"))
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
        self.assertIn("xmodel,bw_patrol_shepherd", extra)
        self.assertIn("xmodel,body_complete_sp_juggernaut", extra)
        for clip in local.DOG_MOVES:
            self.assertIn("xanim,bw_patrol_" + clip, extra)
        for key in ("fire", "ads_fire"):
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
