"""Exercise fail-closed lab guards with no input, game or real surface."""

import os
import unittest
from unittest.mock import Mock, call, patch

import isolated_desktop as lab


class PrivateDesktopTests(unittest.TestCase):
    def test_explicit_child_only(self):
        with (
            patch.dict(os.environ, {lab.ENVIRONMENT: "recursive"}),
            self.assertRaises(RuntimeError),
            lab.isolated_desktop(),
        ):
            self.fail("Nested launcher allowed")
        self.assertEqual(lab.RIGHTS & lab.WINSTA_WRITEATTRIBUTES, 0)

    def test_actual_rights_and_identity_required(self):
        expected = "Service-test"
        with (
            patch.object(lab, "query", return_value=(expected, False)),
            patch.object(lab, "granted", return_value=lab.RIGHTS),
        ):
            lab.verify_station(None, 1, expected)
        for actual, visible, mask in (
            ("other", False, lab.RIGHTS),
            (expected, True, lab.RIGHTS),
            (expected, False, lab.RIGHTS | lab.WINSTA_WRITEATTRIBUTES),
            (expected, False, 0xF037F),
            (expected, False, 0),
        ):
            with (
                self.subTest(actual=actual, visible=visible, mask=mask),
                patch.object(lab, "query", return_value=(actual, visible)),
                patch.object(lab, "granted", return_value=mask),
                self.assertRaises(RuntimeError),
            ):
                lab.verify_station(None, 1, expected)

    def test_reject_interactive_station_before_open(self):
        current = Mock(return_value=4)
        with (
            patch.object(lab, "api", return_value=current) as api,
            patch.object(lab, "query", return_value=("WinSta0", True)),
            self.assertRaises(RuntimeError),
        ):
            lab.narrow_access(None, "WinSta0")
        self.assertEqual(api.call_count, 1)

    def test_check_virtual_screen_with_negative_origin(self):
        def read(rect):
            r = rect._obj
            r.left, r.top, r.right, r.bottom = -1600, -30, 3440, 1440
            return 1

        metric = {76: -1600, 77: -30, 78: 5040, 79: 1470}
        with patch.object(lab, "bounds_api", return_value=(metric.get, read)):
            self.assertEqual(lab.free_bounds(), (-1600, -30, 3440, 1440))
            metric[78] = 6000
            self.assertEqual(lab.free_bounds(), (-1600, -30, 3440, 1440))
            metric[78] = 2000
            with self.assertRaisesRegex(RuntimeError, "Invalid desktop"):
                lab.free_bounds()

    def test_existing_primary_monitor_bounds_are_a_valid_baseline(self):
        observations = iter([(0, 0, 3440, 1440)] * 4 + [(0, 0, 800, 600)])

        def read(rect):
            r = rect._obj
            r.left, r.top, r.right, r.bottom = next(observations)
            return 1

        metrics = {76: 0, 77: 0, 78: 6000, 79: 1440}
        with patch.object(lab, "bounds_api", return_value=(metrics.get, read)):
            guard = lab.BoundsCheck()
            self.assertEqual(guard.initial, (0, 0, 3440, 1440))
            self.assertFalse(guard.wait(Mock(return_value=258), 75))
            self.assertEqual(guard.samples, 4)
            with self.assertRaisesRegex(RuntimeError, "observed .*800, 600"):
                guard.check()

    def test_invalid_or_empty_bounds_never_become_a_baseline(self):
        metrics = {76: 0, 77: 0, 78: 6000, 79: 1440}
        for bounds in ((0, 0, 6001, 1440), (-1, 0, 1, 1), (12, 4, 12, 15), (10, 50, 20, 1)):
            def read(rect):
                r = rect._obj
                r.left, r.top, r.right, r.bottom = bounds
                return 1

            with (
                self.subTest(bounds=bounds),
                patch.object(lab, "bounds_api", return_value=(metrics.get, read)),
                self.assertRaisesRegex(RuntimeError, "Invalid desktop"),
            ):
                lab.BoundsCheck()

    def test_only_the_failed_rectangle_is_reported_with_utc_time(self):
        observations = iter([(0, 0, 3440, 1440), (0, 0, 800, 600), (0, 0, 3440, 1440)])

        def read(rect):
            r = rect._obj
            r.left, r.top, r.right, r.bottom = next(observations)
            return 1

        metrics = {76: 0, 77: 0, 78: 3440, 79: 1440}
        with patch.object(lab, "bounds_api", return_value=(metrics.get, read)):
            guard = lab.BoundsCheck()
            wait = Mock(return_value=258)
            with self.assertRaises(RuntimeError) as failure:
                guard.wait(wait, 1000)
            wait.assert_called_once_with(25)
            self.assertEqual(guard.samples, 1)
            self.assertEqual(lab.free_bounds(), guard.initial)
        message = str(failure.exception)
        self.assertIn("expected bounds (0, 0, 3440, 1440), observed (0, 0, 800, 600)", message)
        self.assertRegex(message, r"T\d\d:\d\d:\d\d\.\d{3}\+00:00")

    def test_full_display_transitions_are_recorded_in_both_directions(self):
        span = (-2048, 0, 3440, 1440)
        primary = (0, 0, 3440, 1440)
        metrics = {0: 3440, 1: 1440, 76: -2048, 77: 0, 78: 5488, 79: 1440}
        for start, alternate in ((span, primary), (primary, span)):
            for bad in ((0, 0, 800, 600), (1, 0, 3440, 1440), (-100, 0, 3340, 1440)):
                with (
                    self.subTest(start=start, change=bad),
                    patch.object(lab, "bounds_api", return_value=(metrics.get, None)),
                    patch.object(lab, "free_bounds", side_effect=[start, alternate, alternate, start, bad]),
                    patch("builtins.print") as log,
                ):
                    audit = lab.BoundsCheck()
                    self.assertFalse(audit.wait(Mock(return_value=258), 75))
                    self.assertEqual((audit.initial, audit.last), (start, start))
                    self.assertEqual((audit.samples, audit.transitions, log.call_count), (4, 2, 2))
                    with self.assertRaises(RuntimeError):
                        audit.check()

    def test_wait_stops_on_first_change_including_child_exit(self):
        for result in (258, 0):
            with (
                self.subTest(result=result),
                patch.object(lab, "complete_displays", return_value={(0, 0, 3440, 1440)}),
                patch.object(
                    lab, "free_bounds", side_effect=[(0, 0, 3440, 1440), (0, 0, 3440, 1440), (0, 0, 800, 600)]
                ),
            ):
                wait = Mock(side_effect=[258, result])
                with self.assertRaises(RuntimeError):
                    lab.BoundsCheck().wait(wait, 500)
                self.assertEqual(wait.call_args_list, [call(25), call(25)])

    def test_wait_exit_timeout_and_failure(self):
        with patch.object(lab, "free_bounds", return_value=(0, 0, 3440, 1440)):
            wait = Mock(side_effect=[258, 258, 0, 0xFFFFFFFF])
            guard = lab.BoundsCheck()
            self.assertFalse(guard.wait(wait, 38))
            self.assertTrue(guard.wait(wait, 50))
            with self.assertRaises(RuntimeError):
                guard.wait(wait, 50)
            self.assertEqual(wait.call_args_list, [call(25), call(13), call(25), call(25)])
            self.assertEqual(guard.samples, 5)


if __name__ == "__main__":
    unittest.main()
