"""Small invented fixtures exercise the evidence ledger without starting IW4x."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import release_review as review
from PIL import Image


class Evidence(unittest.TestCase):
    def setUp(self):
        tree = tempfile.TemporaryDirectory()
        self.addCleanup(tree.cleanup)
        self.root = Path(tree.name).resolve()
        self.subject = "weapon/sample"
        self.subjects = {
            self.subject: {"name": "Sample", "checks": ["play.fire", "view.action", "sound.owner"]}
        }
        self.components = {"common": ["library.bin"], self.subject: ["tuning.bin"]}
        for key in ["library.bin", "tuning.bin", "game.log"]:
            (self.root / key).write_bytes(key.encode())
        self.rows = {}
        self.manifest = {"components": self.components, "reviews": self.rows}
        self.version = review.input_hashes(self.root, self.components, self.subjects)[self.subject]

    def observe(self, case, *names, result="passed"):
        self.rows[self.subject + "/" + case] = {
            "build": self.version,
            "result": result,
            "note": "Observed on the test timeline.",
            "files": {key: review.file_hash(self.root / key) for key in names},
        }
        return self.rows[self.subject + "/" + case]

    def state(self):
        return review.audit(self.root, self.manifest, self.subjects)[self.subject]["checks"]

    def picture(self, name="test.png", blank=False):
        data = bytes(6) if blank else bytes((1, 2, 3, 7, 5, 4))
        Image.frombytes("RGB", (2, 1), data).save(self.root / name)

    def sound(self, name="test.wav", samples=b"\x10\x20" * 100):
        with wave.open(str(self.root / name), "wb") as file:
            file.setparams((1, 2, 8000, 0, "NONE", ""))
            file.writeframes(samples)

    def test_build_review_requires_three_independent_evidence_types(self):
        self.observe("play.fire", "game.log")
        self.observe("view.action", "game.log")
        self.observe("sound.owner", "game.log")
        self.assertEqual(
            self.state(), {"play.fire": "passed", "view.action": "missing", "sound.owner": "missing"}
        )
        self.picture()
        self.sound()
        self.observe("view.action", "test.png")
        self.observe("sound.owner", "test.wav")
        result = review.audit(self.root, self.manifest, self.subjects)
        self.assertEqual(review.overview(result)["complete"], 1)
        self.assertEqual(len(result[self.subject]["build"]), 64)

    def test_scope_and_overrides_are_part_of_the_fingerprint(self):
        other = "weapon/other"
        more = {other: {"name": "Other", "checks": ["play.fire"]}, **self.subjects}
        before = review.input_hashes(self.root, self.components, more)
        self.observe("play.fire", "game.log")
        (self.root / "tuning.bin").write_bytes(b"new")
        after = review.input_hashes(self.root, self.components, more)
        self.assertEqual(before[other], after[other])
        self.assertEqual(self.state()["play.fire"], "stale")
        (self.root / "library.bin").write_bytes(b"newer")
        self.assertNotEqual(review.input_hashes(self.root, self.components, more)[other], after[other])
        self.subjects[self.subject]["variants"] = ["new"]
        self.assertNotEqual(
            review.input_hashes(self.root, self.components, self.subjects)[self.subject], self.version
        )

    def test_no_pass_on_changed_missing_or_unreviewed_evidence(self):
        original = self.observe("play.fire", "game.log")
        self.assertEqual(self.state()["view.action"], "unreviewed")
        original["note"] = "   "
        self.assertEqual(self.state()["play.fire"], "incomplete")
        original["note"] = "Tested again."
        (self.root / "game.log").write_bytes(b"changed")
        self.assertEqual(self.state()["play.fire"], "changed")
        original["files"] = {"absent.log": "0" * 64}
        self.assertEqual(self.state()["play.fire"], "missing")
        original["result"] = "failed"
        self.assertEqual(self.state()["play.fire"], "failed")

    def test_damaged_and_silent_media_do_not_count(self):
        self.picture(blank=True)
        self.observe("view.action", "test.png")
        self.sound(samples=bytes(32))
        self.observe("sound.owner", "test.wav")
        self.assertEqual(self.state()["view.action"], "damaged")
        self.assertEqual(self.state()["sound.owner"], "damaged")
        self.picture()
        self.sound()
        for name, check in (("test.png", "view.action"), ("test.wav", "sound.owner")):
            path = self.root / name
            path.write_bytes(path.read_bytes()[:45])
            self.observe(check, name)
            self.assertEqual(self.state()[check], "damaged")

    def test_local_files_and_keys_only(self):
        for key in ("../escape", "/absolute", "c:/file", "x\\y", "a//b", "./x", ""):
            with self.assertRaises(ValueError):
                review.local(self.root, key)
        self.observe("play.fake", "game.log")
        with self.assertRaisesRegex(ValueError, "Unknown"):
            self.state()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            json.loads('{"x":0,"x":1}', object_pairs_hook=review.unique)
        for components in ({}, {"common": ["missing"]}, {"common": ["tuning.bin", "tuning.bin"]}):
            with self.assertRaises(ValueError):
                review.input_hashes(self.root, components, self.subjects)

    def test_reward_credits_need_actual_and_visual_evidence(self):
        plan = review.plan()
        by_key = {
            key.split("/")[1]: row["checks"] for key, row in plan.items() if not key.startswith("weapon/")
        }
        self.assertEqual({key for key, data in by_key.items() if "view.feed" in data}, review.KILL_FEED)
        for key in ("hellstorm", "osprey", "dogs", "valkyrie", "ac130", "predator", "heli"):
            self.assertIn("play.credit", by_key[key])
            self.assertIn("view.feed", by_key[key])
        self.assertIn("play.clustercredit", by_key["hellstorm"])
        self.assertIn("view.clusterfeed", by_key["hellstorm"])
        self.assertNotIn("view.feed", by_key["uav"])
        for key in ("knife2", "smaw2", "ashield"):
            self.assertNotIn("view.partial", plan["weapon/" + key]["checks"])
        self.assertIn("view.partial", plan["weapon/crossbow3"]["checks"])

    def test_plan_separates_equipment_and_specialist(self):
        plan = review.plan()
        self.assertIn("play.contact", plan["weapon/m4commando"]["checks"])
        self.assertIn("view.stowed", plan["weapon/riotshield"]["checks"])
        self.assertNotIn("view.empty", plan["weapon/riotshield"]["checks"])
        self.assertIn("view.controls", plan["assault/hellstorm"]["checks"])
        self.assertIn("view.feed", plan["assault/warmachine"]["checks"])
        gunship = plan["assault/gunship"]["checks"]
        for action in ("cannon", "rocket"):
            for kind in ("play", "view", "sound"):
                self.assertIn(f"{kind}.{action}", gunship)
        for key in (
            "play.offaxis",
            "play.cover",
            "play.ammunition",
            "view.impact",
            "sound.impact",
            "sound.nearby",
        ):
            self.assertIn(key, gunship)
        self.assertNotIn("play.deploy", plan["specialist/bonus"]["checks"])
        self.assertIn("support/moab", plan)
        for item in plan.values():
            self.assertEqual(len(item["checks"]), len(set(item["checks"])))

    def test_recompute_contact_and_check_source(self):
        variants = {"gun": []}
        details = [
            {"weapon": "gun", "action": mode, "status": "contact", "samples": 34, "peak": 0.5}
            for mode in ("partial", "empty")
        ]
        data = {
            "profile": "sample",
            "source": hashlib.sha256(b"tuning.bin").hexdigest(),
            "details": details,
            **review.reload_series.summarize(variants, details),
        }
        (self.root / "take").mkdir()
        (self.root / "take" / "stdout.txt").write_text("poses")
        (self.root / "take_server").mkdir()
        (self.root / "take_server" / "bw_uiqa.log").write_text("events")
        meta = {"runs": ["take"], "model": "tuning.bin"}
        with (
            patch.object(review.reload_series, "combinations", return_value=variants),
            patch.object(review.reload_series, "audit", return_value=data) as measure,
        ):
            self.assertEqual(review.verify_contact("sample", data, self.root, meta), "passed")
            self.assertEqual(review.verify_contact("sample", data, self.root, {}), "missing")
            self.assertEqual(
                review.verify_contact("sample", {**data, "covered": 9}, self.root, meta), "incomplete"
            )
            measure.return_value = {**data, "status": "failed"}
            self.assertEqual(review.verify_contact("sample", data, self.root, meta), "failed")
            (self.root / "tuning.bin").write_bytes(b"other")
            self.assertEqual(review.verify_contact("sample", data, self.root, meta), "changed")
            self.assertEqual(review.verify_contact("wrong", data, self.root, meta), "missing")


if __name__ == "__main__":
    unittest.main()
