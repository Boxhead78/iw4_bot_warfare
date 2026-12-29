"""Synthetic negative and positive controls for hand contact."""

import io
import json
import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import magazine_contact as contact


def model():
    data = bytearray()
    accessors = []
    views = []

    def put(values, ctype, shape):
        values = np.asarray(values, dtype={5126: "<f4", 5123: "<u2"}[ctype])
        i = len(views)
        views.append({"byteOffset": len(data), "byteLength": values.nbytes})
        accessors.append({"bufferView": i, "componentType": ctype, "type": shape, "count": len(values)})
        data.extend(values.tobytes())
        return i

    matrices = np.array([np.eye(4), np.eye(4)])
    matrices[:, 3, 0] = -5
    skin = {"joints": [0, 1], "inverseBindMatrices": put(matrices, 5126, "MAT4")}
    attributes = {
        "POSITION": put([[5, 0, 0], [5, 4, 0], [5, 0, 4]], 5126, "VEC3"),
        "JOINTS_0": put([[1, 0, 0, 0]] * 3, 5123, "VEC4"),
        "WEIGHTS_0": put([[1, 0, 0, 0]] * 3, 5126, "VEC4"),
    }
    face = {"attributes": attributes, "indices": put([0, 1, 2], 5123, "SCALAR")}
    doc = {
        "nodes": [{"name": "tag_clip", "children": [1]}, {"name": "tag_mag_standard"}],
        "skins": [skin],
        "meshes": [{"primitives": [face]}],
        "accessors": accessors,
        "bufferViews": views,
    }
    header = json.dumps(doc).encode()
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(data), len(header), b"JSON")
        + header
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


def frame(t, offset=0, thumb=0, hand="le", hidden=0, state=8, weapon="rifle", quat="0 0 0 1"):
    rows = [f"BWJOINT77 {t} 2048 1 tag_clip {hidden} {offset} 0 0 {quat}"]
    for k in contact.fingers(hand):
        x = 0.4 + thumb if k.startswith("j_thumb") else -0.5
        rows.append(f"BWJOINT77 {t} 2048 0 {k} 0 {x} 1 1 0 0 0 1")
    rows.append(f"BWPLAY {t} 0 0 0 0 4096 12 {weapon} {state} {900 - t} 525 0 0")
    return "\n".join(rows) + "\n"


def review(lines, hand="le", **timing):
    with patch.object(Path, "read_bytes", return_value=model()):
        tri = contact.mesh_triangles(Path("unused"), "tag_mag_standard", "tag_clip")
    with patch.object(Path, "open", return_value=io.StringIO(lines)):
        return contact.inspect(contact.trace(Path("unused")), "rifle", 100, 200, tri, hand=hand, **timing)


class ContactTests(unittest.TestCase):
    def test_face_projection_and_edge(self):
        tri = [[[0, 0, 0], [0, 4, 0], [0, 0, 4]]]
        points = [[0.5, 1, 1], [0, 3, 3], [0, -3, -4]]
        np.testing.assert_allclose(contact.nearest(points, tri), [0.5, np.sqrt(2), 5])
        np.testing.assert_allclose(contact.nearest([[0, 1, 1]], [[[0, 0, 0]] * 3]), [np.sqrt(2)])

    def test_live_rotation(self):
        frame = contact.Joint(np.array([1.0, 2.0, 3.0]), np.array([0, 0, 1, 1]) / np.sqrt(2))
        np.testing.assert_allclose(frame.local(np.array([[1.0, 3.0, 3.0]])), [[1, 0, 0]], atol=1e-8)

    def test_falling_old_box_is_outside_the_carry_window(self):
        result = review(frame(70, offset=15) + frame(100) + frame(150) + frame(200))
        self.assertEqual((result["status"], result["peak"]), ("contact", 0.5))

    def test_detached_in_the_middle_despite_perfect_timing(self):
        result = review(frame(100) + frame(150, offset=8) + frame(200))
        self.assertEqual((result["status"], result["lost"]), ("detached", [150]))

    def test_support_fingers_alone_do_not_count(self):
        result = review(frame(100) + frame(150, thumb=4) + frame(200))
        self.assertEqual(result["status"], "detached")

    def test_right_hand(self):
        data = "".join(frame(t, hand="ri") for t in (100, 150, 200))
        self.assertEqual(review(data)["status"], "incomplete")
        self.assertEqual(review(data, "ri")["status"], "contact")

    def test_invalid_or_incomplete_evidence_never_passes(self):
        for middle in (
            "",
            frame(150, state=0),
            frame(150, hidden=1),
            frame(150).replace("2048 1 tag_clip", "2049 1 tag_clip"),
            frame(150, weapon="pistol"),
            frame(150, quat="0 0 0 .98"),
            frame(150) + frame(150),
            frame(150).replace(" 750 525 ", " 900 525 "),
            frame(150).split("BWPLAY")[0] + frame(150),
        ):
            with self.subTest(sample=middle[-70:]):
                result = review(frame(100) + frame(120) + middle + frame(190) + frame(200))
                self.assertEqual(result["status"], "incomplete")

    def test_countdown_can_jump_under_an_even_frame_clock(self):
        data = frame(100) + frame(150).replace(" 750 525 ", " 721 525 ") + frame(200)
        result = review(data)
        self.assertEqual((result["status"], result["clock_jumps"]), ("incomplete", [150]))

    def test_stalled_clock_can_show_a_dropped_magazine_inside_a_carry_window(self):
        data = frame(100) + frame(150) + frame(200)
        self.assertEqual(review(data, finish=900)["status"], "contact")
        self.assertEqual(review(data, finish=840)["status"], "incomplete")
        with self.assertRaises(ValueError):
            review(data, finish=150)

    def test_missing_surface_never_means_zero_distance(self):
        with patch.object(Path, "read_bytes", return_value=model()), self.assertRaises(ValueError):
            contact.mesh_triangles(Path("unused"), "tag_xmags", "tag_clip")


if __name__ == "__main__":
    unittest.main()
