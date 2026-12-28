"""Cross-check the published evidence without requiring private game files or logs."""
from __future__ import annotations

from collections import Counter
import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from proof import required
from intervals import blocks, RATES
from routes import Network
from run_matrix import VALID
from stage_ports import ROOT, digest, read_catalog, rotation


def rows(name):
    with (ROOT / "docs" / "validation" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def key(row):
    return row["map"], row["mode"]


class ReleaseTest(unittest.TestCase):
    def test_usermap_cost_and_rosters(self):
        cases = {r["case"]: r for r in rows("port_rotation")}
        before, after = cases["before"], cases["after_scoreboard"]
        for sample in before, after:
            self.assertEqual((sample["source"], sample["destination"]), ("mp_underground", "mp_burn_ss"))
            self.assertEqual((sample["source_clients"], sample["destination_clients"]), ("12", "12"))
        self.assertEqual(before["usermap_mb"], after["usermap_mb"])
        self.assertEqual(after["released_at_exit"], "12")
        for field in ("read_mb", "pre_database_read_mb", "rotation_ms"):
            self.assertLess(float(after[field]), float(before[field]))
        for case in ("adaptive", "launcher"):
            self.assertEqual(tuple(cases[case][k] for k in ("source_clients", "released_at_exit",
                                                           "destination_clients")), ("16", "16", "8"))
        self.assertEqual(cases["second_port"]["source"], after["destination"])
        exempt = cases["with_exempt_slot"]
        self.assertEqual((exempt["source_clients"], exempt["released_at_exit"], exempt["destination_clients"]),
                         ("12", "11", "12"))

    def test_presentation_on_round_switch_and_game_end(self):
        final = [r for r in rows("presentation") if r["suite"] != "timing"]
        self.assertEqual({r["mode"] for r in final}, set(VALID))
        self.assertTrue({"halftime", "overtime"} <= {r["result"] for r in final if r["plays"] == "1"})
        for r in final:
            self.assertFalse(r["issues"])
            if not int(r["plays"]):
                self.assertIn(r["skip_reason"], ("no_valid_kill", "outside_buffer"))
                continue
            self.assertEqual(r["plays"], "1")
            self.assertEqual(r["eligible_weapon"], r["replayed_weapon"])
            self.assertNotEqual(r["replayed_weapon"], "nuke_mp")
            self.assertEqual(r["viewers"], r["exits"])
            self.assertEqual(r["late_results"], r["viewers"])
            self.assertGreater(int(r["slowmo_active"]), 0)
            self.assertEqual(r["hud_samples"], r["clock_visible"])
            actual = int(r["history_ms"]) - int(r["shot_age_ms"])
            scheduled = int(r["clock_delay_ms"]) + int(r["impact_ms"])
            self.assertLessEqual(abs(scheduled - actual), 50)
            for key in ("clock_after", "old_prompt", "submenu", "splash", "late_remaining"):
                self.assertEqual(r[key], "0", (r["mode"], key))
            if r["result"] in ("halftime", "overtime"):
                self.assertEqual(r["title"], "2")
                self.assertLessEqual(int(r["result_signal_delta_ms"]), -int(r["duration_ms"]))
            else:
                self.assertIn(r["title"], ("1", "2"))
                self.assertGreater(int(r["result_signal_delta_ms"]), 0)

    def test_zone_detonation_preserves_the_last_opponent_kill(self):
        strike, = [r for r in rows("presentation") if r["suite"] == "nuke"]
        self.assertEqual((strike["mode"], strike["nuke_incoming"]), ("gtnw", "1"))
        self.assertEqual(max(int(strike["zone_axis"]), int(strike["zone_allies"])), 100)
        self.assertGreater(int(strike["nuke_kills"]), 0)
        self.assertEqual((strike["plays"], strike["duration_ms"]), ("1", "5000"))
        self.assertGreater(int(strike["shot_age_ms"]), int(strike["result_to_start_ms"]))
        self.assertTrue(strike["eligible_weapon"])
        self.assertNotEqual(strike["eligible_weapon"], "nuke_mp")
        self.assertEqual(strike["eligible_weapon"], strike["replayed_weapon"])

    def test_soak_preserves_roster_rotation_and_camera_cleanup(self):
        sessions = rows("soak")
        traces = rows("soak_replays")
        self.assertGreaterEqual(sum(float(r["elapsed_s"]) for r in sessions), 45 * 60 - len(sessions) * 2)
        self.assertEqual({r["mode"] for r in sessions}, set(VALID))
        self.assertEqual(Counter(map(key, traces)), Counter({key(r): int(r["rounds"]) for r in sessions}))
        for game, following in zip(sessions, sessions[1:]):
            self.assertEqual((game["next_map"], game["next_mode"]), key(following))
        for r in sessions:
            self.assertEqual(int(r["min_end_players"]), 18)
            for field in ("waypoints", "shots", "path_calls", "target_calls"):
                self.assertGreater(int(r[field]), 0)
        for r in traces:
            self.assertEqual(int(r["expected"]), 18)
            self.assertEqual(r["issues"], "")
            self.assertEqual(int(r["hud_remaining"]), 0)
            self.assertEqual(r["viewers"], r["exits"])
            if int(r["starts"]):
                self.assertEqual((r["starts"], r["viewers"]), ("1", "18"))
            else:
                self.assertIn(r["skipped"], ("no_valid_kill", "outside_buffer"))

    def test_installed_preview_covers_every_port_in_both_shells(self):
        source = rows("launch")
        versions = {r["Version"].split(".")[0] for r in source}
        self.assertEqual(versions, {"5", "7"})
        plan = rotation()
        for version in versions:
            group = [r for r in source if r["Version"].startswith(version + ".")]
            self.assertEqual(Counter(r["Map"] for r in group), Counter(sorted(read_catalog())))
            for r in group:
                self.assertIn(r["Mode"], plan[r["Map"]][1])
                self.assertEqual(int(r["Available"]), len(plan))
                # This table records the historical fixed-buffer launcher.
                self.assertGreater(int(r["RotationLength"]), 0)

    def test_native_pool_reaches_the_full_catalog_and_renews(self):
        plan = rotation()
        source = rows("rotation_pool")
        self.assertEqual(len(source), len(plan) + 2)
        self.assertEqual({r["map"] for r in source[:len(plan)]}, set(plan))
        self.assertEqual({r["ballot"] for r in source[:-1]}, {"A", "B", "random"})
        self.assertEqual({r["cycle"] for r in source[-2:]}, {"2"})
        self.assertTrue(all(r["cycle"] == "1" for r in source[:len(plan)-1]))
        self.assertEqual(len({r["mode"] for r in source}), 11)
        for i, row in enumerate(source):
            name = row["map"]
            self.assertEqual(int(row["step"]), i + 1)
            self.assertEqual(int(row["bots"]), 4)
            self.assertGreater(int(row["samples"]), 0)
            self.assertIn(row["mode"], plan[name][1])
            self.assertNotEqual(row["a_map"], row["b_map"])
            for index in ("a", "b", "random"):
                candidate = row[index + "_map"]
                self.assertNotEqual(candidate, name)
                self.assertIn(row[index + "_mode"], plan[candidate][1])
            if i + 1 < len(source):
                winner = row["ballot"].lower()
                following = source[i + 1]
                for field in ("map", "mode"):
                    self.assertEqual(row[winner + "_" + field], row["next_" + field])
                    self.assertEqual(row["next_" + field], following[field])

    def test_comparison_totals_use_complete_pairs(self):
        source = rows("balance_matches")
        groups = blocks(source)
        pairs = [p for group in groups for p in group]
        self.assertEqual(len(source), len(pairs) * 2)
        intervals = {r["metric"]: r for r in rows("balance_intervals")}
        for r in rows("balance"):
            version, scope = r["version"], r["scope"]
            relevant = [p[version] for p in pairs if scope in ("all", p[version]["mode"])]
            self.assertEqual(len(relevant), int(r["matches"]))
            for metric, numerator, denominator, scale in RATES:
                num = sum(int(t[numerator]) for t in relevant)
                base = sum(int(t[denominator]) for t in relevant)
                self.assertEqual((num, base), (int(r[numerator]), int(r[denominator])))
                if base:
                    self.assertEqual(round(scale * num / base, 3), float(r[metric]))
                    if scope == "all":
                        self.assertEqual(float(r[metric]), float(intervals[metric][version]))
                else:
                    self.assertEqual(r[metric], "")

    def test_incomplete_or_duplicate_balance_pair_is_rejected(self):
        trial = dict(map="mp_test", mode="war", trial="1", version="before")
        for source in ([], [trial], [trial, trial]):
            with self.assertRaises(ValueError):
                blocks(source)

    def test_allowed_pairs_have_gameplay_and_mode_evidence(self):
        plan = rotation()
        requested = Counter((name, mode) for name, (_, modes) in plan.items() for mode in modes)
        results = rows("matches")
        self.assertEqual(Counter(map(key, results)), requested)
        self.assertTrue(all(v == 1 for v in requested.values()))
        original, drills = rows("initial"), rows("drills")
        self.assertEqual(Counter(map(key, original)), requested)
        self.assertEqual(Counter(map(key, drills)), Counter(
            pair for pair in requested if pair[1] not in ("war", "dm")
        ))
        for r in original + drills:
            with self.subTest(source=key(r)):
                self.assertEqual(r["first_mode"], r["mode"])
                self.assertEqual((r["errors"], r["rotation"]), ("0", "1"))
                self.assertEqual(r["ready"], r["rounds"])
                self.assertGreater(int(r["waypoints"]), 0)
                self.assertGreater(int(r["distance"]), 0)
                if "proof" in r:
                    self.assertLessEqual(required(r["mode"]), set(r["proof"].split()))
                else:
                    self.assertGreater(int(r["kills"]), 0)
                    self.assertGreater(int(r["shots"]), 0)
        for row in results:
            with self.subTest(pair=key(row)):
                mode = row["mode"]
                self.assertEqual(row["first_mode"], mode)
                self.assertEqual(row["review"], "")
                self.assertEqual(int(row["errors"]), 0)
                for field in ("ready", "rounds", "players", "waypoints", "release_waypoints",
                              "steps", "shots", "kills", "rotation", "first_pass_rotation", "camera_done"):
                    self.assertGreater(int(row[field]), 0, field)
                self.assertLessEqual(required(mode), set(row["confirmed"].split()))
                if mode not in ("war", "dm"):
                    self.assertGreater(int(row["drill_rounds"]), 0)
                    self.assertGreater(int(row["orders"]), 0)
                    self.assertLessEqual(required(mode), set(row["drill_events"].split()))
                if mode == "koth":
                    self.assertGreater(int(row["hq_cleared"]), 0)
                if mode == "gtnw":
                    self.assertGreater(int(row["nuke_zone_test"]), 0)

    def test_port_files_match_physical_walk_results(self):
        catalog = read_catalog()
        selected = {name for name, (kind, _) in rotation().items() if kind == "port"}
        walked = rows("waypoints")
        self.assertEqual(set(catalog), selected)
        self.assertEqual(Counter(row["map"] for row in walked), Counter(sorted(selected)))
        sizes = {}
        for row in walked:
            name = row["map"]
            with self.subTest(map=name):
                path = ROOT / "scriptdata" / "waypoints" / (name + "_wp.csv")
                self.assertEqual(digest(path), row["waypoint_sha256"])
                summary = Network(path).summary()
                count = sizes[name] = summary["points"]
                for field in ("points", "links", "forward", "reverse", "issues", "camps",
                              "climb", "jumps", "grenade", "tube", "claymore", "javelin"):
                    self.assertEqual(summary.get(field, 0), int(row[field]), field)
                for field in ("issues", "unreachable", "falls", "hazards"):
                    self.assertEqual(int(row[field]), 0, field)
                for field in ("forward", "reverse", "distinct_reached"):
                    self.assertEqual(int(row[field]), count, field)
                self.assertEqual(int(row["first_reached"]) + int(row["first_missed"]), count)
                self.assertLessEqual(int(row["directed_links_seen"]), summary["links"])
        for row in rows("matches"):
            if row["map"] in sizes:
                self.assertEqual(int(row["release_waypoints"]), sizes[row["map"]])

    def test_sample_and_replay_coverage(self):
        sample = rows("sample")
        self.assertEqual(set(row["map"] for row in sample), set(rotation()))
        self.assertEqual(set(row["mode"] for row in sample), set(VALID))
        self.assertEqual(Counter(map(key, sample)), Counter({
            key(r): int(r["sample_matches"]) for r in rows("matches") if int(r["sample_matches"])
        }))
        expected = Counter()
        for row in sample:
            self.assertEqual((row["errors"], row["rotation"]), ("0", "1"))
            expected[key(row)] += int(row["rounds"])
        rounds = rows("replays")
        self.assertEqual(Counter(key(r) for r in rounds if r["series"] == "sample"), expected)
        repaired = set()
        for r in rounds:
            self.assertEqual(int(r["hud_remaining"]), 0)
            if r["series"] == "blast_retest":
                self.assertFalse(r["issues"])
                if r["starts"] == "1" and r["viewers"] == r["expected"] == r["exits"]:
                    repaired.add(key(r))
        self.assertEqual(repaired, {key(r) for r in sample if r["replay_review"] == "retested_blast"})
        for r in rounds:
            if r["issues"] or r["skipped"] == "outside_buffer":
                self.assertIn(key(r), repaired)

    def test_spawn_surveys_have_no_unresolved_exits(self):
        survey = rows("spawns")
        self.assertEqual(Counter(r["map"] for r in survey), Counter(sorted(rotation())))
        for row in survey:
            with self.subTest(map=row["map"]):
                self.assertGreater(int(row["opening_pairs"]), 0)
                self.assertEqual(int(row["exposed_pairs"]), 0)
                self.assertEqual(int(row["repeat_failures"]), 0)
                self.assertEqual(int(row["unique_positions"]), int(row["first_exits"])
                                 + int(row["corrected_positions"]) + int(row["rechecked_vertical_drops"]))

    def test_nuke_specialists_have_a_single_slot_and_an_earned_chain(self):
        games = rows("rewards")
        for row in games:
            self.assertIn(row["specialist"], ("0", "1"))
        earned = [r for r in games if r["chance"] == "36" and r["nuke_by_specialist"] == "1"
                  and r["in_reward_plan"] == "1" and r["recent_crate"] == "0"
                  and int(r["nuke_life_kills"]) >= 25 and int(r["nuke_incoming"])]
        self.assertTrue(earned)

    def test_blind_fire_feints_and_delayed_hud_trials(self):
        source = rows("perception")
        smoke = [r for r in source if r["stage"] == "smoke64"]
        feints = [r for r in source if r["stage"] == "taps70"]
        self.assertGreater(sum(int(r["area_in_smoke"]) for r in smoke), 0)
        self.assertGreater(sum(int(r["blind_feedback"]) for r in smoke), 0)
        self.assertGreater(sum(int(r["feint_heard"]) for r in feints), 0)
        for r in source:
            self.assertEqual(int(r["over_budget"]), 0)
            self.assertEqual(r["feints"], r["released"])
            self.assertLessEqual(int(r["feint_heard"]), int(r["feint_noise"]))
            self.assertLessEqual(int(r["feint_noise"]), int(r["feints"]))
        for stage, failing in (("combat89old", True), ("combat89new", False)):
            group = [r for r in source if r["stage"] == stage]
            self.assertGreater(sum(int(r["hud_probes"]) for r in group), 0)
            self.assertEqual(any(int(r["hud_remaining"]) for r in group), failing)


if __name__ == "__main__":
    unittest.main()
