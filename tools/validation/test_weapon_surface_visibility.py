"""Synthetic tests for the linked IW4 weapon surface masks."""

import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validation import weapon_surface_visibility as check


BODY = "viewmodel_bw_example"
TAGS = ["j_gun", "tag_sight_on", "tag_xmags", "tag_silencer", "j_slide"]
POINTERS = [0x30000101 + i * 16 for i in range(7)]


def asset(name, surfaces, pointers=None, tags=TAGS):
    h = bytearray(check.MODEL_SIZE)
    n = len(tags)
    count = len(surfaces)
    struct.pack_into("<i3B", h, 0, -1, n, 1, count)
    struct.pack_into("<7i", h, 36, *([-1] * 7))
    struct.pack_into("<HHi", h, 68, count, 0, -2)
    if pointers:
        struct.pack_into("<6I", h, 36, *pointers[:6])
        struct.pack_into("<I", h, 72, pointers[6])
    record = h + name.encode("ascii") + b"\0"
    if not pointers:
        record.extend(struct.pack(f"<{n}H", *range(1, n + 1)))
        record.extend(bytes(n * 33 + (n - 1) * 21))
    record.extend(struct.pack(f"<{count}i", *([0x30000001] * count)))
    if not pointers:
        record.extend(struct.pack("<iiH26x", -1, -1, count) + b"surface\0")
        for group in surfaces:
            s = bytearray(check.SURFACE_SIZE)
            struct.pack_into("<2H", s, 2, 3, 1)
            for i in group:
                s[40 + 4 * (i // 32) + 3 - (i % 32) // 8] |= 128 >> (i % 8)
            record.extend(s)
    return bytes(record)


def data(*records, tags=TAGS):
    n = len(tags) + 1
    raw = bytearray(40)
    raw.extend(struct.pack("<IiIi", n, -1, len(records), -1))
    raw.extend(bytes(4) + check.INLINE * len(tags))
    raw.extend(b"".join(tag.encode("ascii") + b"\0" for tag in tags))
    raw.extend(b"".join(records))
    struct.pack_into("<I", raw, 0, len(raw) - 40)
    return bytes(raw)


class VisibilityTests(unittest.TestCase):
    def test_sight_and_receiver_must_not_share_a_surface(self):
        expected = [
            ("surface 0", ["tag_sight_on"], ["j_gun", "j_slide"]),
            ("<whole model>", ["tag_sight_on"], []),
        ]
        for linked, errors in [([[0, 4], [1]], []), ([[0, 4, 1]], expected)]:
            with self.subTest(linked=linked):
                groups, count = check.models(data(asset(BODY, linked)), {BODY})
                self.assertEqual(count, 1)
                self.assertEqual(list(check.conflicts(groups[BODY], {"tag_sight_on"})), errors)

    def test_independent_attachments_and_cross_word_mask(self):
        tags = TAGS + [f"bone_{i}" for i in range(100)]
        raw = data(asset(BODY, [[0, 31, 32, 99], [2, 3]], tags=tags), tags=tags)
        pieces = check.models(raw, {BODY})[0][BODY]
        self.assertEqual(pieces[0][1], {tags[k] for k in (0, 31, 32, 99)})
        for conceal, show in ((2, 3), (3, 2)):
            self.assertEqual(
                list(check.conflicts(pieces, {tags[conceal]})), [("surface 1", [tags[conceal]], [tags[show]])]
            )
        self.assertEqual(list(check.conflicts(pieces, {"tag_xmags", "tag_silencer"})), [])

    def test_shared_finish_applies_its_own_selection(self):
        carrier, red = BODY + "_woodland", BODY + "_red_tiger"
        raw = data(
            asset(BODY, [[0], [1]]),
            asset(carrier, [[0], [2, 3]]),
            asset(red, [[0], [2, 3]], POINTERS),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zone, arsenal = root / "mod.ff", root / "test.iwd"
            zone.write_bytes(b"IWffu100" + struct.pack("<I9x", 276) + zlib.compress(raw))
            with zipfile.ZipFile(arsenal, "x") as z:
                first = f"WEAPONFILE\\gunModel\\{BODY}\\worldModel2\\{carrier}\\hideTags\\tag_sight_on"
                z.writestr("weapons/mp/plain", first)
                z.writestr("weapons/mp/duplicate", first + "\\")
                z.writestr("weapons/mp/alt", f"WEAPONFILE\\gunModel10\\{red}\\hideTags\\tag_xmags")
            self.assertEqual(
                check.audit(zone, arsenal),
                (2, 1, 3, [(red, "weapons/mp/alt", "surface 1", ["tag_xmags"], ["tag_silencer"])]),
            )

    def test_invalid_surfaces_and_aliases_do_not_pass(self):
        carrier, red, blue = (BODY + suffix for suffix in ("_woodland", "_red_tiger", "_blue_tiger"))
        surfaces = [[0], [1]]
        primary = asset(carrier, surfaces)
        clone = asset(red, surfaces, POINTERS)
        changed = asset(blue, surfaces, [*POINTERS[:6], POINTERS[-1] + 8])
        for raw, names in [
            (bytes(42), {BODY}),
            (data(primary)[:60], {BODY}),
            (data(asset(BODY, [[5]])), {BODY}),
            (data(asset(BODY, [[]])), {BODY}),
            (data(primary)[:-1], {carrier}),
            (data(primary, primary), {carrier}),
            (data(primary), {BODY}),
            (data(clone), {red}),
            (data(primary, clone, changed), {carrier, red, blue}),
        ]:
            with self.subTest(names=names), self.assertRaises(ValueError):
                check.models(raw, names)
