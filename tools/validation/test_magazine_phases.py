"""Controls for carry timing, cancellations and build identity."""

import copy
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import magazine_phases as phases

WEAPON = "rifle_reflex_xmags_mp"
MODEL = b"hand fixture"
PINS = {key: str(i) * 64 for i, key in enumerate(("mod.ff", "bw_arsenal.iwd", "bw_assets.iwd"))}
PLAN = {
    "pins": PINS,
    "weapon": WEAPON,
    "hand": "le",
    "joint": "tag_clip",
    "parts": ["tag_clip", "tag_xmags"],
    "model_sha256": hashlib.sha256(MODEL).hexdigest(),
    "tactical": {"clip": "partial", "frames": 10, "duration_ms": 500, "holds": [[2, 4], [6, 8]]},
    "empty": {"clip": "dry", "frames": 12, "duration_ms": 600, "holds": [[4, 8]]},
}
SURFACE = np.array([[[0, 0, 0], [0, 4, 0], [0, 0, 4]]], dtype=float)
META = (
    f"BWBIND {WEAPON} 9=partial 10=dry\n"
    "BWCLIP partial 10 out=0.1 in=0.6 end=1.000\n"
    "BWCLIP dry 12 out=0.2 in=0.7 end=1.000\n"
)


def frame(clock, state, sequence, countdown, ammo):
    lines = [
        f"BWTRACE {clock} 0 0 {WEAPON} {state} {sequence} {countdown} {ammo} 30 {ammo} 30 1 1 0 0 0",
        f"BWJOINT77 {clock} 2048 1 tag_clip 0 0 0 0 0 0 0 1",
        f"BWAXIS92 {clock} 2048 1 tag_clip 2 1 0 0 0 1 0 0 0 1",
    ]
    for key in phases.contact.fingers("le"):
        lines.append(f"BWJOINT77 {clock} 2048 0 {key} 0 0.4 1 1 0 0 0 1")
    lines.append(f"BWPLAY {clock} 0 0 0 0 4096 12 {WEAPON} {state} {countdown} {sequence} 0 0")
    return "\n".join(lines) + "\n"


def action(start=100, empty=False, switch=None):
    duration, sequence, ammo = (600, 526, 0) if empty else (500, 13, 7)
    size = duration if switch is None else switch
    rows = [frame(start + d, 8, sequence, duration - d, ammo) for d in range(0, size, 50)]
    if switch is None:
        rows.append(frame(start + size, 0, 0, 0, 30))
    else:
        rows.append(frame(start + size, 4, 21 if empty else 531, 220, ammo))
    return "".join(rows)


def review(log, *, plan=PLAN, pins=PINS):
    files = {
        "demo": log.encode(),
        "recording": json.dumps({"pins": pins, "gsc_checkout": "test"}).encode(),
        "body": MODEL,
        "plan": json.dumps(plan).encode(),
    }
    with (
        patch.object(Path, "open", side_effect=lambda *a, **k: io.StringIO(log)),
        patch.object(Path, "read_bytes", lambda p: files[p.name]),
        patch.object(phases.contact, "mesh_triangles", return_value=SURFACE),
    ):
        return phases.audit(Path("demo"), Path("recording"), Path("body"), Path("plan"))


