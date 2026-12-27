"""Source storage and exact reassembly for the public game archives."""

import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import deploy
import strike_distribution as parts


class AssetPiecesTests(unittest.TestCase):
    def setUp(self):
        cache = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(cache.cleanup)
        home = Path(cache.name)
        self.build = home / "build"
        self.checkout = home / "runtime"
        self.joined = home / "assembled"
        self.build.mkdir()
        (self.build / "manifest.json").write_bytes(b"{}")
        self.pair = {"mod.ff": bytes(range(39)), "bw_assets.iwd": bytes(range(32))}
        for name, payload in self.pair.items():
            (self.build / name).write_bytes(payload)
        self.expected = {k: hashlib.sha256(v).hexdigest() for k, v in self.pair.items()}
        scale = patch.object(parts, "PART_BYTES", 16)
        scale.start()
        self.addCleanup(scale.stop)

    def test_round_trip_full_and_partial_seams(self):
        parts.export(self.build, self.checkout, self.expected)
        for key in parts.FILES:
            files = parts.sources(self.checkout, key)
            self.assertEqual(len(files), 3 if key == "mod.ff" else 2)
            self.assertEqual(parts.digest(self.checkout, key), self.expected[key])
            self.assertEqual(parts.read(self.checkout, key), self.pair[key])
            self.assertEqual(parts.read(self.build, key), self.pair[key])
            joined = parts.write_verified(self.checkout, key, self.joined / key, self.expected[key])
            self.assertEqual(joined.read_bytes(), self.pair[key])
            with self.assertRaises(FileExistsError):
                parts.write_verified(self.checkout, key, joined, self.expected[key])
        self.assertEqual((self.checkout / "manifest.json").read_bytes(), b"{}")

    def test_small_exports_are_plain(self):
        with patch.object(parts, "PART_BYTES", 39):
            parts.export(self.build, self.checkout, self.expected)
            for key in parts.FILES:
                self.assertEqual(parts.sources(self.checkout, key), (self.checkout / key,))

    def test_extra_bad_names_wrong_size_gaps_and_ambiguous_pair(self):
        parts.export(self.build, self.checkout, self.expected)
        for name in ("mod.ff", "mod.ff.part03", "mod.ff.part000", "mod.ff.part005", "mod.ff.part003.old"):
            p = self.checkout / name
            p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                parts.sources(self.checkout, "mod.ff")
            p.unlink()
        item = self.checkout / "mod.ff.part002"
        item.write_bytes(b"short")
        with self.assertRaises(ValueError):
            parts.sources(self.checkout, "mod.ff")
        item.unlink()
        with self.assertRaises(ValueError):
            parts.sources(self.checkout, "mod.ff")

    def test_no_overwrite_and_reject_mismatch(self):
        with self.assertRaises(ValueError):
            parts.export(self.build, self.build, self.expected)
        with self.assertRaises(ValueError):
            parts.export(self.build, self.checkout, dict(self.expected, **{"mod.ff": "1" * 64}))
        self.assertFalse(self.checkout.exists())
        parts.export(self.build, self.checkout, self.expected)
        with self.assertRaises(ValueError):
            parts.sources(self.checkout, "../mod.ff")
        with self.assertRaises(ValueError):
            parts.write_verified(self.checkout, "mod.ff", self.checkout / "mod.ff", self.expected["mod.ff"])
        (self.checkout / "mod.ff.part002").write_bytes(bytes(16))
        with self.assertRaises(ValueError):
            parts.write_verified(self.checkout, "mod.ff", self.joined / "mod.ff", self.expected["mod.ff"])

        self.assertFalse((self.joined / "mod.ff").exists())

    def test_exact_split_deployment_rejects_drift(self):
        parts.export(self.build, self.checkout, self.expected)
        for key in parts.FILES:
            files = parts.sources(self.checkout, key)
            dest = self.joined / key
            deploy.copy_checked(files, dest, self.expected[key])
            self.assertEqual(dest.read_bytes(), self.pair[key])
            files[0].write_bytes(bytes(16))
            with self.assertRaises(OSError):
                deploy.copy_checked(files, dest, self.expected[key], self.expected[key])
            self.assertEqual(dest.read_bytes(), self.pair[key])
            self.assertFalse(list(self.joined.glob("*.tmp")))
