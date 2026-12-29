"""Positive and negative controls for weighted live magazine diagnostics."""

import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import magazine_axes as axes
import magazine_contact as contact


def frame(t, *, distance=0, thumb=0, joint="tag_clip", hand="le", weight=True):
    # A 90 degree turn about Z. The local YZ face points along camera Y.
    # An unnormalised (0, 0, .6, .6) requires weight 2/.72.
    rows = [f"BWJOINT77 {t} 2048 1 {joint} 0 0 {distance} 0 0 0 .6 .6"]
    if weight:
        rows.append(f"BWAXIS92 {t} 2048 1 {joint} 2.777777778 0 1 0 -1 0 0 0 0 1")
    for k in contact.fingers(hand):
        y = 0.4 + thumb if k.startswith("j_thumb") else -0.5
        rows.append(f"BWJOINT77 {t} 2048 0 {k} 0 -1 {y} 1 0 0 0 1")
    rows.append(f"BWPLAY {t} 0 0 0 0 4096 12 rifle 8 {900 - t} 525 0 0")
    return "\n".join(rows) + "\n"


def review(lines, *, joint="tag_clip", hand="le", weighted=True):
    tri = np.array([[[0, 0, 0], [0, 4, 0], [0, 0, 4]]], dtype=float)
    path = Path("unused")
    with patch.object(Path, "open", side_effect=lambda *a, **k: io.StringIO(lines)):
        samples = contact.recording(path, joint, axes=weighted)
        return contact.inspect(samples, "rifle", 100, 200, tri, joint, hand, finish=900)


class WeightedContactTests(unittest.TestCase):
    def test_logged_weight_is_required_and_raw_checks_still_reject(self):
        lines = "".join(frame(t) for t in (100, 150, 200))
        checked = review(lines)
        self.assertEqual((checked["status"], checked["peak"]), ("contact", 0.5))
        self.assertEqual(review(lines, weighted=False)["status"], "incomplete")

    def test_weighted_run_never_falls_back_to_unweighted_rotation(self):
        clean = "".join(frame(t, weight=False) for t in (100, 150, 200))
        clean = clean.replace("0 0 .6 .6", "0 0 .70711 .70711")
        self.assertEqual(review(clean, weighted=False)["status"], "contact")
        self.assertEqual(review(clean)["status"], "incomplete")

    def test_detached_or_unopposed_magazine_fails_in_mid_motion(self):
        for row in (frame(150, distance=8), frame(150, thumb=2)):
            checked = review(frame(100) + row + frame(200))
            self.assertEqual((checked["status"], checked["lost"]), ("detached", [150]))

    def test_right_hand_and_another_joint(self):
        lines = "".join(frame(t, hand="ri", joint="j_clip_full") for t in (100, 150, 200))
        self.assertEqual(review(lines)["status"], "incomplete")
        self.assertEqual(review(lines, hand="ri", joint="j_clip_full")["status"], "contact")

    def test_weighted_diagnostics_are_matched_inside_one_pose_only(self):
        row = frame(150)
        axis = row.splitlines(True)[1]
        cases = [
            frame(150, weight=False),
            row.replace(axis, axis + axis),
            row.replace(axis, axis.replace("150", "100")),
            row.replace(axis, axis.replace("2048", "2049")),
            row.replace(axis, axis.replace("2048 1", "2048 2")),
            row.replace(axis, axis.replace("tag_clip", "tag_clip_02")),
            row.replace(axis, axis.replace("2.777777778", "2")),
            row.replace(axis, axis.replace("2.777777778", "nan")),
            row.replace(axis, axis.replace("0 1 0 -1", "0 -1 0 1")),
            row.replace(axis, axis.replace("0 1 0 -1", "0 1 -1")),
            row.replace("tag_clip 0 0 0", "tag_clip 1 0 0"),
            row.replace("2048 0 j_mid", "2049 0 j_mid"),
            row.replace("rifle 8", "pistol 8"),
            row.replace("rifle 8", "rifle 3"),
            row.replace("rifle 8 750", "rifle 8 550"),
        ]
        for middle in cases:
            with self.subTest(middle=middle):
                self.assertEqual(review(frame(100) + middle + frame(200))["status"], "incomplete")

    def test_rigid_input_rejects_small_shear_and_nonfinite_components(self):
        pose = contact.Joint(np.zeros(3), np.array([0, 0, 0, 1]))
        for delta in (0.00012, np.inf, np.nan, -2):
            matrix = np.eye(3)
            matrix[0, 0] += delta
            with self.assertRaises(ValueError):
                axes.checked_pose(pose, 2, matrix)

    def test_matches_raw_pose_at_unit_length_and_preserves_known_axes(self):
        rng = np.random.default_rng(202612)
        for _ in range(50):
            angle = rng.uniform(-np.pi, np.pi)
            s, c = np.sin(angle), np.cos(angle)
            rotation = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
            q = np.array([0, 0, np.sin(angle / 2), np.cos(angle / 2)])
            origin, points = rng.normal(size=3), rng.normal(size=(9, 3))
            camera = points @ rotation + origin
            normal = contact.Joint(origin, q)
            for scale in (0.87, 0.98, 1, 1.04):
                raw = contact.Joint(origin, (q * scale).round(5))
                actual = axes.checked_pose(raw, 2.0 / scale**2, rotation.round(9))
                np.testing.assert_allclose(actual.local(camera), normal.local(camera), atol=1e-8)


if __name__ == "__main__":
    unittest.main()
