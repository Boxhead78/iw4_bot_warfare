"""Guard the feed artwork and the boundary with combat, rewards and menus."""

import json
import struct
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import strike_feed as feed
import strike_obituaries as art
import strike_slots as slots
import strike_stencil as stencil
import strike_weapons as equipment


class ObituaryTests(unittest.TestCase):
    def records(self):
        for key in feed.DEVICES:
            yield "weapons/mp/" + feed.visual(key), feed.definition(key, "Test")
        yield from equipment.files().items()
        # The local launcher is separate from the remote missile.
        yield (
            "weapons/mp/" + art.LAUNCHER,
            (rb"WEAPONFILE\killIcon\bw_badge_valkyrie\killIconRatio\1:1\weaponType\rocketlauncher"),
        )

    def test_only_the_two_render_fields_change(self):
        data = dict(self.records())
        self.assertEqual(set(data), set(art.RECIPES))
        self.assertEqual(set(art.NAMES), set(feed.DEVICES) | set(feed.HELD))
        self.assertFalse(set(art.NAMES.values()) & set(slots.NAMES.values()))
        for path, body in data.items():
            key = art.RECIPES[path]
            with self.subTest(path=path):
                result = art.bind(path, body)
                before = body.split(b"\\")
                after = result.split(b"\\")
                self.assertEqual(before[1::2], after[1::2])
                count = 0
                for field, a, b in zip(before[1::2], before[2::2], after[2::2], strict=True):
                    if field == b"killIcon":
                        count += 1
                        self.assertEqual(b, art.NAMES[key].encode("ascii"))
                        self.assertNotEqual(a, b)
                    elif field == b"killIconRatio":
                        count += 1
                        self.assertEqual(b, f"{art.ratio(key)}:1".encode("ascii"))
                    else:
                        self.assertEqual(a, b)
                self.assertEqual(count, 2)
                with self.assertRaises(ValueError):
                    art.bind(path, result)
        self.assertEqual(art.RECIPES["weapons/mp/" + art.LAUNCHER], "valkyrie")
        self.assertEqual(art.RECIPES["weapons/mp/" + feed.visual("valkyrie")], "valkyrie")

    def test_no_invented_feed_for_stock_kills_and_nonlethal_items(self):
        for key in ("ac130", "predator", "uav", "advanced", "recon", "sam", "vest", "jugger", "reconarmor"):
            with self.assertRaises(ValueError):
                art.texture(key)
        path = "weapons/mp/" + feed.visual("dogs")
        for data in (
            b"bad",
            feed.definition("ims", "Wrong"),
            feed.definition("dogs", "Duplicate") + rb"\killIconRatio\1:1",
        ):
            with self.assertRaises(ValueError):
                art.bind(path, data)

    def test_clear_edges_low_resolution_contrast_and_no_ribbon(self):
        shapes = set()
        for key in art.NAMES:
            with self.subTest(key=key):
                icon = art.texture(key)
                width = 64 * art.ratio(key)
                self.assertIn(width, (64, 128, 256))
                self.assertEqual(icon[:4], b"IWi\x08")
                self.assertEqual(struct.unpack_from("<3H", icon, 10), (width, 64, 1))
                self.assertEqual(struct.unpack_from("<4I", icon, 16), (len(icon),) * 4)
                self.assertEqual(len(icon), 32 + width * 64 * 4)
                cells = list(struct.iter_unpack("4B", icon[32:]))
                self.assertTrue(all(b == g == r for b, g, r, _ in cells))
                self.assertFalse(
                    any(
                        a
                        for i, (*_, a) in enumerate(cells)
                        if min(i % width, width - 1 - i % width, i // width, 63 - i // width) < 2
                    )
                )
                self.assertGreater(sum(a >= 144 and b < 100 for b, _, _, a in cells), 75)
                # Average four source samples in each axis, approximating a
                # small game row. Require a solid core and transparent space.
                lit = []
                for y in range(0, 64, 4):
                    for x in range(0, width, 4):
                        region = [cells[(y + dy) * width + x + dx] for dy in range(4) for dx in range(4)]
                        lit.append(sum(a * b for b, _, _, a in region) // (16 * 255))
                self.assertGreater(sum(x > 160 for x in lit), len(lit) * 0.06)
                self.assertGreater(sum(x == 0 for x in lit), len(lit) * 0.14)
                shapes.add((width, bytes(x > 125 for x in lit)))
        self.assertEqual(len(shapes), len(art.NAMES))
        with self.assertRaises(ValueError):
            stencil.sprite(bytes([255]) * 4096, 64, 64)

    def test_adjacent_feed_rows_leave_room_for_the_outline(self):
        # The 720p feed advances by 27 px per message. The texture box
        # itself can span 36 px. Check the lit centre, including placement.
        for key in art.NAMES:
            with self.subTest(key=key):
                icon = art.texture(key)
                width = 64 * art.ratio(key)
                pixels = struct.iter_unpack("4B", icon[32:])
                rows = [i // width for i, (b, _, _, a) in enumerate(pixels) if b * a >= 128 * 255]
                height = 18 if width == 256 else 36
                top = (min(rows) - 32) * height / 64
                bottom = (max(rows) + 1 - 32) * height / 64
                self.assertGreaterEqual(top, -12.5)
                self.assertLessEqual(bottom, 12.5)
                self.assertLessEqual(bottom - top, 23)
                self.assertGreaterEqual(bottom - top, 12)

    def test_stage_once_with_matching_materials_no_script_precache(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            folder = root / "candidate"
            order = ["material,keep"]
            added = art.prepare(folder, order)
            self.assertEqual(order, ["material,keep", *("material," + n for n in art.NAMES.values())])
            self.assertEqual(len(added), len(art.NAMES))
            self.assertEqual(len({sha256(b).digest() for b in added.values()}), len(added))
            for n in art.NAMES.values():
                self.assertEqual(
                    (folder / "raw/images" / (n + ".iwi")).read_bytes(), added["images/" + n + ".iwi"]
                )
                material = json.loads((folder / "raw/materials" / (n + ".json")).read_text())
                self.assertEqual(material["textures"][0]["image"], n)
            with self.assertRaises(ValueError):
                art.prepare(folder, [])
            with self.assertRaises(ValueError):
                art.prepare(root / "duplicate", order)
            script = (ROOT / "scripts/mp/bw_strikes.gsc").read_text()
            self.assertNotIn("bw_obit_", script)


if __name__ == "__main__":
    unittest.main()
