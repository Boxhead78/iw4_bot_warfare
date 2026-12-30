"""Exercise an offline installation with dummy media and disposable IW4x roots."""

import hashlib
import json
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))
import deploy
import paired_release as pair
import test_deploy


class PrivateRelease(unittest.TestCase):
    def setUp(self):
        sim = test_deploy.InstallTest()
        sim.setUp()
        self.addCleanup(sim.doCleanups)
        self.sim = sim
        self.module = sim.fake_inventory()
        self.src = []
        prior = {}
        active = {}
        for i, k in enumerate(pair.ASSETS):
            src = sim.staging / k
            src.write_bytes(f"new asset {i}".encode())
            self.src.append(src)
            active[k] = deploy.digest(src)
            for root in sim.roots:
                old = root / deploy.MOD / k
                old.write_bytes(f"retained {i}".encode())
                prior[k] = deploy.digest(old)
        for root in sim.roots:
            old = root / deploy.inventory.MODULE
            old.write_bytes(b"old DLL")
        previous = deploy.digest(old)
        self.voices = {f"{pair.radio_bank.PREFIX}{lang}/a.wav": lang.encode() for lang in ("de", "en")}
        audio = {k: hashlib.sha256(v).hexdigest() for k, v in self.voices.items()}
        for p in (
            patch.object(deploy.inventory, "SERVICE_RECORD", previous),
            patch.multiple(
                pair,
                ASSETS=active,
                PREVIOUS=prior,
                MODULE=deploy.digest(self.module),
                PREVIOUS_MODULE=previous,
                VOICE_TREE=pair.tree(audio),
                VOICE_PATHS=frozenset(audio),
            ),
            patch.object(pair, "voice_files", side_effect=lambda folder: iter(self.voices.items())),
            patch.object(deploy, "prepare_hounds", return_value=None),
        ):
            p.start()
            self.addCleanup(p.stop)
        self.before = sim.contents()
        self.options = {
            "inventory_module": self.module,
            "packages_only": True,
            "local_set": self.src,
            "local_voices": sim.staging,
        }

    def prepare(self):
        deploy.prepare(self.sim.client, self.sim.server, None, self.sim.recovery, **self.options)

    def test_roundtrip(self):
        self.prepare()
        self.assertEqual(self.sim.contents(), self.before)
        for _ in range(2):
            for op in ("apply", "apply", "check"):
                deploy.change(self.sim.recovery, op)
            for rel, data in self.voices.items():
                self.assertEqual((self.sim.client / rel).read_bytes(), data)
                self.assertFalse((self.sim.server / rel).exists())
            for root in self.sim.roots:
                for p in self.src:
                    self.assertEqual((root / deploy.MOD / p.name).read_bytes(), p.read_bytes())
                with zipfile.ZipFile(root / deploy.PACKAGE) as z:
                    self.assertEqual(z.read("retained.txt"), root.name.encode())
                    self.assertEqual(z.read(pair.radio_bank.TABLE), pair.radio_bank.timing())
                    self.assertEqual(z.read(pair.radio_bank.NATIVE_TABLE), pair.radio_bank.native_timing())
                    self.assertTrue(set(z.namelist()).isdisjoint(self.voices))
            deploy.change(self.sim.recovery, "restore")
            self.assertEqual(self.sim.contents(), self.before)

    def test_missing_peer_or_mixed_data(self):
        self.prepare()
        plan = json.loads((self.sim.recovery / "plan.json").read_bytes())["files"]

        def check(rows):
            pair.verify_plan(rows, deploy.MOD, deploy.inventory.MODULE, deploy.PACKAGE)

        check(plan)
        for i, rec in enumerate(plan):
            with self.subTest(path=rec["file"], role=rec["role"]), self.assertRaises(ValueError):
                check(plan[:i] + plan[i + 1 :])
        for field, value in (("role", "server"), ("after", "wrong"), ("before", "private")):
            with self.assertRaises(ValueError):
                check([dict(r, **{field: value}) if r["file"] in self.voices else r for r in plan])
        with self.assertRaises(ValueError):
            check(plan + [plan[0]])

    def test_changed_release_input_stops_early(self):
        self.src[-1].write_bytes(b"stale zone")
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertFalse(self.sim.recovery.exists())
        self.assertEqual(self.sim.contents(), self.before)

    def test_foreign_audio_kept(self):
        first = self.sim.client / next(iter(self.voices))
        first.parent.mkdir(parents=True)
        first.write_bytes(b"local")
        snapshot = self.sim.contents()
        with self.assertRaisesRegex(ValueError, "local recording"):
            self.prepare()
        self.assertEqual(self.sim.contents(), snapshot)

    def test_fresh_mismatch(self):
        (self.sim.server / deploy.MOD / "mod.ff").write_bytes(b"local")
        snapshot = self.sim.contents()
        with self.assertRaisesRegex(ValueError, "Unexpected local inventory"):
            self.prepare()
        self.assertEqual(self.sim.contents(), snapshot)

    def test_no_voice_paths_outside_release(self):
        for key in self.voices:
            with self.assertRaises(ValueError):
                deploy.check_target("server", key, inventory_pair=True)
            with self.assertRaises(ValueError):
                deploy.check_target("client", key)
        with self.assertRaises(ValueError):
            deploy.check_target("client", pair.radio_bank.PREFIX + "en/private.wav", inventory_pair=True)

    def test_no_partial_radio_copy(self):
        self.voices.pop(next(iter(self.voices)))
        with self.assertRaisesRegex(ValueError, "client recordings"):
            self.prepare()
        self.assertFalse((self.sim.recovery / "plan.json").exists())
        self.assertEqual(self.sim.contents(), self.before)
