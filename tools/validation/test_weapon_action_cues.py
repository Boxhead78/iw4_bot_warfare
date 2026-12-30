"""Synthetic owner traces only. Keep gameplay data in the isolated lab."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validation import weapon_action_cues as cues

NAME = "synthetic_mp"


def frame(stamp, state, sequence, remain):
    return f"BWTRACE {stamp} 0 0 {NAME} {state} {sequence} {remain} 1 1 1 1 0 0 0 0 0"


def sound(stamp, key="bw_insert", voice=27, bus=17, pause=0, gain=0.25):
    return f"BWCUE78 {stamp} 3 {voice} {key} {bus} {pause} 0 125 {gain} 1 0 1"


def setup(aborted=False):
    fields = ["-"] * 27
    fields[19] = "bw_insert"
    fields[23] = "bw_lower"
    lines = [
        f"BWBIND {NAME} 9=reload 13=up 20=down",
        f"BWLOOK {NAME} | pull=bw_pull seat=bw_insert",
        f"BWFIELD {NAME} " + " ".join(fields),
        "BWCLIP reload 20 pull=0.10 viewmodel_small=0.25 seat=0.70 end=1",
        "BWCLIP up 20 end=1",
        "BWCLIP down 20 end=1",
        sound(150, "bw_pull", 7),
        sound(175, "bw_pull", 7),
        "BWSTOP78 210 3 7",
    ]
    lines.extend(frame(t, 8, 525, 600 - t) for t in range(100, 300 if aborted else 600, 50))
    if aborted:
        lines.extend(frame(t, 4, 19, 400 - t) for t in (300, 350))
        lines.append(sound(300, "bw_lower", 18))
        lines.extend(frame(t, 1, 11, 600 - t) for t in range(400, 600, 50))
    lines.append(frame(600, 0, 0, 0))
    return lines


class WeaponActionCues(unittest.TestCase):
    def assert_problem(self, rows, message):
        result = cues.audit(rows, [NAME])
        self.assertFalse(result["passed"])
        self.assertTrue(any(message in issue for row in result["actions"] for issue in row["issues"]), result)

    def test_exact_and_repeated_sampling(self):
        data = setup() + [sound(450), sound(480), sound(480, "weap_raise", 39, 3)]
        result = cues.audit(data, [NAME])
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["actions"][0]["matched"]), 2)

    def test_stopped_voice_identity_can_be_reused(self):
        result = cues.audit(setup() + [sound(440, voice=7)], [NAME])
        self.assertTrue(result["passed"])
        self.assertEqual(result["actions"][0]["matched"][-1]["delta"], -10)

    def test_wrong_late_and_duplicate_with_and_without_redraw(self):
        for aborted, stamp in ((False, 450), (True, 400)):
            cases = {
                "unexpected": [sound(stamp, "bw_wrong")],
                "late": [sound(stamp + 100)],
                "early": [sound(350)],
                "duplicate": [sound(stamp), sound(stamp, voice=73)],
                "missing": [sound(stamp, bus=21)],
                "inactive": [sound(stamp, pause=1)],
            }
            if aborted:
                # The start belongs to the stow, not to the subsequent draw.
                cases["missing"] = [sound(350), sound(stamp, bus=21)]
                del cases["early"]
            for problem, extra in cases.items():
                with self.subTest(aborted=aborted, problem=problem):
                    self.assert_problem(setup(aborted) + extra, problem)

    def test_cancellation_and_same_alias_on_redraw(self):
        result = cues.audit(setup(True) + [sound(400)], [NAME])
        self.assertTrue(result["passed"])
        self.assertEqual(result["actions"][0]["cancelled"], [(450, "bw_insert")])
        self.assertEqual(result["actions"][2]["matched"][0]["time"], 400)

    def test_cancelled_marker_cannot_arrive_during_redraw(self):
        self.assert_problem(setup(True) + [sound(400), sound(450, voice=62)], "after cancellation")

    def test_old_marker_alone_cannot_validate_a_close_redraw(self):
        self.assert_problem(setup(True) + [sound(450)], "ambiguous redraw")

    def test_unexpected_return_to_idle_cannot_hide_a_lost_insert(self):
        self.assert_problem(setup()[:-7] + [frame(300, 0, 0, 0)], "premature return")

    def test_missing_weapon_reference_is_explicit(self):
        data = [s for s in setup() if not s.startswith("BWFIELD ")]
        with self.assertRaisesRegex(ValueError, "Incomplete active"):
            cues.audit(data, [NAME])

    def test_unrelated_world_sound_cannot_supply_a_missing_local_cue(self):
        self.assert_problem(setup() + [sound(450, "weap_raise", 77, 3)], "missing")

    def test_duplicate_after_release_even_with_recycled_voice(self):
        self.assert_problem(setup(True) + [sound(400), "BWSTOP78 430 3 27", sound(450)], "duplicate")

    def test_inaudible_start(self):
        for gain in (0, -0.5, "nan", "inf"):
            with self.subTest(gain=gain):
                self.assert_problem(setup() + [sound(450, gain=gain)], "inactive")

    def test_incomplete_capture_is_not_a_pass(self):
        self.assert_problem(setup()[:-4] + [sound(450)], "incomplete action")
        self.assertFalse(cues.audit([], [NAME])["passed"])

    def test_stale_catalogue_and_ambiguous_marker(self):
        bad = [
            [f"BWBIND {NAME} 9=other"],
            ["BWCLIP reload 20 pull=0.1 end=1"],
            ["BWCLIP new 10 missing=nan"],
            ["BWTRACE 3"],
            [frame(25, 0, 0, 0)],
            [sound(450), sound(465, "bw_wrong")],
        ]
        for extra in bad:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                cues.audit(setup() + extra, [NAME])

    def test_marker_and_direct_field_do_not_play_twice(self):
        data = [s.replace("BWCLIP up 20 end=1", "BWCLIP up 20 seat=0 end=1") for s in setup(True)]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            cues.audit(data, [NAME])

    def test_quick_draw_uses_its_own_animation_and_the_live_countdown(self):
        data = [s.replace("13=up", "13=up 19=quick") for s in setup(True)]
        data = [s.replace("bw_insert ", "- ") if s.startswith("BWFIELD ") else s for s in data]
        data = [s for s in data if not s.startswith("BWTRACE ") or int(s.split()[1]) < 400]
        data += ["BWCLIP quick 29 pull=0 seat=0.965517 end=1", sound(400, "bw_pull", 58)]
        data += [frame(t, 1, 532, r) for t, r in ((400, 205), (460, 145), (520, 85), (580, 73), (644, 4))]
        data += [frame(660, 0, 0, 0)]
        result = cues.audit(data + [sound(644)], [NAME], require=["quick draw"])
        self.assertTrue(result["passed"], result)
        self.assertFalse(cues.audit(data + [sound(660)], [NAME])["passed"])
        self.assertFalse(cues.audit(data + [sound(644)], [NAME], require=["draw"])["passed"])
        self.assertFalse(cues.audit(data + [sound(644), sound(400, "bw_fallback", 77)], [NAME])["passed"])

    def test_unrelated_fallback_cannot_mask_a_competing_marker(self):
        data = [s.replace("BWCLIP up 20 end=1", "BWCLIP up 20 pull=0 end=1") for s in setup(True)]
        with self.assertRaisesRegex(ValueError, "Competing owner lift"):
            cues.audit(data + [sound(400), sound(400, "bw_pull", 71)], [NAME])

    def test_both_stow_actions_need_a_local_sound(self):
        for state, seq, slot, kind in ((3, 10, 16, "stow"), (4, 19, 20, "quick stow")):
            with self.subTest(kind=kind):
                data = [
                    s.replace("20=down", f"{slot}=down").replace(" 4 19 ", f" {state} {seq} ")
                    for s in setup(True)
                ] + [sound(400)]
                result = cues.audit(data, [NAME], require=[kind, "reload"])
                self.assertTrue(result["passed"])
                self.assertEqual(result["actions"][1]["action"], kind)
                data = [s.replace("bw_lower", "-") for s in data if not s.startswith("BWCUE78 300")]
                self.assert_problem(data, "no owner cue")
                data = [s.replace("down 20 end=1", "down 20 pull=0.1 end=1") for s in data]
                self.assertTrue(cues.audit(data + [sound(310, "bw_pull", 18)], [NAME])["passed"])

    def test_quick_stow_cannot_stand_in_for_normal_stow(self):
        result = cues.audit(setup(True) + [sound(400)], [NAME], require=["stow"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["unobserved"], [(NAME, "stow")])
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            cues.audit([], [NAME], require=["unknown"])

    def test_exit_and_cancellation_window_need_evidence(self):
        self.assert_problem(setup()[:-1] + [sound(450)], "incomplete action at trace end")
        self.assert_problem(setup(True)[:-1] + [sound(400)], "unobserved cancellation window")

    def test_unresolved_marker(self):
        data = [s.replace("seat=0.70", "lost=0.70") for s in setup()]
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            cues.audit(data, [NAME])


if __name__ == "__main__":
    unittest.main()
