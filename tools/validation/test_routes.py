"""Offline checks for navigation reports and spawn surveys."""
from pathlib import Path
import tempfile
import unittest

from placement import Survey, layout, parse_entities, project, read_sight, starts
from routes import Network
from steps import segments, read_steps
from hazards import anchored_component, read_contacts, scan_points
from refine import collect, suggest, write_candidate
from route_proof import check_target, orders, edge_rows
from traversal import edge_orders


class PlacementTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_arrival_requires_the_real_order_and_a_measured_position(self):
        path = self.root / "example.csv"
        path.write_text("2\n0 0 0,1,stand,,,\n130 0 0,0,stand,,,\n", encoding="ascii")
        net = Network(path)
        limits, counts = orders("wp0 0 0 0 45;wp0 0 0 0 45;")
        self.assertEqual(counts["wp0"], 2)
        row = "mp_lab|war|36000|walk|wp0|reached|0|45|312|340|1570|(300,0,0)|(45,0,0)|(0,0,0)".split("|")
        self.assertEqual(check_target(row, net.nodes, limits), (0, 45))
        with self.assertRaises(ValueError):
            check_target(row[:-1] + ["(70,0,0)"], net.nodes, limits)
        row[12] = "(51,0,0)"
        with self.assertRaises(ValueError):
            check_target(row, net.nodes, limits)
        with self.assertRaises(ValueError):
            orders("wp0 0 0 0 45;wp0 0 0 0 52;")
        with self.assertRaises(ValueError):
            orders("wp1 130 0 0 80;")

    def test_approaching_an_edge_does_not_prove_a_full_crossing(self):
        path = self.root / "example.csv"
        path.write_text("2\n0 0 0,1,stand,,,\n130 0 0,0,stand,,,\n", encoding="ascii")
        net = Network(path)
        row = "mp_lab|war|15000|link|3|0|1|ok|650|(0,0,0)|(130,0,0)".split("|")
        missed = row[:7] + ["timeout"] + row[8:]
        tests = [row, row[:9] + ["(71,0,0)", row[10]], row[:-1] + ["(70,0,0)"], missed]
        self.assertEqual(list(edge_rows(tests, net.nodes)), [((0, 1), True), ((0, 1), False)])

    def test_short_edges_require_progress_in_the_correct_direction(self):
        path = self.root / "example.csv"
        path.write_text("3\n0 0 0,1,stand,,,\n30 0 0,2,stand,,,\n60 0 0,0,stand,,,\n", encoding="ascii")
        net = Network(path)
        row = "mp_lab|war|15000|link|3|0|1|ok|400|(4,0,0)|(25,0,0)".split("|")
        tests = [row, row[:8] + ["0"] + row[9:], row[:9] + ["(18,0,0)", row[10]],
                 row[:-1] + ["(12,0,0)"]]
        self.assertEqual(list(edge_rows(tests, net.nodes)), [((0, 1), True)])
        self.assertEqual(list(edge_orders(net, [(0, 1)])), [("edge_0_1", 0, 0, 0, 32)])
        with self.assertRaises(ValueError):
            list(edge_orders(net, [(1, 0)]))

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

    def test_jumps_are_directional_and_require_a_matching_landing(self):
        source = self.root / "ridge.csv"
        body = ("3\n0 0 0,1 2,stand,,,jump:110:30:-18:100\n"
                "110.1 30 -18,0 2,stand,,,\n0 65 0,0 1,stand,,,\n")
        source.write_text(body, encoding="ascii")
        net = Network(source)
        self.assertEqual(net.nodes[0].jump_link(net.nodes, (1, 2)), 1)
        self.assertIsNone(net.nodes[1].jump)
        self.assertEqual(net.summary()["jumps"], 1)
        dest = self.root / "alternate.csv"
        write_candidate(source, dest, {}, avoid=[(0, 1)])
        self.assertEqual(Network(dest).summary()["jumps"], 0)
        source.write_text(body.replace("110.1", "99"), encoding="ascii")
        self.assertEqual(Network(source).errors["missing_landing"], 1)
        source.write_text(body.replace(":100", ":250"), encoding="ascii")
        with self.assertRaises(ValueError):
            Network(source)

    def test_slope_and_player_step_are_independent(self):
        source = self.root / "sample.csv"
        source.write_text("2\n0 0 0,1,stand,,,\n30 0 10,0,stand,,,\n", encoding="ascii")
        survey = self.root / "steps.txt"
        survey.write_text("mp_test steps\n0 2 0 0 100 19 2 56 0 0 99\ndone\n", encoding="ascii")
        edges = segments(Network(source))
        self.assertEqual(len(edges), 1)
        edge = read_steps(survey, "mp_test", edges)[0, 1]
        self.assertEqual(edge.max_rise(), 24)
        self.assertEqual(edge.max_rise(True), 14)
        self.assertAlmostEqual(edge.slide_distance(30), 10)
        with self.assertRaises(ValueError):
            read_steps(survey, "mp_other", edges)

    def test_hurt_volumes_are_checked_along_the_path(self):
        source = self.root / "sample.csv"
        source.write_text("4\n0 0 0,1 2,stand,,,\n128 0 0,0 2,stand,,,\n"
                          "64 120 0,0 1 3,stand,,,\n64 240 0,2,stand,,,\n", encoding="ascii")
        dest = self.root / "safe.csv"
        probes = scan_points(Network(source))
        self.assertIn((0, 0, 65), probes)
        self.assertIn((51, 0, 4), probes)
        contacts = self.root / "triggers.txt"
        contacts.write_text("mp_test hazard\n0 8 0\n1 8 1\ndone\n", encoding="ascii")
        self.assertEqual(read_contacts(contacts, "mp_test", probes[:2]), [probes[1]])
        with self.assertRaises(ValueError):
            read_contacts(contacts, "mp_test", probes)
        def hazard(p):
            return (p[1] == 0 and 30 < p[0] < 94) or p[1] >= 175

        anchors = [(0, 0, 0), (128, 0, 0)]
        mapping = anchored_component(source, dest, hazard, anchors)
        self.assertEqual(len(mapping), 3)
        self.assertEqual(Network(dest).nodes[0].links, (2,))
        self.assertEqual(len(Network(source).nodes), 4)
        with self.assertRaises(ValueError):
            anchored_component(source, source, hazard, anchors)

    def test_only_directed_repeated_failures_are_bypassed(self):
        source = self.root / "source.csv"
        source.write_text("4\n0 0 0,1 2,stand,,,\n128 0 0,0 2,stand,,,\n"
                          "64 120 0,0 1 3,stand,,,\n64 240 0,2,stand,,,\n", encoding="ascii")
        dest = self.root / "revised.csv"
        net = Network(source)
        failed = "mp_test|war|101|link|3|0|1|no_progress|4200|(0, 0, 0)|(1, 0, 0)".split("|")
        outside = "mp_test|war|151|link|4|0|2|no_progress|4100|(85, 0, 0)|(80, 0, 0)".split("|")
        reverse = "mp_test|war|259|link|2|1|0|ok|800|(128, 0, 0)|(10, 0, 0)".split("|")
        good, bad, slow, entry = collect(net, [failed, failed, outside, reverse])
        self.assertEqual((bad[0, 1], good[1, 0], entry[2]), (2, 1, 1))
        revised, pending = write_candidate(source, dest, suggest(net, good, bad, slow), avoid=[(2, 3)])
        self.assertEqual(set(revised), {(0, 1)})
        self.assertEqual(pending, {(2, 3): "unsafe"})
        self.assertEqual(Network(dest).connected(), (4, 4))
        self.assertEqual(Network(dest).nodes[0].links, (2,))
        self.assertIn(0, Network(dest).nodes[1].links)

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
