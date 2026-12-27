"""Regression tests for the opaque weapon sampler pages."""

import json
import struct
import unittest
import zlib

import arsenal_atlas as pages
import strike_assets as media


class AtlasTests(unittest.TestCase):
    def test_only_complete_groups_are_linked(self):
        names = {f"x{i}": (1024, 4) for i in range(7)}
        first = pages.layout(names)
        self.assertEqual(list(first.values()), [["x0", "x1", "x2", "x3"]])
        names["x7"] = (1024, 2)
        final = pages.layout(names)
        self.assertEqual(next(iter(first.items())), next(iter(final.items())))
        names["large"] = (2048, 4)
        self.assertEqual(pages.layout(names), final)

    def test_base_and_specular_quadrants_preserve_each_row(self):
        for bc1, edge, unit in [(True, 16, 8), (False, 8, 4)]:
            parts = []
            for n in range(4):
                src = bytearray(32)
                struct.pack_into("<4sIBB3H", src, 0, b"IWi\x08", 0x100, 11 if bc1 else 1, 0, edge, edge, 1)
                for q in range(edge.bit_length()):
                    rows = max(1, (1 << q) // 4) if bc1 else 1 << q
                    for y in range(rows):
                        src += bytes([40*n+q+y]) * rows * unit
                parts.append(src)
            blob = pages.join_levels(parts, edge, bc1)
            self.assertEqual(struct.unpack_from("<HH", blob, 10), (edge*2, edge*2))
            self.assertEqual(struct.unpack_from("<I", blob, 16)[0], len(blob))
            stop = len(blob)
            for q in range(edge.bit_length()-1, 1 if bc1 else -1, -1):
                rows = (1 << q) // 4 if bc1 else 1 << q
                step = rows * unit
                start = stop - 4*rows*step
                for n in range(4):
                    for y in range(rows):
                        x = start + step*(2*y + n%2 + 2*rows*(n//2))
                        self.assertEqual(blob[x:x+step], bytes([40*n+q+y]) * step)
                stop = start
            with self.assertRaises(ValueError):
                pages.join_levels(parts[:-1], edge, bc1)
            with self.assertRaises(ValueError):
                pages.join_levels([src[:-1], *parts[1:]], edge, bc1)

    def test_only_weapon_coordinates_change(self):
        surfaces = ["mc/part", "mc/bw_paint_woodland", "mc/mtl_weapon_red_dot2"]
        doc = dict(materials=[{"name": key} for key in surfaces],
                   meshes=[{"primitives": [dict(material=i, attributes=dict(TEXCOORD_0=i)) for i in range(3)]}],
                   accessors=[dict(bufferView=i, count=1, type="VEC2", componentType=5126) for i in range(3)],
                   bufferViews=[dict(byteOffset=8*i, byteLength=8, buffer=0) for i in range(3)])
        meta = json.dumps(doc).encode()
        raw = struct.pack("<4sIII4s", b"glTF", 2, 52+len(meta), len(meta), b"JSON") + meta
        raw += struct.pack("<I4s6f", 24, b"BIN\0", .25, .75, .5, 2, .375, .5)
        for n in range(4):
            new = pages.retile(raw, "part", "sheet", n)
            self.assertEqual(new[-16:], raw[-16:])
            self.assertEqual(struct.unpack_from("<2f", new, len(new)-24),
                             (.125+(n%2)*.5, .375+(n//2)*.5))
            self.assertIn(b"mc/sheet", new)
            with self.assertRaises(ValueError):
                pages.retile(new, "part", "sheet", n)

    def test_linked_materials_and_page_inventory(self):
        data = zlib.decompress(media.distribution.read(media.RUNTIME, "mod.ff")[21:])
        for page, members in media.PAGES.items():
            self.assertEqual(media.TEXTURES[page], 2048)
            self.assertEqual(media.TEXTURES[page+"_s"], 1024)
            self.assertIn(b"mc/" + page.encode() + b"\0", data)
            for name in members:
                self.assertNotIn(name, media.TEXTURES)
                self.assertNotIn(b"mc/" + name.encode() + b"\0", data)
                self.assertIn(b"viewmodel_" + name.encode() + b"\0", data)
                self.assertIn(b"weapon_" + name.encode() + b"\0", data)
