"""A successful rotation alone cannot prove the correct model or hit volume."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import field_survey as survey


class FieldSurvey(unittest.TestCase):
    sample = ("QA 2550 free mp_rust 0 1 1 192\n"
              "QA 2650 map mp_rust head (16.0717, 0.0007, 34.4555)\n"
              "QA 2650 target mp_rust 1\n")
    item = dict(map="mp_rust", mode="war", replies=14, max_bots=4)

    def test_complete_row(self):
        row, = survey.samples(self.sample, [self.item])
        self.assertEqual(row["waypoints"], 192)
        self.assertEqual(row["hit_body"], 1)
        self.assertEqual(row["head_z"], "34.4555")

    def test_failures_are_detected(self):
        for old, new in ((" 0 1", " 50 1"), (" 0 1", " 0 0"), ("1 192", "0 192"),
                         ("16.0717", "0.001"), ("target mp_rust 1", "target mp_rust 0"),
                         ("map mp_rust", "map mp_terminal")):
            with self.subTest(field=old), self.assertRaises(ValueError):
                survey.samples(self.sample.replace(old, new), [self.item])
        for option in (dict(mode="dm"), dict(replies=0), dict(max_bots=0), dict(map="mp_other")):
            with self.subTest(setting=option), self.assertRaises(ValueError):
                survey.samples(self.sample, [dict(self.item, **option)])
        with self.assertRaises(ValueError):
            survey.samples(self.sample, [self.item, self.item])