class ReloadPhases(unittest.TestCase):
    def setUp(self):
        self.log = META + action() + action(1000, True)

    def test_confirmed_holds_count_only_in_the_correct_action(self):
        result = review(self.log)
        self.assertTrue(result["passed"])
        self.assertEqual(result["counts"], {"contact": 2})
        self.assertEqual(result["attempts"][0]["holds"][1]["window"], [400, 500])
        self.assertEqual(result["attempts"][1]["holds"][0]["samples"], 5)
        self.assertEqual(result["actions"]["empty"]["markers"][1], "in=0.7")
        self.assertEqual(result["log_sha256"], hashlib.sha256(self.log.encode()).hexdigest())

    def test_each_build_model_and_log_has_its_own_identity(self):
        with self.assertRaises(ValueError):
            review(self.log, pins={**PINS, "mod.ff": "f" * 64})
        with self.assertRaises(ValueError):
            review(self.log, plan={**PLAN, "model_sha256": "f" * 64})
        with self.assertRaises(ValueError):
            review(self.log + self.log)
        with self.assertRaises(ValueError):
            review(self.log.replace("9=partial", "9=dry"))
        with self.assertRaises(ValueError):
            review(self.log.replace("dry 12", "dry 11"))

    def test_partial_or_empty_switch_is_not_a_pass(self):
        first = action(100, switch=100)
        second = action(800, True, 350)
        interrupted = review(META + first + second)
        self.assertFalse(interrupted["passed"])
        self.assertEqual(interrupted["counts"], {"interrupted": 2})
        self.assertEqual(interrupted["missing"], ["empty", "tactical"])
        self.assertEqual(interrupted["attempts"][1]["holds"][0]["status"], "interrupted")
        retried = review(META + first + second + action(2000) + action(3000, True))
        self.assertTrue(retried["passed"])
        self.assertEqual(retried["counts"], {"interrupted": 2, "contact": 2})

    def test_do_not_hide_an_earlier_bad_grip_with_an_interrupt_or_a_retry(self):
        bad = action(100, switch=350).replace("2048 1 tag_clip 0 0 0 0", "2048 1 tag_clip 0 6 0 0")
        result = review(META + bad + action(1000) + action(2000, True))
        self.assertFalse(result["passed"])
        self.assertEqual(result["attempts"][0]["status"], "detached")
        self.assertEqual(result["attempts"][0]["holds"][1]["status"], "interrupted")

    def test_require_the_actual_stow_sequence_and_preserved_ammo(self):
        for wrong in (frame(450, 4, 19, 220, 0), frame(450, 4, 21, 220, 1)):
            stopped = action(100, True, 350).replace(frame(450, 4, 21, 220, 0), wrong)
            result = review(META + stopped + action(1000) + action(2000, True))
            self.assertFalse(result["passed"])
            self.assertEqual(result["attempts"][0]["reason"], "unverified interruption")

    def test_observer_rewind_and_owner_change_cannot_validate_real_holds(self):
        for state in ("1 2 0 0", "1 1 4 0", "0 0 0 55", "4 4 0 0"):
            log = self.log.replace("BWPLAY 250 0 0 0 0", f"BWPLAY 250 {state}")
            with self.assertRaisesRegex(ValueError, "one live owner"):
                review(log)

    def test_an_aborted_partial_hold_preserves_visible_contact_loss(self):
        initial = action(100, switch=200)
        initial = initial.replace("BWJOINT77 250 2048 1 tag_clip 0 0", "BWJOINT77 250 2048 1 tag_clip 0 6")
        result = review(META + initial + action(1000) + action(2000, True))
        first = result["attempts"][0]
        self.assertFalse(result["passed"])
        self.assertEqual(first["switch"], 300)
        self.assertEqual(first["status"], "detached")
        self.assertEqual(first["holds"][0]["observed"]["lost"], [250])

    def test_truncated_animation_metadata_fails_cleanly(self):
        for prefix in ("BWPLAY 100", "BWBIND weapon", "BWCLIP "):
            with self.assertRaisesRegex(ValueError, "Truncated animation"):
                review(prefix + "\n" + self.log)

    def test_bad_timing_weight_or_exit_remains_incomplete(self):
        for log in (
            self.log.replace("BWAXIS92 250", "BWAXIS92 251"),
            self.log.replace("BWPLAY 250", "BWPLAY 251"),
            self.log.replace("8 350 13 0 0", "8 350 14 0 0"),
            self.log.replace("8 13 350 7", "8 13 175 7"),
            self.log.replace(frame(250, 8, 13, 350, 7), ""),
            self.log.removesuffix(frame(1600, 0, 0, 0, 30)),
        ):
            with self.subTest(length=len(log)):
                try:
                    result = review(log)
                except ValueError as exc:
                    self.assertIn("Unmatched reload", str(exc))
                else:
                    self.assertFalse(result["passed"])
                    self.assertIn("incomplete", result["counts"])

    def test_reload_hold_declarations_must_be_disjoint_and_inside_the_action(self):
        for holds in ([[-0.2, 4]], [[1, 4], [3, 5]], [[1, 14]], [[3, 3]], [[0, 0.001]], [], [[0, float("nan")]]):
            plan = copy.deepcopy(PLAN)
            plan["tactical"]["holds"] = holds
            with self.assertRaises(ValueError):
                review(self.log, plan=plan)

    def test_two_samples_alone_do_not_pass(self):
        plan = copy.deepcopy(PLAN)
        plan["tactical"]["holds"] = [[2, 3]]
        result = review(self.log, plan=plan)
        self.assertFalse(result["passed"])
        self.assertEqual(result["attempts"][0]["holds"][0]["samples"], 2)


if __name__ == "__main__":
    unittest.main()
