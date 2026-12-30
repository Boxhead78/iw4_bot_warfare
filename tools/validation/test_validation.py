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
import campaign
import port_adapters
import proof
import replays
import stage_ports
import report
import run_matrix
import soak
import traversal


class ReplayChecks(unittest.TestCase):
    def setUp(self):
        self.rows = [
            "10000|opponent_kill|4|1|rifle|MOD_RIFLE_BULLET",
            "10050|end|1", "11700|replay_begin|0|1",
            *[f"{i}|replay_frame|0|spectator|4|5450|-1|1" for i in range(11800, 16700, 250)],
            "16700|replay_end|0|5000|spectator", "16800|replay_exit|0|0|-1|0|-1",
        ]
        data = "attacker=4,victim=1,weapon=rifle,shot_ms=10000"
        self.messages = [(10000, "record", data),
                         (11750, "started", data + ",age_ms=1700,duration_ms=5000"),
                         (11750, "client_started", "watching=1"), (16700, "finished", "gate_ms=5000")]

    def faults(self):
        return replays.summarize([("mp_a|war|" + r).split("|") for r in self.rows],
                                 self.messages)["issues"].split()

    def test_one_camera_and_clean_exit(self):
        self.assertEqual(self.faults(), [])
        self.rows.append("18000|replay_begin|0|1")
        self.assertTrue({"duplicate", "exit_count"} <= set(self.faults()))

    def test_stale_shooter_and_early_exit(self):
        self.rows.insert(1, "10050|opponent_kill|3|5|smg|MOD_PISTOL_BULLET")
        self.rows[-2] = "13700|replay_end|0|2000|dead"
        self.rows[-1] = "13800|replay_exit|0|0|4|3000|-1"
        self.assertTrue({"last_kill", "duration", "cleanup_state"} <= set(self.faults()))

    def test_replay_needs_real_spectator_footage(self):
        self.rows[3] = "11800|replay_frame|0|playing|3|400|-1|0"
        self.assertTrue({"perspective", "outside_window"} <= set(self.faults()))

    def test_dead_planter_keeps_the_kill_with_a_recorded_victim_view(self):
        self.rows[0] = "10000|opponent_kill|4|1|none|MOD_EXPLOSIVE|0"
        self.rows = [row.replace("|spectator|4|", "|spectator|1|") for row in self.rows]
        self.messages = [(t, key, data.replace("weapon=rifle", "weapon=none"))
                         for t, key, data in self.messages]
        t, key, data = self.messages[1]
        self.messages[1] = (t, key, data + ",posthumous=1,view=1")
        self.assertFalse(self.faults())
        self.rows[0] = "10000|opponent_kill|4|1|none|MOD_EXPLOSIVE|1"
        self.assertIn("unconfirmed_posthumous", self.faults())

    def test_outcome_hud_registered_after_replay_began(self):
        self.rows.insert(5, "12300|late_outcome|0|500|0")
        self.assertEqual(self.faults(), [])
        self.rows[5] = "12300|late_outcome|0|500|1"
        self.assertIn("late_overlay", self.faults())
        self.rows[5] = "12300|late_outcome|2|500|0"
        self.assertIn("overlay_viewer", self.faults())

    def stage_hud(self, title="1", result=11650):
        self.rows += ["500|hud_test|1", "10450|prior_hud|0", f"{result}|result_finished|{title}",
                      "16800|timer_after|0"]
        self.rows += [f"{i}|presentation|{title}|1|0|{int(i < 15450)}|0|0"
                      for i in range(11800, 16700, 250)]
        self.messages.append((11750, "presentation",
                              f"result={title},card_slot=7,impact_ms=3700,native_fx=1"))

    def test_native_title_clock_and_outcome_separation(self):
        self.stage_hud()
        self.assertEqual(self.faults(), [])
        self.rows[-1] = "16550|presentation|2|0|1|0|1|1"
        self.assertTrue({"wrong_title", "stale_hud", "timer_lifetime"} <= set(self.faults()))
        self.rows = [r.replace("11650|result_finished", "11900|result_finished") for r in self.rows]
        self.assertIn("result_overlap", self.faults())

    def test_fresh_card_and_slow_motion_evidence(self):
        self.stage_hud()
        self.messages[-1] = (11750, "presentation", "result=1,card_slot=4,impact_ms=5050,native_fx=0")
        self.assertTrue({"impact_time", "missing_slow_motion", "wrong_card_or_title"}
                        <= set(self.faults()))
        self.rows = [row for row in self.rows if "|presentation|" not in row]
        self.assertIn("incomplete_hud_probe", self.faults())

    def test_shorter_archived_history_changes_impact(self):
        self.stage_hud()
        self.rows = [r.replace("|5450|", "|4450|") for r in self.rows]
        self.assertIn("impact_alignment", self.faults())
        self.messages[-1] = (11750, "presentation", "result=1,card_slot=7,impact_ms=2700,native_fx=1")
        self.assertIn("slow_motion_window", self.faults())
        self.rows = [row.replace("presentation|1|1|0|1|", "presentation|1|1|0|0|")
                     if int(row.split("|")[0]) >= 14450 else row for row in self.rows]
        self.assertFalse(self.faults())
        sample = replays.summarize([("mp_a|war|" + r).split("|") for r in self.rows], self.messages)
        self.assertEqual((sample["impact_ms"], sample["result_signal_delta_ms"]), ("2700", 50))
        self.assertEqual((sample["clock_visible"], sample["submenu"], sample["clock_after"]), (20, 0, "0"))

    def test_live_archive_retimes_clock_and_effect_together(self):
        self.stage_hud()
        self.rows += ["500|trim_test|1", "13200|trim_history|5450|600|0", "14350|trim_history|4850|200|0"]
        for n, row in enumerate(self.rows):
            stamp = int(row.split("|")[0])
            if "|replay_frame|" in row and stamp > 13200:
                self.rows[n] = row.replace("|5450|", "|4850|" if stamp < 14350 else "|4650|")
            if "|presentation|" in row and stamp >= 14650:
                self.rows[n] = row.replace("presentation|1|1|0|1|", "presentation|1|1|0|0|")
        self.assertIn("missed_trim", self.faults())
        self.messages += [(13250, "retimed", "archive_ms=4850,impact_ms=1600,previous_ms=2200"),
                          (14400, "retimed", "archive_ms=4650,impact_ms=250,previous_ms=450")]
        self.assertFalse(self.faults())
        sample = replays.summarize([("mp_a|war|" + r).split("|") for r in self.rows], self.messages)
        self.assertEqual((sample["impact_ms"], sample["retimings"]), ("2900", 2))
        self.rows.append("14550|replay_frame|0|spectator|4|4850|-1|1")
        self.assertIn("audience_clock", self.faults())
        self.rows.pop()
        self.messages[-1] = (14400, "retimed", "archive_ms=4650,impact_ms=250,previous_ms=850")
        self.assertIn("bad_retime", self.faults())
        self.rows.pop()
        self.assertIn("trim_exercise", self.faults())

    def test_switch_needs_a_full_window_before_restart(self):
        self.stage_hud("2", 17500)
        self.rows = [row.replace("10000|opponent_kill", "9000|opponent_kill").replace("|5450|", "|6450|")
                     for row in self.rows]
        self.messages = [(9000 if t == 10000 else t, key,
                          data.replace("shot_ms=10000", "shot_ms=9000").replace("age_ms=1700", "age_ms=2700"))
                         for t, key, data in self.messages]
        self.rows[1] = "9500|end|1"
        self.rows.append("9500|winner|halftime")
        self.assertEqual(self.faults(), [])
        self.rows = [r.replace("17500|result_finished", "16300|result_finished") for r in self.rows]
        self.assertIn("switch_overlap", self.faults())

    def test_round_without_kill_cannot_borrow_previous_kill(self):
        self.messages = [(12000, "skipped", "no_valid_kill")]
        self.rows = ["11000|end|2"]
        self.assertEqual(self.faults(), [])
        self.rows.insert(0, "8000|opponent_kill|0|1|rifle|MOD_HEAD_SHOT")
        self.assertIn("unexplained_skip", self.faults())


