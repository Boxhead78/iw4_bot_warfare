"""Incomplete evidence and negative controls for isolated reload series."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validation import reload_series as series

GUN = "m4_fmj_none_bwm4commando_mp"
INFO = series.arsenal_profiles.PROFILES["m4commando"]
FIT = series.FITS["m4commando"]


def record(cap, empty=False):
    first = 1 if empty else cap - 9
    final = cap if empty else cap * 2 - 9
    return [
        f"QA 100 readySlot 0 (1, 2, 3) {GUN} {first}",
        f"QA 100 count {GUN} {first} {cap * 2}",
        *([f"QA 180 count {GUN} 0 {cap * 2}"] if empty else []),
        f"QA 1750 count {GUN} {cap} {final}",
        f"QA 3200 reloadend 0 {GUN} {cap} {final}",
    ]


def sample(action, status="contact"):
    return {"weapon": GUN, "action": action, "status": status, "peak": 0.55, "samples": 31}


class ReloadSeries(unittest.TestCase):
    def test_capacity_conservation_and_carry_phase(self):
        for cap in (30, 45):
            for empty in (False, True):
                (trial,) = series.trials(record(cap, empty))
                duration = INFO.empty if empty else INFO.reload
                pose = (150, GUN, 8, duration, {})
                with patch.object(series.contact, "inspect", return_value={"status": "contact"}) as check:
                    result = series.classify(trial, [pose], INFO, FIT, cap, None)
                    self.assertEqual(result["status"], "contact")
                    self.assertEqual(check.call_args.args[2:4], tuple(t + 150 for t in FIT.carry[empty]))
                    self.assertEqual(check.call_args.kwargs["finish"], 150 + duration)
                    self.assertEqual(result["refill_ms"], 1600)

    def test_insufficient_or_excessive_reserve_is_a_failure(self):
        for delta in (-30, 1):
            (trial,) = series.trials(record(30))
            trial.final = (30, 51 + delta)
            trial.counts[-1] = (1750, *trial.final)
            self.assertEqual(series.classify(trial, [], INFO, FIT, 30, None)["status"], "ammunition")

    def test_early_or_late_credit_and_wrong_initial_count(self):
        for stamp in (120, 1150, 2211, 3190):
            (trial,) = series.trials(record(30))
            trial.counts[-1] = (stamp, 30, 51)
            pose = (150, GUN, 8, INFO.reload, {})
            result = series.classify(trial, [pose], INFO, FIT, 30, None)
            self.assertEqual(result["status"], "timing")
        (trial,) = series.trials(record(30))
        trial.loaded = 1
        self.assertEqual(series.classify(trial, [], INFO, FIT, 30, None)["status"], "ammunition")

    def test_reversed_clock_refused(self):
        lines = record(30, True)
        lines[3] = lines[3].replace("1750", "140")
        with self.assertRaisesRegex(ValueError, "backwards"):
            list(series.trials(lines))

    def test_no_end_or_view_pose(self):
        for lines in (record(30), record(30)[:-1]):
            (trial,) = series.trials(lines)
            self.assertEqual(series.classify(trial, [], INFO, FIT, 30, None)["status"], "incomplete")

    def test_wrong_weapon_or_repeated_slot(self):
        for lines in (record(30) * 2, [record(30)[0], "QA 130 count pistol 12 30"]):
            with self.assertRaises(ValueError):
                list(series.trials(lines))

    def test_stream_does_not_borrow_pose_from_next_reload(self):
        (first,) = series.trials(record(30))
        second = series.Trial("1", 3400, GUN, [], 6500)
        rows = list(series.stream([first, second], iter([(91,), (3100,), (3300,), (4000,)])))
        self.assertEqual(rows, [(first, [(91,), (3100,)]), (second, [(4000,)])])
        with self.assertRaises(ValueError):
            list(series.stream([first, first], iter([])))

    def test_retry_covers_only_inconclusive_cases(self):
        accepted = [sample("partial"), sample("empty")]
        self.assertEqual(series.summarize({GUN}, accepted[:1])["status"], "incomplete")
        for prior in ("detached", "ammunition", "unknown"):
            result = series.summarize({GUN}, [sample("empty", prior), *accepted])
            self.assertEqual(result["status"], "failed")
        missing = sample("empty", "incomplete")
        result = series.summarize({GUN}, [missing, *accepted, *accepted])
        self.assertEqual((result["status"], result["samples"]), ("passed", 62))
        self.assertEqual(result["attempts"], {"contact": 4, "incomplete": 1})
        missing["lost"] = [10]
        self.assertEqual(series.summarize({GUN}, [missing, *accepted])["status"], "failed")

    def test_new_variant_and_wrong_profile(self):
        variants = series.combinations("m4commando")
        self.assertIn(GUN, variants)
        self.assertIn("m4_reflex_xmags_bwm4commando_mp", variants)
        complete = [sample("empty"), sample("partial")]
        self.assertEqual(series.summarize({GUN, "added"}, complete)["status"], "incomplete")
        with self.assertRaises(ValueError):
            series.summarize({"other"}, complete)


if __name__ == "__main__":
    unittest.main()
