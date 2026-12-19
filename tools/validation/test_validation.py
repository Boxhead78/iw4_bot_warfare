"""Offline checks for private-package boundaries and the LAN evidence reader."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import port_adapters
import report
import run_matrix
import traversal


class PrivateTest(unittest.TestCase):
    def test_walk_orders_stay_in_bounds(self):
        rows = [("wp" + str(i), 301.25, 1870, -89, 49) for i in range(561)]
        groups = list(traversal.batches(rows))
        self.assertEqual([r for group in groups for r in group], rows)
        self.assertTrue(all(len(traversal.encode(group)) <= 5700 for group in groups))
        for invalid in ("wp0;bad", "", "two words"):
            with self.assertRaises(ValueError):
                traversal.encode([(invalid, 0, 0, 0, 32)])

    def test_arrivals_are_per_round(self):
        raw = ["init|ready", "scenario|arrival|axis|0|900", "scenario|arrival|allies|1|2500",
               "end", "scenario|arrival|allies|3|4400", "init|ready",
               "scenario|arrival|allies|3|900", "scenario|arrival|axis|2|2500"]
        rows = [("mp_x|arena|5|" + r).split("|") for r in raw]
        self.assertEqual(list(report.approach_times(rows)),
                         [([2500, 900], [1, 1], 1600), ([900, 2500], [1, 1], 1600)])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_play_package_has_no_probes(self):
        archive = self.root / "play.iwd"
        build.build(archive)
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()), set(build.SOURCES))
            self.assertFalse(any("observer" in n for n in z.namelist()))
            self.assertNotIn(b"bw_observer", z.read(build.MAIN))
            self.assertIn(b"self thread target();", z.read(build.INTERNAL))
            self.assertIn(b"self thread start_bot_threads();", z.read(build.SCRIPT))
        with self.assertRaises(ValueError):
            build.build(archive)

    def test_drill_cannot_be_used_as_clean_base(self):
        drill = self.root / "drill.iwd"
        build.build(drill, probes=("objectives", "scenario"))
        with zipfile.ZipFile(drill) as z:
            self.assertIn("scripts/mp/bw_scenario.gsc", z.namelist())
            self.assertNotIn(b"self thread target();", z.read(build.INTERNAL))
        with self.assertRaises(ValueError):
            build.build(self.root / "play.iwd", drill)

    def test_reject_live_and_config_injection(self):
        (self.root / "Start-Server.ps1").touch()
        with self.assertRaises(ValueError):
            run_matrix.check_lab(self.root)
        for key, value in [("sv_port", '"; quit'), ("bad name", "0"), ("a", "1\nmap mp_rust")]:
            with self.assertRaises(ValueError):
                run_matrix.write_config(self.root / "run.cfg", {key: value})
        self.assertFalse((self.root / "run.cfg").exists())

    def test_supplement_is_additive(self):
        def entity(name):
            return b'{\n"classname" "' + name + b'"\n"origin" "20 30 40"\n}\n'

        original = entity(b"worldspawn") + entity(b"mp_ctf_spawn_allies")
        for team in (b"allies", b"axis"):
            for suffix in (b"", b"_start"):
                original += entity(b"mp_sab_spawn_" + team + suffix)
        updated = port_adapters.supplement(original)
        self.assertTrue(updated.startswith(original))
        self.assertEqual(updated.count(b'"mp_ctf_spawn_allies"'), 1)
        self.assertEqual(updated.count(b'"mp_ctf_spawn_axis_start"'), 1)
        self.assertIsNone(port_adapters.supplement(updated))
        with self.assertRaises(ValueError):
            port_adapters.supplement(original, "mp_matmata_new")
        with self.assertRaises(ValueError):
            port_adapters.supplement(entity(b"worldspawn"))

    def test_sentinel_is_not_a_completed_requested_round(self):
        run = dict(map="mp_example", mode="sd", bots=6, status="rotated", sentinel="mp_rust",
                   speed=4, cpu_s=4.5, wall_s=21, peak_working_set=3000, peak_private=3500)
        (self.root / "run.json").write_text(json.dumps(run))
        (self.root / "audit.log").write_text("mp_example|war|0|init|ready\nmp_rust|war|1000|ready|0\n")
        row, _, _ = report.check_run(self.root)
        self.assertIn("init", row["issues"])
        self.assertIn("end", row["issues"])
        self.assertEqual(row["first_mode"], "war")
        self.assertEqual(row["rounds"], 0)

    def test_checked_layout_and_version_guard(self):
        source = b'{\n"classname" "worldspawn"\n}\n'
        for side in (b"allies", b"axis"):
            for family in (b"mp_sab_spawn_", b"mp_ctf_spawn_", b"mp_dom_spawn_", b"mp_tdm_spawn_"):
                for suffix in (b"", b"_start"):
                    source += b'{\n"classname" "' + family + side + suffix + b'"\n"origin" "20 30 40"\n}\n'
        with self.assertRaises(ValueError):
            port_adapters.supplement(source, "mp_waw_castle")
        key = "mp_sab_spawn_allies"
        plan = dict(copy={"mp_tdm_spawn_axis_start": "mp_dom_spawn_axis_start"},
                    groups=[dict(replace=[key], points=[[88, 52, 4, 120]])])
        updated = port_adapters.apply_layout(source, plan)
        self.assertIn(b'"origin" "88 52 4"', updated)
        self.assertEqual(updated.count(b'"mp_tdm_spawn_axis_start"'), 1)
        self.assertEqual(updated.count(b'"mp_sab_spawn_allies"'), 1)
        plan["skip"] = {"mp_ctf_spawn_axis": [2]}
        with self.assertRaises(ValueError):
            port_adapters.apply_layout(source, plan)

    def test_count_only_server_confirmed_activity(self):
        lines = []
        prefix = "BOTAI|v=1|t={}|map=mp_example|mode=war|id=1|name=anonymous|team=allies|"
        for t, action, state, details in [
            (100, "target", "changed", "old=2,new=3"),
            (250, "target", "changed", "old=3,new=2"),
            (420, "fire", "tap", "target=2,blind=0"),
            (520, "kill_confirmed", "disengage", "target=2"),
            (560, "kill", "MOD_HEAD_SHOT", "victim=2"),
            (630, "reward_ready", "nuke", "streak=25"),
        ]:
            lines.append(prefix.format(t) + f"kind=combat|action={action}|state={state}|detail={details}|pos=0,0,0")
        path = self.root / "ai.log"
        path.write_text("\n".join(lines))
        stats, timing, _, _ = report.gameplay(path, "mp_example", "war")
        self.assertEqual(stats["returns_250ms"], 1)
        self.assertEqual(stats["headshots"], 1)
        self.assertEqual(stats["nuke_ready"], 1)
        self.assertEqual(stats["nuke_launched"], 0)
        self.assertEqual(timing, [170])
        self.assertEqual(report.gameplay(path, "mp_other", "war")[0]["kills"], 0)


if __name__ == "__main__":
    unittest.main()
