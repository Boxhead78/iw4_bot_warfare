"""Verify the HUD art check without game assets."""

import io
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hud_sheets as art


class Sheets(unittest.TestCase):
    def setUp(self):
        self.zone = "\n".join(f"material,{kind}test" for kind in art.GROUPS)
        self.sheets = art.pages(self.zone)
        self.log = "\n".join(f"BWDRAW88 find {key} 13 -1 1" for sheet in self.sheets for key in sheet)

    def inputs(self, bad=None, width=854):
        data = []
        for number, sheet in enumerate(self.sheets):
            image = np.full((480, width, 3), 40, dtype=np.uint8)
            x = (width - 640) // 2 + 48
            key = sheet[0]
            value = 244 if key.startswith(art.SILHOUETTES) else 88
            image[43:57, x - 8 : x + 8 + number] = value
            if number == 1:
                if bad == "dark":
                    image[43:57, x - 8 : x + 9] = 102
                elif bad == "blank":
                    image[43:57, x - 8 : x + 9] = 40
                elif bad == "cover":
                    image[:] = 230
            f = io.BytesIO()
            Image.fromarray(image).save(f, "PNG")
            data.append(f)
        return data

    def test_detects_the_dark_preview_in_the_weapon_counter(self):
        self.assertEqual(art.verify(self.sheets, self.inputs(), self.log)["errors"], {})
        self.assertEqual(
            art.verify(self.sheets, self.inputs("dark"), self.log)["errors"],
            {"hud_bw_test": "dark silhouette"},
        )
        for case in ("blank", "cover"):
            self.assertEqual(
                art.verify(self.sheets, self.inputs(case), self.log)["errors"],
                {"hud_bw_test": "empty or obscured"},
            )

    def test_resolutions_and_incomplete_evidence(self):
        for width in (640, 854, 1146):
            self.assertEqual(5, art.verify(self.sheets, self.inputs(width=width), self.log)["cells"])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            art.verify(self.sheets, self.inputs()[:-1], self.log)
        with self.assertRaisesRegex(ValueError, "lookup"):
            art.verify(self.sheets, self.inputs(), self.log.replace("13 -1 1", "13 -1 0", 1))
        captures = self.inputs()
        captures[2] = captures[1]
        with self.assertRaisesRegex(ValueError, "repeated"):
            art.verify(self.sheets, captures, self.log)
        captures[2] = self.inputs(width=640)[2]
        with self.assertRaisesRegex(ValueError, "dimensions"):
            art.verify(self.sheets, captures, self.log)

    def test_new_page_after_last_full_row(self):
        zone = self.zone + "".join(f"\nmaterial,bw_key_zz{i:02}" for i in range(35))
        pages = art.pages(zone)
        self.assertEqual([len(p) for p in pages], [1, 1, 35, 1, 1, 1])
        panels = list(art.menus(pages))
        self.assertEqual(len(panels), 6)
        self.assertIn("bw_probe_sheet3", panels[3])
        self.assertIn("bw_key_zz34", panels[3])
        self.assertIn("56 56 2 2", panels[5])
        self.assertEqual((588, 400), art.center(34))

    def test_malformed_inventories(self):
        for invalid in ("\nmaterial,hud_bw_test", '\nmaterial,bw_key_"a', "\nmaterial,card_bw_orphan"):
            with self.assertRaises(ValueError):
                art.pages(self.zone + invalid)
        with self.assertRaisesRegex(ValueError, "missing group"):
            art.pages(self.zone.replace("material,bw_obit_test", ""))
        with self.assertRaises(ValueError):
            list(art.menus([['" invalid']]))


if __name__ == "__main__":
    unittest.main()
