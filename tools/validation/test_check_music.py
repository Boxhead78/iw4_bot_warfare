"""Exercise the audit reader without any original audio or map data."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_music


def probe():
    rows = ["mp_fixture|war|0|init|ready"]
    for side in ("allies", "axis"):
        for signal in ("spawn", "victory", "defeat", "winning", "losing"):
            rows.append(f"mp_fixture|war|1000|music|{side}|faction|{signal}|local_{signal}_music|1")
    for signal in [
        *(f"suspense_{i}" for i in range(6)),
        "nuke_music",
        "ui_pulse_text_type",
        "ui_pulse_text_delete",
    ]:
        alias = f"mp_suspense_0{int(signal[-1]) + 1}" if signal.startswith("suspense_") else signal
        rows.append(f"mp_fixture|war|1000|music|shared|-|{signal}|{alias}|1")
    return [*rows, "mp_fixture|war|1000|music_end|0"]


class MusicLog(unittest.TestCase):
    def test_record_each_visit_independently(self):
        rows = check_music.check(probe() * 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0][1]), 19)
        self.assertEqual(rows[1][1]["axis", "victory"], ("faction", "local_victory_music"))

    def test_fail_incomplete_duplicate_or_cross_map_coverage(self):
        rows = probe()
        for bad in ([], rows[1:], rows[:-1], rows[:8] + rows[9:], rows[:5] + rows[4:], rows[:7] + rows):
            with self.subTest(count=len(bad)), self.assertRaises(ValueError):
                check_music.check(bad)
        for key in ("mp_fixture", "|war|"):
            wrong = rows.copy()
            wrong[4] = wrong[4].replace(key, key.replace("r", "x"))
            with self.assertRaises(ValueError):
                check_music.check(wrong)

    def test_missing_cue_or_false_positive_lookup(self):
        for i, old, new in (
            (1, "|1", "|0"),
            (-1, "|0", "|1"),
            (3, "|faction|", "|-|"),
            (7, "|local_victory_music|", "|-|"),
            (2, "local_victory_music", "local_defeat_music"),
            (3, "local_defeat_music", "other_defeat_music"),
            (11, "mp_suspense_01", "mp_suspense_02"),
        ):
            rows = probe()
            before, after = rows[i].rsplit(old, 1)
            rows[i] = before + new + after
            with self.subTest(record=i), self.assertRaises(ValueError):
                check_music.check(rows)