class PrivateTest(unittest.TestCase):
    def test_require_the_post_repair_drill_and_actual_nuke(self):
        combat = dict(map="mp_example", mode="gtnw", drill=False, camera_done=1, kills=1,
                      shots=12, orders=8, spawns=25, requested=12, issues="", proof="objects score control")
        drill = dict(combat, drill=True, nuke_launched=0, proof="score control")
        faults, _ = campaign.proof_for_pair(combat, drill, None)
        self.assertEqual(set(faults.split()), {"objects", "zone_nuke"})
        drill.update(nuke_launched=1, proof="objects score control")
        self.assertEqual(campaign.proof_for_pair(combat, drill, None)[0], "")
        self.assertIn("missing_drill", campaign.proof_for_pair(combat, None, None)[0])

    def test_soak_rejects_truncated_or_duplicate_rotation(self):
        body = 'set sv_maprotation "gametype dd map mp_abandon gametype gtnw map mp_creek"\n'
        self.assertEqual(soak.read_plan(body), [("dd", "mp_abandon"), ("gtnw", "mp_creek")])
        for value in (body.replace(" map mp_creek", " map"), body.replace("mp_creek", "mp_abandon"),
                      body.replace(" gtnw ", " invalid ")):
            with self.assertRaises(ValueError):
                soak.read_plan(value)

    def test_pool_order_is_not_a_command_buffer_or_a_fixed_ballot(self):
        ticket = "0123456789abcdef" * 2
        config = f'set sv_maprotation ""\nset bwl_pool "{ticket}"\n'
        for count in (85, 150, 300, 1001):
            rows = [f"mp_m{i} stock war war dm" for i in range(count)]
            manifest = f"BWP1 {ticket} {count}\n" + "\n".join(rows) + "\n"
            order, choices = soak.read_session(config, manifest)
            self.assertEqual(len(order), count)
            self.assertEqual(order[-1][1], f"mp_m{count-1}")
            self.assertEqual(choices[order[-1][1]], {"war", "dm"})
            soak.expect_arrival(order[0], order, choices, [])
            soak.expect_arrival(("dm", order[-1][1]), order, choices, order[:1])
            for bad in (order[0], ("arena", order[2][1]), ("dm", "mp_unknown")):
                with self.assertRaises(ValueError):
                    soak.expect_arrival(bad, order, choices, order[:1])
            for bad in (manifest.splitlines()[0], manifest + rows[-1], manifest.replace(rows[0], rows[1]),
                        manifest.replace(" war war", " ctf war", 1), manifest.replace(" dm", " war", 1),
                        manifest.replace(" dm", " fake", 1), manifest.replace(" stock", " bogus", 1),
                        manifest.replace(ticket, ticket[::-1]), None):
                with self.assertRaises(ValueError):
                    soak.read_plan(config, bad)
            with self.assertRaises(ValueError):
                soak.read_plan(config.replace('""', '"map mp_extra"'), manifest)

    def test_sub_base_passage_is_limited_to_the_surveyed_layout(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "mp_subbase_wp.csv"
            points = ["0 0 0,1,stand,,,"] * 347
            for index, position in {133: "363 482 32", 153: "281 1046 32",
                                    281: "92 874 33", 282: "86 733 33"}.items():
                points[index] = position + ",1,stand,,,"
            path.write_text("347\n" + "\n".join(points), encoding="ascii")
            self.assertEqual(run_matrix.waypoint_count(path), 348)
            points[133] = "370 482 32,1,stand,,,"
            path.write_text("347\n" + "\n".join(points), encoding="ascii")
            self.assertEqual(run_matrix.waypoint_count(path), 347)

    def test_reject_invalid_walk_before_writing_a_queue(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            root = Path(temp)
            for bots, speed in ((1, 5), (19, 3), (6, 9)):
                with self.assertRaisesRegex(ValueError, "bots and speed"):
                    traversal.walk(root, 29817, "mp_example", root / "trial", [], bots=bots, speed=speed)
            with self.assertRaises(FileExistsError):
                traversal.walk(root, 29817, "mp_example", root, [])
            self.assertFalse(list(root.iterdir()))

    def test_a_good_first_half_cannot_hide_missing_routes(self):
        first = "mp_map|ctf|31050|tick|12|10|6|6|440".split("|")
        second = "mp_map|ctf|91050|end|12|9|6|6|0".split("|")
        self.assertFalse(report.complete_navigation([first, second]))
        self.assertFalse(report.complete_navigation([first], 441))
        self.assertTrue(report.complete_navigation([first], 440))

    def test_round_restart_reads_complete_short_records_on_every_rotation_map(self):
        import csv

        root = Path(__file__).resolve().parents[2]
        adapter = (root / "scripts/mp/bots_adapter_iw4x.gsc").read_text(encoding="ascii")
        source = adapter.split("\ndo_waypointlines( file )", 1)[1].split("\ndo_fileexists", 1)[0]
        self.assertIn('openfile( "scriptdata/" + file, "read" )', source)
        self.assertNotIn("fileread(", source)
        body, finish = source.split("status = closefile();")
        self.assertIn("line = readstream();", body)
        self.assertNotIn("wait ", body)
        self.assertNotIn("return ", body[body.index("count = 0"):])
        self.assertIn("result.lines.size != count + 1", finish)
        utility = (root / "maps/mp/bots/_bot_utility.gsc").read_text(encoding="latin-1")
        reader = utility.split("\ngetWaypointLinesFromFile( filename )", 1)[1].split("\nreadWpsFromFile(", 1)[0]
        self.assertLess(reader.index('[[ level.bot_builtins[ "waypointlines" ] ]]'), reader.index("BotBuiltinFileRead("))
        with (root / "docs/validation/bomb_routes.csv").open(newline="", encoding="ascii") as table:
            rows = list(csv.DictReader(table))
        keys = {(r["map"], r["mode"]) for r in rows}
        self.assertEqual(len(keys), 85 * 3)
        seen = set()
        for row in rows:
            name = row["map"]
            self.assertIn(row["mode"], ("sd", "dd", "sab"))
            self.assertEqual((row["unreachable"], row["no_return"]), ("0", "0"))
            if name in seen:
                continue
            seen.add(name)
            path = root / "scriptdata/waypoints" / (name + "_wp.csv")
            self.assertEqual(run_matrix.waypoint_count(path), int(row["original"]))
            lines = path.read_bytes().splitlines()
            self.assertLess(max(map(len, lines)) + 1, 1023)
            self.assertLess(len(lines), 8192)
            records = [line for line in lines if line]
            self.assertEqual(len(records), 1 + int(records[0]))
            self.assertLessEqual(int(records[0]), 4096)
        self.assertEqual(len(seen), 85)

    def test_fragmented_snapshot_requires_all_fields_in_one_row(self):
        head = b"BOTAI|v=1|t=1530|map=mp_test|mode=dd|id=1|name=test|team=axis|kind=snapshot|action=move|state=normal|detail="
        fields = [key.encode() + b"=0" for key in report.SNAPSHOT_FIELDS]
        fields[1] = b"weapon=sample_rifle_mp"
        fields[report.SNAPSHOT_FIELDS.index("goal")] = b"goal=451,-961,24.5"
        tail = b"|pos=1,2,3\n"
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            path = Path(temp) / "sample.log"
            row = head + b",".join(fields) + tail
            path.write_bytes(row * 2)
            self.assertEqual(len(fields), 43)
            self.assertEqual(report.check_snapshots(path)["snapshots"], 2)
            for broken in (row[:-1], head + tail, head + b",".join(fields[:-1]) + tail,
                           row[:100] + row + row[100:], row.replace(b"ads=0", b"ads=")):
                path.write_bytes(row + broken)
                with self.assertRaises(ValueError):
                    report.check_snapshots(path)

    def test_detours_require_complete_consistent_route_counts(self):
        for mode in ("sd", "dd", "sab"):
            header = ["mp_map", mode, "31050", "tick", "12", "10", "6", "6"]
            row = header + ["527"] + ["0"] * 9 + ["509", "18"]
            end = row[:3] + ["end"] + row[4:]
            self.assertTrue(report.complete_navigation([row, end], 509))
            self.assertFalse(report.complete_navigation([row], 527))
            for broken in (row[:8], row[:18], row[:-1], row + [""],
                           row[:18] + ["510", "17"], row[:18] + ["509", "17"],
                           row[:18] + ["", "18"], row[:18] + ["528", "-1"],
                           row[:18] + ["0", "527"], header + ["526"] + row[9:19] + ["17"]):
                self.assertFalse(report.complete_navigation([row, broken], 509))
            self.assertFalse(report.complete_navigation([row[:1] + ["ctf"] + row[2:]], 509))

    def test_sabotage_bases_keep_paired_defuse_sites(self):
        source = b"".join(
            ('{\n"classname" "trigger_use_touch"\n"targetname" "sab_bomb_%s%s"\n"origin" "%d 0 0"\n}\n'
             % (key, side, i)).encode()
            for i, side in enumerate(("allies", "axis")) for key in ("", "defuse_"))
        changes = dict(groups=[], swap_sab_sites=True)
        out = port_adapters.apply_layout(source, changes)
        for key in (b"sab_bomb_", b"sab_bomb_defuse_"):
            self.assertIn(key + b'axis"\n"origin" "0 0 0"', out)
            self.assertIn(key + b'allies"\n"origin" "1 0 0"', out)
        with self.assertRaises(ValueError):
            port_adapters.apply_layout(source.replace(b"defuse_axis", b"missing"), changes)

    def test_yemen_with_shared_zone_uses_regular_rotation(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            root = Path(temp)
            name = "mp_bo2yemen"
            metadata = root / "usermaps" / name / (name + ".arena")
            metadata.parent.mkdir(parents=True)
            self.assertEqual(run_matrix.rotation_speed(root, name, 5), 5)
            metadata.write_bytes(b'{\n\tmap "mp_bo2yemen"\n}\n')
            self.assertEqual(run_matrix.rotation_speed(root, name, 4), 4)
            metadata.write_bytes(b'{\n\tmap "mp_bo2yemen"\n\tdependency   "./mp_nuked"\r\n}\n')
            self.assertEqual(run_matrix.rotation_speed(root, name, 4), 1)
            self.assertEqual(run_matrix.rotation_speed(root, name, 1), 1)
            self.assertEqual(run_matrix.rotation_speed(root, "mp_bo2carrier", 4), 4)

    def test_optional_private_worker_cpu_selection(self):
        self.assertEqual(run_matrix.worker_cpus(None, [1, 3]), [])
        self.assertEqual(run_matrix.worker_cpus("3,1,1", [1, 3]), [1, 3])
        for value in ("-1", "3,2", "0-3", "x", "1,"):
            with self.assertRaises(ValueError):
                run_matrix.worker_cpus(value, [1, 3])

    def test_completion_remains_visible_after_heavy_logging(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            path = Path(temp) / "audit.log"
            path.write_bytes(b"x" * 6500 + b"\nmap|war|123|walk_")
            marker, _ = run_matrix.latest(path, 0)
            with path.open("ab") as out:
                out.write(b"done|188\n" + b"x" * 76000)
            offset, body = run_matrix.latest(path, marker)
            self.assertIn("|walk_done|188", body)
            self.assertEqual(offset, path.stat().st_size)
            path.write_bytes(b"map|war|0|init|ready\n")
            self.assertIn("|init|", run_matrix.latest(path, offset)[1])

    def test_ctf_overtime_pickup_is_not_a_delivery(self):
        def score(event, n):
            return event + "|" + "|".join(["0"] * 11 + [str(n), "0", "0"])
        half = ["init|ready", score("ready", 0), "state|flag_allies|carried|0", score("end", 1)]
        overtime = ["init|ready", "winner|overtime"]
        def evidence(rows):
            data = [("mp_x|ctf|500|" + r).split("|") for r in rows]
            return proof.confirmed(data, "ctf")[0]
        self.assertIn("delivery", evidence(half))
        self.assertNotIn("delivery", evidence(overtime + half))
        self.assertNotIn("delivery", evidence([half[0], score("ready", 1), *half[2:]]))

    def test_unique_physical_sites_and_real_actions(self):
        data = ["init|ready", "site|site_0|(1, 0, 0)", "site|site_1|(2, 0, 0)",
                "scenario|use_order|1|0|(1, 0, 0)", "bomb_planted|1|axis",
                "scenario|use_order|2|0|(2, 0, 0)"]
        def observed():
            return proof.confirmed([("mp_x|dd|700|" + r).split("|") for r in data], "dd")[0]
        self.assertNotIn("both_sites", observed())
        data += ["bomb_planted|2|axis", "state|site_0_destroyed|yes", "state|site_1_destroyed|yes"]
        self.assertTrue({"both_sites", "both_destroyed", "objects"} <= observed())
        data.append("site|site_2|(2, 0, 0)")
        self.assertNotIn("objects", observed())
        data[-1] = "site|site_2|(3, 0, 0)"
        self.assertNotIn("objects", observed())

    def test_plant_detach_does_not_prove_a_lost_bomb(self):
        events = ["state|bomb|carried|1", "bomb_planted|1|axis", "state|bomb|dropped",
                  "bomb_defused|2|allies", "state|bomb|carried|2"]
        def proof_set(rows):
            return proof.confirmed([("mp_x|sab|650|" + r).split("|") for r in rows], "sab")[0]
        self.assertFalse({"drop", "recovery"} & proof_set(events))
        loose = ["state|bomb|carried|4", "state|bomb|dropped"]
        self.assertTrue({"drop", "recovery"} <= proof_set(loose + events))

    def test_radio_timeout_does_not_count_as_destruction(self):
        events = ["radio_count|1", "radio_open|p", "radio_captured|p|axis",
                  "radio_stopped|p|timer", "radio_cycle_end|p"]
        def complete():
            return proof.radio_trial([("mp_x|koth|50|scenario|" + r).split("|")
                                       for r in events])["hq_complete"]
        self.assertFalse(complete())
        events[3] = "radio_stopped|p|team"
        self.assertTrue(complete())

    def test_arena_preserves_teams_and_rejects_mismatched_map(self):
        body = '{\n map "mp_example"\n longname "OLD"\n gametype ""\n axischar "local"\n}\n'
        edited = stage_ports.arena(body, "mp_example", "Example", ["dm", "war"])
        self.assertIn('axischar "local"', edited)
        self.assertIn('"dm war"', edited)
        self.assertIn('"Example"', edited)
        self.assertEqual(edited.count("useteamzones"), 1)
        with self.assertRaises(ValueError):
            stage_ports.arena(body, "mp_x", "Example", ["dm"])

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
            bank = build.radio_bank
            tables = {bank.TABLE: bank.timing(), bank.NATIVE_TABLE: bank.native_timing()}
            expected = set(build.SOURCES) | set(tables)
            self.assertEqual(set(z.namelist()), expected)
            self.assertEqual(len(z.infolist()), len(expected))
            for name, payload in tables.items():
                self.assertEqual(z.read(name), payload)
            self.assertFalse(any(name.lower().endswith(".wav") or "bw_dispatch/" in name.lower()
                                 for name in z.namelist()))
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
