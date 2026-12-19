import unittest

from objective_play import measure


class ObservationTests(unittest.TestCase):
    def test_orders_do_not_imply_a_nearby_escort(self):
        rows = [("mp_x|ctf|" + line).split("|") for line in (
            "0|init|ready", "200|state|flag_allies|carried|1", "3500|state|flag_allies|dropped",
            "3900|state|flag_allies|carried|2", "5100|end|6")]
        log = [
            (1000, 2, "support", "ctf", "escort", "-", "0,0,0", "axis"),
            (1100, 1, "snapshot", "none", "runner", "alive=1", "0,0,0", "axis"),
            (1200, 3, "snapshot", "none", "runner", "alive=1", "0,0,0", "allies"),
            (1300, 2, "snapshot", "none", "runner", "alive=1", "15,0,192", "axis"),
            (3050, 1, "snapshot", "none", "runner", "alive=1", "400,0,0", "axis"),
            (3100, 2, "snapshot", "none", "runner", "alive=1", "600,0,0", "axis"),
            (4400, 1, "lifecycle", "death", "unknown", "-", "400,0,0", "axis"),
            (4500, 2, "snapshot", "none", "runner", "alive=1", "600,0,0", "axis")]
        result = measure(rows, log)
        self.assertEqual((result["trips"], result["moved_trips"]), (2, 1))
        self.assertEqual((result["carrier_samples"], result["nearby_samples"]), (3, 1))
        self.assertEqual(result["assigned_trips"], 1)
        self.assertFalse(result["match_delivery"])

    def test_measure_control_from_ownership_not_score(self):
        rows = [("mp_x|gtnw|" + line).split("|") for line in (
            "0|init|ready", "700|state|zone|none", "1800|state|zone|axis",
            "2800|state|zone|none", "3200|state|zone|allies", "5200|end|6")]
        result = measure(rows, [])
        self.assertEqual(result["control_ms"], 3000)
        self.assertEqual(result["control_changes"], 2)
        with self.assertRaises(ValueError):
            measure([*rows, "mp_x|gtnw|300|scenario|start".split("|")], [])
