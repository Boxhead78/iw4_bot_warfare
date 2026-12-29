"""A weapon body and a hidden upgrade can share a material, never a surface."""

import contextlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_model_surfaces as check
import strike_geometry


class SurfaceTests(unittest.TestCase):
    def generate(self, root, shared):
        def tri(index):
            skin = ((index, 1.0), (0, 0.0), (0, 0.0), (0, 0.0))
            return [
                (pos, (0.0, 0.0, 1.0), (0.0, 0.0), skin)
                for pos in [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
            ]

        nodes = [
            {"name": "j_gun", "translation": [0, 0, 0], "children": [1]},
            {"name": "tag_xmags", "translation": [0, 1, 0]},
        ]
        groups = {"metal": tri(0) + tri(1)} if shared else {("metal", i): tri(i) for i in range(2)}
        model = root / "rifle.glb"
        with contextlib.redirect_stdout(io.StringIO()):
            strike_geometry.geometry(model, groups, nodes)
        with zipfile.ZipFile(root / "kit.iwd", "x") as z:
            prefix = b"WEAPONFILE\\gunModel\\rifle\\hideTags\\"
            z.writestr("weapons/mp/standard", prefix + b"tag_xmags")
            z.writestr("weapons/mp/duplicate", prefix + b"tag_xmags\\")
            z.writestr("weapons/mp/extended", prefix)
        return model

    def test_detects_body_suppressed_with_upgrade(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.generate(root, True)
            n, k, failures = check.audit(root, root / "kit.iwd")
            self.assertEqual((n, k), (1, 2))
            self.assertEqual(
                failures,
                [
                    ("rifle", "weapons/mp/standard", "metal", ["tag_xmags"], ["j_gun"]),
                    ("rifle", "weapons/mp/standard", "<whole model>", ["tag_xmags"], []),
                ],
            )

    def test_sections_and_camo_variants_keep_their_own_masks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.generate(root, False)
            (root / "rifle_woodland.glb").write_bytes(base.read_bytes())
            self.assertEqual(check.audit(root, root / "kit.iwd"), (2, 4, []))
            with self.assertRaises(ValueError):
                list(check.sections(base.read_bytes()[:-1]))

    def test_full_mask_is_detected(self):
        self.assertEqual(
            list(check.conflicts([("metal", {"j_gun"})], {"j_gun"})), [("<whole model>", ["j_gun"], [])]
        )
