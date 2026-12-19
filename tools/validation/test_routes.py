"""Offline checks for navigation reports and spawn surveys."""
from pathlib import Path
import tempfile
import unittest

from placement import Survey, layout, parse_entities, project, read_sight, starts
from routes import Network


class PlacementTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_graph_is_directed_and_targets_survive_legacy_rows(self):
        path = self.root / "example.csv"
        path.write_text("3\n0 0 0,1,stand,,,\n30 0 0,0 2,stand,,,\n"
                        "50 0 0,,javelin,900 100 0,,\n", encoding="ascii")
        net = Network(path)
        self.assertEqual(net.connected(), (3, 2))
        self.assertEqual(net.nodes[2].target, (900, 100, 0))
        self.assertEqual(net.summary()["issues"], 0)

    def test_broken_graph_is_not_silently_truncated(self):
        path = self.root / "bad.csv"
        for text in ("2\n0 1 2,1,stand,,,\n", "1\n0 1 2,1,stand,,,\n",
                     "1\n0 1 nan,0,stand,,,\n"):
            path.write_text(text, encoding="ascii")
            with self.assertRaises(ValueError):
                Network(path)

    def test_side_and_mode_selection(self):
        groups = {"mp_sd_spawn_attacker": [(1, 2, 3)], "mp_dd_spawn_attacker_start": [(0, 0, 0)],
                  "mp_tdm_spawn_axis_start": [(4, 5, 6)], "mp_cha_spawn_axis_start": [(2, 3, 4)]}
        self.assertEqual(starts(groups, "dd", "allies", "mp_example"), [(0, 0, 0)])
        self.assertEqual(starts(groups, "sd", "allies", "mp_example"), [(1, 2, 3)])
        self.assertEqual(starts(groups, "war", "axis", "mp_shipment_long"), [(2, 3, 4)])
        self.assertEqual(starts(groups, "arena", "axis", "mp_shipment_long"), [(4, 5, 6)])

    def test_measurement_counts_and_sight_height(self):
        raw = '{"classname" "mp_tdm_spawn_allies_start"\n"origin" "1 2 3"}\n'
        raw += '{"classname" "mp_tdm_spawn_axis_start"\n"origin" "4 5 6"}'
        obj = Survey("mp_sample", *layout(parse_entities(raw)))
        self.assertEqual(obj.inputs()[1], [(1, 2, 3, 4, 5, 6)])
        path = self.root / "sample.txt"
        path.write_text("mp_sample placement\n0 0 1 4 5 2 9\n1 0 1 6 4 3 19\n2 0\ndone\n")
        floor, _ = obj.measure(path)
        self.assertEqual(project((1, 2, 3), floor), (1, 2, 0))
        path.write_text("mp_sample sight\n0 0 1\ndone\n")
        key = (1, 2, 0, 4, 5, 0)
        self.assertEqual(read_sight(obj.name, path, [key])[key], 2)
        with self.assertRaises(ValueError):
            read_sight(obj.name, path, [])


if __name__ == "__main__":
    unittest.main()
