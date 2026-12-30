"""Guard the equipment audit summary against false passes."""
from collections import Counter
import json
import unittest

from arsenal_menu import catalog
from analyze_armory import bot_nuke_receipts, check_cluster, nuke_receipts, reward_activity, summarize


OFFERS = len(catalog()[4])
RUN = {"map": "mp_rust", "mode": "war", "bots": 1, "speed": 4,
       "sentinel": "mp_terminal", "status": "rotated"}
MATCH = [
    "arms|0|m4_mp|1|usp_mp|1|m4_mp", "opponent_kill|0|1|m4_mp",
    "bw_equipped|0|assault|0", "bw_point|0|direct|1",
    "device|0|sam|125", "bw_remote|0|start|recon", "removed|0|sam",
    "bw_remote|0|release|recon", "winner|axis", "leftover|0|0|0|0|0|0",
    "replay_begin|0|1", "late_outcome|0|150|0", "replay_exit|0|0|-1|0|-1",
]


def run(rows, match=True, extra=None):
    data = ["mp_rust|war|500|" + event for event in rows]
    return summarize(RUN, data + (extra or []), require_match=match)


class AuditTests(unittest.TestCase):
    def test_confirmed_removal_still_fails_if_a_hit_body_survives(self):
        rows = [e.replace("|sam", "|dogs") for e in MATCH]
        self.assertEqual(run(rows)["failures"], {})
        self.assertEqual(run(rows + ["stale_device|0|dogs|125"])["failures"], {"stale_device": 1})
        self.assertEqual(run(rows + ["stale_device|0|dogs"])["failures"], {"truncated_record": 1})

    def test_earned_tickets_require_the_matching_user_and_do_not_cross_the_map_end(self):
        raw = [
            "0|bw_choice|1|assault|60|7|rcxd|hellstorm|harrier",
            "110|bw_reward|1|rcxd|3", "120|bw_reward|1|rcxd|3",
            "130|bw_deployed|2|rcxd|-1", "140|bw_deployed|1|rcxd|-1",
            "150|bw_reward|3|uav|3", "155|hardpoint_used|3|uav|uav|10",
            "160|bw_perk|4|scavenger|2", "200|end|5", "210|bw_deployed|1|rcxd|-1",
        ]
        lines = [("mp_rust|war|" + x).split("|") for x in raw]
        log = [(130, 1, "event", "killstreak", "camp", "rcxd", ""),
               (140, 2, "event", "crate_cap", "go", "", ""),
               (150, 1, "snapshot", "none", "none", "target=0", ""),
               (210, 1, "event", "killcam", "start", "", "")]
        result = reward_activity(lines, log)
        self.assertEqual(result["first_packages"], {"assault": 1})
        self.assertEqual(result["selected_rewards"], {"rcxd": 1, "hellstorm": 1, "harrier": 1})
        self.assertEqual(result["issued"], {"rcxd": 2, "uav": 1})
        self.assertEqual(result["used"], {"rcxd": 1, "uav": 1})
        self.assertEqual(result["unmatched_use"], {"rcxd": 1})
        self.assertEqual(result["perks"], {"scavenger": 1})
        self.assertEqual(result["pending"], [{"reward": "rcxd", "remaining_ms": 80,
                          "observations": {"seeking_cover": 1, "samples": 1, "has_target": 1}}])

    def test_remote_camera_must_survive_release_and_cover_every_viewer(self):
        def sample(keep=True, restart=False, owner="0", count=20):
            def event(t, text):
                return "mp_rust|war|" + str(t) + "|" + text

            audit = [event(0, "init|ready"), event(250, "arms|0|m4_mp|1|usp_mp|1|m4_mp"),
                     event(1100, "socket_linked|0|312"), event(1100, "bw_remote|0|start|rcxd"),
                     event(5000, "opponent_kill|0|1|sentry_minigun_mp"), event(5000, "bw_remote|0|impact|1"),
                     event(5050, "bw_remote|0|release|rcxd"), event(8100, "replay_begin|0|1")]
            if keep:
                audit.append(event(7100, "socket_retained|0|312"))
            audit.extend(event(8200 + 250 * i, f"replay_frame|0|spectator|{owner}|6800|-1|1")
                         for i in range(count))
            audit.append(event(13200, "replay_exit|0|0|-1|0|-1"))
            if restart:
                audit.append(event(0, "init|ready"))
            return summarize(dict(RUN, equipment=33), audit)["failures"]

        self.assertFalse(sample())
        self.assertIn("remote_socket", sample(keep=False))
        self.assertIn("remote_restart", sample(restart=True))
        self.assertIn("remote_replay", sample(owner="1"))
        self.assertIn("remote_replay", sample(count=4))

    def test_six_impacts_after_camera_release_are_a_failure(self):
        def sample(exit_ms=6550, times=(5300, 5350, 5350, 5400, 5400, 5550)):
            def event(t, name, value):
                return ["mp_test", "war", str(t), "bw_remote", "4", name, value]

            events = [event(500, "start", "hellstorm"), event(4300, "cluster", "6"),
                      event(exit_ms, "release", "hellstorm")]
            events.extend(event(t, "bomblet", "20") for t in times)
            failures = Counter()
            check_cluster({"bw_remote": events}, {("4", "hellstorm"): 1}, failures)
            return failures

        self.assertFalse(sample())
        self.assertTrue(sample(4350)["cluster_timing"])
        self.assertTrue(sample(5700)["cluster_timing"])
        self.assertTrue(sample(times=(5350,) * 5)["cluster_coverage"])

    def test_native_consumption_requires_matching_earn_handler_and_ticket(self):
        award = ["hardpoint_watch|15", "bw_reward|0|radar|4"]
        offer = "0|radar|uav|10"
        accepted = "hardpoint_accepted|" + offer
        consumed = "hardpoint_used|" + offer
        deferred = "hardpoint_deferred|" + offer
        data = run(MATCH + award + [deferred, accepted, consumed])
        self.assertFalse(data["failures"])
        self.assertEqual(data["native_uses"], {"radar": 1})
        self.assertEqual(data["native_retries"], {"radar": 1})
        self.assertFalse(run(MATCH + award + [deferred])["native_uses"])
        for bad, label in [
            (award + [accepted, consumed[:-2] + "11"], "native_consumption"),
            (award + [accepted, "hardpoint_retained|" + offer], "accepted_but_retained"),
            (award + [accepted, consumed.replace("uav", "counter_uav")], "native_ticket"),
            (award + [accepted, consumed.replace("|0|", "|7|")], "native_ticket"),
            (award[1:] + [accepted, consumed], "native_ticket"),
            (award[:1] + [accepted, consumed], "unearned_call"),
            (award + [accepted, consumed, accepted, consumed], "unearned_call"),
            (["hardpoint_watch|14"], "native_handler_count"),
            (award + ["hardpoint_used|0|radar"], "truncated_record"),
        ]:
            with self.subTest(case=bad):
                self.assertIn(label, run(MATCH + bad)["failures"])

    def test_do_not_accept_a_truncated_fifth_hud_check(self):
        rows = [r[:-2] if r.startswith("leftover") else r for r in MATCH]
        self.assertIn("truncated_record", run(rows)["failures"])

    def test_catalogue_probes_require_the_whole_roster_and_variant_set(self):
        def probe(n, rows):
            return summarize(dict(RUN, equipment=n), ["mp_rust|war|500|" + r for r in rows])["failures"]
        rows = [MATCH[0], "catalog|0|m4|1|weapon_m4_short", "variant|0|m4|none|none|m4_mp|1|rifle|30"]
        errors = probe(9, rows + rows[-1:])
        for failure in ("catalog_coverage", "catalog_slot", "badge_coverage", "catalog_incomplete",
                        "base_coverage", "duplicate_variant", "variant_coverage"):
            self.assertIn(failure, errors)
        self.assertIn("class_coverage", probe(8, rows))
        self.assertNotIn("catalog_incomplete", probe(8, rows + ["done|0|0"]))

    def test_stat_names_preserve_real_attachment_count_and_parent(self):
        rows = [MATCH[0], "stat_variant|0|m4_mp|m4_mp|1|none|none",
                "stat_variant|0|scar_none_none_bwscar556_mp|scar_mp|1|none|none",
                "stat_variant|0|tmp_fmj_none_bwmp932_mp|tmp_fmj_mp|1|fmj|none",
                "stat_variant|0|scar_fmj_reflex_bwscar30_mp|scar_fmj_reflex_mp|2|fmj|reflex",
                "bw_stat_weapon|0|famas_silencer_none_bwfamasauto_mp|famas_silencer_mp"]
        summary = run(rows, False)
        self.assertEqual(summary["failures"], {})
        self.assertEqual(summary["map"], RUN["map"])
        rows[2] = rows[2].replace("|1|none", "|2|none")
        rows[-1] = rows[-1].replace("|famas_silencer_mp", "|famas_mp")
        self.assertEqual(run(rows, False)["failures"], {"stat_weapon": 1, "stat_attachments": 1})

    def test_same_slot_needs_both_streak_grants(self):
        def check(grants):
            rows = ["mp_rust|war|6300|" + r for r in [MATCH[0], *grants]]
            run = dict(RUN, equipment=11, exercise=["emergency.radar"])
            return summarize(run, rows)["failures"]
        events = ["bw_reward|0|emergency|8", "bw_reward|0|radar|4"]
        self.assertEqual(check(events), {})
        self.assertIn("missing_exercise", check(events[:1]))
        self.assertIn("missing_exercise", check(events[:1] + ["bw_reward|1|radar|4"]))
        self.assertIn("missing_exercise", check(events[:1] * 2))

    def test_synthetic_exercises_reject_missing_activity(self):
        for probe in (2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 19):
            with self.subTest(probe=probe):
                result = summarize(dict(RUN, equipment=probe), ["mp_rust|war|100|" + MATCH[0]])
                self.assertTrue(result["failures"])

    def test_partial_reload_observes_single_inserts_and_interruption(self):
        from arsenal_profiles import PROFILES, definition
        data = []
        for key, entry in PROFILES.items():
            for opt in ("none", "xmags"):
                spec = definition(entry, () if opt == "none" else (opt,))
                if not spec.get("segmentedReload"):
                    continue
                size = spec["clipSize"]
                data.extend([f"insert|0|{key}|{opt}|0|{size}|{size-1}|0|{size}|{size+1}|1|900|3400",
                             f"insert|0|{key}|{opt}|1|{size}|1|1|1|{2*size-1}|1|900|1300"])
        done = f"insert_done|0|{len(data)//2}"

        def check(events):
            return summarize(dict(RUN, equipment=29), ["mp_rust|war|3800|" + r
                             for r in [MATCH[0], done, *events]])["failures"]
        self.assertFalse(check(data))
        self.assertIn("insert_coverage", check(data[1:]))
        self.assertIn("insert_coverage", check([*data, data[0]]))
        for idx in (4, 5, 6, 7, 8, 9, 10, 11):
            parts = data[-1].split("|")
            parts[idx] = "0"
            self.assertIn("insert_handling", check([*data[:-1], "|".join(parts)]))

    def test_camouflage_checks_models_ownership_and_last_entry(self):
        from arsenal_finishes import TARGETS
        from arsenal_menu import SECONDARY
        from arsenal_profiles import PROFILES, models
        events = [f"paint_done|0|{len(PROFILES)}|6|2"]
        for key, spec in PROFILES.items():
            if key in SECONDARY:
                events.append(f"paint_secondary|0|{key}|0")
                continue
            for i, goal in enumerate(TARGETS):
                name = models(spec)["worldModel" + (str(i+1) if i else "")]
                events.append(f"paint_slot|0|{key}|{i}|{goal}|1|1|{i}|{name}|1|1|1|1")

        def check(rows):
            return summarize(dict(RUN, equipment=28), ["mp_rust|war|1300|" + r
                             for r in [MATCH[0], *rows]], require_match=False)["failures"]

        # Select a primary slot even when the last added weapon is a secondary.
        last = next(i for i, row in enumerate(events) if row.startswith("paint_slot|") and "|8|" in row)
        events.append(events.pop(last))
        self.assertFalse(check(events))
        self.assertIn("paint_slot_result", check(events[:-1]))
        self.assertIn("paint_done_result", check(events[1:]))
        self.assertIn("paint_secondary_result", check([r for r in events if "paint_secondary" not in r]))
        for pos, value in [(4, "0"), (5, "0"), (6, "0"), (7, "0"), (8, "wrong"),
                           (9, "0"), (10, "0"), (11, "0"), (12, "0")]:
            row = events[-1].split("|")
            row[pos] = value
            self.assertEqual(check([*events[:-1], "|".join(row)]), {"paint_slot_result": 1})

    def test_bot_draws_match_every_compatible_variant(self):
        from collections import defaultdict
        from arsenal_profiles import weapon_files
        options = defaultdict(list)
        for path in weapon_files():
            base, suffix = path.split("/")[-1].split("_bw")
            options[base].append(suffix.removesuffix("_mp"))
        cases = [f"bot_profile|0|{base}_bw{key}_mp|1|{items[0]}|{len(items)}|1|1"
                 for base, items in options.items() for key in items]
        done = f"profile_done|0|{len(cases)}"

        def check(events):
            return summarize(dict(RUN, equipment=27), ["mp_rust|war|1300|" + r
                             for r in [MATCH[0], done, *events]], require_match=False)["failures"]

        self.assertFalse(check(cases))
        self.assertIn("bot_coverage", check(cases[:-1] + cases[:1]))
        self.assertIn("bot_coverage", check(cases[1:]))
        for pos, value in [(3, "0"), (4, "none"), (5, "0"), (6, "0"), (7, "0")]:
            row = cases[0].split("|")
            row[pos] = value
            self.assertEqual(check(["|".join(row), *cases[1:]]), {"bot_selection": 1})

    def test_ammo_counts_require_both_perk_states_and_exact_reserves(self):
        from arsenal_profiles import weapon_files
        cases = []
        weapons = weapon_files()
        for path, data in weapons.items():
            name = path.split("/")[-1]
            parts = data.decode("ascii").split("\\")
            fields = dict(zip(parts[1::2], parts[2::2]))
            clip = int(fields["clipSize"])
            cases.append(f'issue_ammo|0|{name}|0|1|{clip}|{int(fields["startAmmo"])-clip}')
            cases.append(f'issue_ammo|0|{name}|1|1|{clip}|{fields["maxAmmo"]}')

        def check(events):
            lines = [MATCH[0], f"profile_done|0|{len(weapons)}", *events]
            return summarize(dict(RUN, equipment=30), ["mp_rust|war|1300|" + r
                             for r in lines], require_match=False)["failures"]

        self.assertFalse(check(cases))
        for bad in (cases[1:], [cases[1], *cases[1:]], [*cases[:-1], cases[-1].rsplit("|", 1)[0] + "|0"]):
            self.assertEqual(check(bad), {"issue_ammo_result": 1})

    def test_slug_check_requires_exactly_one_hit_with_each_kit(self):
        from arsenal_profiles import PROFILES, variants, weapon_name
        events = [f'slug|0|{weapon_name("ksg", opt)}|{ads}|1|1|1|147'
                  for opt in variants(PROFILES["ksg"]) for ads in (1, 0)]

        def check(sample):
            rows = [MATCH[0], f"slug_done|0|{len(events) // 2}", *sample]
            return summarize(dict(RUN, bots=2, equipment=32), ["mp_rust|war|1300|" + r
                             for r in rows], require_match=False)["failures"]

        self.assertFalse(check(events))
        for value in (0, 294):
            self.assertEqual(check([*events[:-1], events[-1].rsplit("|", 1)[0] + f"|{value}"]), {"slug_result": 1})
        self.assertEqual(check(events[1:]), {"slug_result": 1})
        self.assertEqual(check([events[1], *events[1:]]), {"slug_result": 1})

    def test_magazine_change_checks_timing_perk_and_reserve(self):
        from arsenal_profiles import PROFILES, definition, weapon_name
        cases = []
        for key, info in PROFILES.items():
            spec = definition(info, ())
            if spec.get("segmentedReload"):
                continue
            for fast in (0, 1):
                for before in (0, 1):
                    ms = round(1000 * spec["reloadAddTime"] / (1 + fast)) + 75
                    cases.append(f'magazine|0|{weapon_name(key, ())}|{fast}|{before}|1|{spec["clipSize"]}|{before}|{ms}')

        def check(events):
            lines = [MATCH[0], f"magazine_done|0|{len(cases)//4}", *events]
            return summarize(dict(RUN, equipment=31), ["mp_rust|war|1300|" + r
                             for r in lines], require_match=False)["failures"]

        self.assertFalse(check(cases))
        self.assertEqual(check(cases[1:]), {"magazine_coverage": 1})
        self.assertEqual(check([cases[1], *cases[1:]]), {"magazine_coverage": 1})
        bad = cases[-1].split("|")
        for index, value, reason in ((-1, "9999", "timing"), (-1, "0", "timing"),
                                     (-1, "invalid", "timing"),
                                     (-2, "0", "transfer"), (-3, "0", "transfer"), (-4, "0", "transfer")):
            row = bad.copy()
            row[index] = value
            self.assertEqual(check([*cases[:-1], "|".join(row)]), {"magazine_" + reason: 1})

    def test_paired_release_selects_the_measured_commit_table_before_the_test(self):
        self.check_measured_commit_table(False)
        self.check_measured_commit_table(True)

    def check_measured_commit_table(self, handling):
        import field_handling
        import field_bindings
        import field_local
        from arsenal_profiles import PROFILES, definition, weapon_name

        plan = field_bindings.load(PROFILES)
        expected = field_local.LOCAL_CLASSIC_SHA
        if handling:
            plan.update(field_handling.load(PROFILES.keys() - plan.keys())["profiles"])
            expected = field_local.LOCAL_HANDLING_SHA
        rows = []
        for key, info in PROFILES.items():
            w = definition(info, ())
            w.update(plan.get(key, {}).get("main", {}))
            if w.get("segmentedReload"):
                continue
            for fast in (0, 1):
                frame = round(1000 * w["reloadAddTime"] / (1 + fast)) + 75
                for before in (0, 1):
                    rows.append(f'magazine|0|{weapon_name(key, ())}|{fast}|{before}|1|{w["clipSize"]}|{before}|{frame}')
        prefix = [MATCH[0], f"magazine_done|0|{len(rows)//4}"]

        def check(stamp):
            events = ["mp_rust|war|1300|" + r for r in prefix + rows]
            return summarize(dict(RUN, equipment=31, field_sha256=stamp), events)["failures"]

        self.assertFalse(check(expected))
        if handling:
            self.assertFalse(check(field_local.LOCAL_TRANSFER_SHA))
            self.assertFalse(check(field_local.LOCAL_SOUND_SHA))
            self.assertGreater(check(field_local.LOCAL_CLASSIC_SHA)["magazine_timing"], 0)
        self.assertGreater(check(field_local.LOCAL_AUDIO_SHA)["magazine_timing"], 0)
        rows[-1] = rows[-1].rsplit("|", 1)[0] + "|1"
        self.assertEqual(check(expected), {"magazine_timing": 1})
        if handling:
            self.assertEqual(check(field_local.LOCAL_TRANSFER_SHA), {"magazine_timing": 1})
            self.assertEqual(check(field_local.LOCAL_SOUND_SHA), {"magazine_timing": 1})

    def test_specialty_checks_detection_cover_expiry_and_death(self):
        rows = ["specialty_team|0|1|0", "specialty_read|0|1|1", "specialty_gate|0|1|0", "specialty_paint|0|0|3500|1|0",
                "specialty_marksman|0|0|1|1|0|0|0", "specialty_expiry|0|1|1", "specialty_clean|0|0|0|0"]

        def check(events):
            return summarize(dict(RUN, equipment=26), ["mp_rust|war|1300|" + r for r in [MATCH[0], *events]],
                             require_match=False)["failures"]

        self.assertFalse(check(rows))
        for i, row in enumerate(rows):
            self.assertTrue(check(rows[:i] + rows[i + 1:]))
            self.assertTrue(check(rows[:i] + [row[:-1] + str(1 - int(row[-1]))] + rows[i + 1:]))
        self.assertTrue(check([r.replace("3500", "35000") for r in rows]))
        self.assertTrue(check([r.replace("0|1|1|0|0|0", "0|1|1|1|0|0") for r in rows]))

    def test_quick_panel_checks_catalogue_slot_selection_and_rollback(self):
        from arsenal_menu import SECONDARY, catalog
        title, items = next(iter(catalog()[0].items()))
        rows = [MATCH[0], "reject|0|home", f"selected|0|{items[0]}|{items[0]}|none|none",
                "restored|0|1|m4|m4"]
        rows += [f"library|0|{title}|{gun}|{int(gun in SECONDARY)}|1" for gun in items]

        from arsenal_profiles import PROFILES
        self.assertIn(items[0], PROFILES)
        rows.insert(4, f"quick_profile|0|0|{items[0]}|{PROFILES[items[0]].platform}")

        def quick():
            return summarize(dict(RUN, equipment=2), ["mp_rust|war|100|" + r for r in rows])["failures"]
        self.assertEqual(quick(), {})
        rows[1] = "reject|0|weapons"
        rows[2] = "selected|0|none|none|none|none"
        rows[3] = "restored|0|1|m4|scar"
        rows[4] = "quick_profile|0|1|s12|aa12"
        rows[5] = rows[5][:-3] + "2|1"
        rows.pop()
        self.assertEqual(quick(), {key: 1 for key in ("reject_result", "selected_result", "quick_restore",
                                                     "quick_slot", "quick_library", "quick_profile_result")})

    def test_specialist_requires_every_active_perk_and_a_clean_new_class(self):
        # The second slot already has Sleight of Hand and earns the next perk at one.
        normal = ["000000000000", "100000000000", "100000000000", "100100000000",
                  "100100000000", "101100000000", "101100000000", "111111111111"]
        reduced = ["100100000000", "100100000000", "101100000000", "101100000000",
                   "111100000000", "111100000000", "111111111111", "111111111111"]
        rows = [MATCH[0], "perk_start|0|000000000000|0|0", "perk_start|1|100000000000|1|0"]
        for slot, masks in enumerate((normal, reduced)):
            for points, bits in enumerate(masks, 1):
                count = bits.count("1") - slot
                rows.append(f"perk_step|{slot}|{points}|{bits}|{count}|{min(points, 8 - slot)}")
            rows.append(f"perk_return|{slot}|010000000000|0|0|0|1|3|010000000000")

        def perks():
            data = ["mp_rust|war|100|" + r for r in rows]
            return summarize(dict(RUN, equipment=19, bots=2), data)["failures"]
        self.assertEqual(perks(), {})
        rows[3] = "perk_step|0|1|100000000000|1|1"
        self.assertEqual(perks(), {"perk_step_result": 1})
        rows[-1] = "perk_return|1|110000000000|0|0|0|1|3|010000000000"
        self.assertIn("specialist_reset", perks())
        rows.pop()
        self.assertIn("specialist_roster", perks())
        rows[2] = "perk_start|1|100000000000|0|0"
        self.assertIn("specialist_initial", perks())

    def test_assist_pair_and_assault_chain_are_independent_of_personal_kills(self):
        rows = [MATCH[0]]
        for j, kind in enumerate(("assault", "support", "specialist") * 2):
            for event, val in (("hardline", "1|0"), ("bombs", "2|0"), ("half", "2|1"),
                               ("pair", "3|0"), ("previous", "3|0"), ("before_bonus", "23|0"),
                               ("bonus", "24|0"), ("chain", "4|0" if kind == "assault" else "3|0")):
                rows.append(f"{event}|{j}|{kind}|{val}")

        def score():
            return summarize(dict(RUN, equipment=12, bots=9), ["mp_rust|war|100|" + r for r in rows])["failures"]
        self.assertEqual(score(), {})
        rows[-1] = "chain|5|specialist|4|0"
        self.assertEqual(score(), {"chain_result": 1})
        rows[-2] = "bonus|5|specialist|24|1"
        self.assertIn("bonus_result", score())

    def test_temporary_weapon_needs_full_issue_and_return_to_original_gun(self):
        for key, name, clip, spare, shots, loads in (
                ("deathmachine", "m240_none_none_bwdeathmachine_mp", 150, 0, 150, 0),
                ("warmachine", "m79_none_none_bwwarmachine_mp", 6, 6, 12, 1)):
            def check(ready, finish):
                events = [MATCH[0], f"calling|0|{key}", f"called|0|{key}|0|0", ready, finish]
                data = ["mp_rust|war|100|" + event for event in events if event]
                return summarize(dict(RUN, equipment=4, exercise=[key]), data)["failures"]

            start = f"issue_ready|0|{key}|{name}|{clip}|{spare}|1"
            end = f"issue_done|0|{key}|{shots}|{loads}|1|1|1|m4_mp|m4_mp"
            self.assertEqual(check(start, end), {})
            self.assertIn("temporary_weapon", check(start[:-1] + "0", end))
            self.assertIn("temporary_weapon", check(start, ""))
            self.assertIn("temporary_weapon", check(start, end.replace(str(shots), "2")))
            self.assertIn("temporary_weapon", check(start, end.replace("|m4_mp|", "|none|")))
            self.assertIn("temporary_weapon", check(start, end.replace("|1|1|1|", "|0|1|1|")))

    def test_native_activation_must_consume_the_requested_reward(self):
        def exercise(entry, ids=("radar",)):
            events = [MATCH[0], "calling|0|radar", entry]
            data = ["mp_rust|war|100|" + event for event in events]
            return summarize(dict(RUN, equipment=4, exercise=list(ids)), data)

        row = "native|0|radar|uav|15|0"
        self.assertEqual(exercise(row)["failures"], {})
        self.assertEqual(exercise(row)["native_actions"], {"radar": 1})
        for bad in ("native|0|radar|uav|160|1", "native|0|radar|counter_uav|15|0",
                    "native|0|radar|uav|23|1", "native|1|radar|uav|15|0"):
            self.assertIn("deployment_result", exercise(bad)["failures"])
        self.assertEqual(exercise(row, ("radar", "radar"))["failures"], {"missing_exercise": 1})

    def test_counterfire_requires_hits_from_a_surviving_distinct_shooter(self):
        rows = [MATCH[0], "calling|0|vest", "called|0|vest|0|0", "calling|1|sam", "called|1|sam|0|0",
                "counterfire|0|vest|32|0|12|0|2", "counterfire|1|sam|32|0|10|0|3"]

        def counterfire():
            data = ["mp_rust|war|100|" + r for r in rows]
            return summarize(dict(RUN, equipment=10, bots=4), data)["failures"]
        rows.insert(-1, "blocked_site|1|sam|1")
        self.assertEqual(counterfire(), {})
        rows[-2] = "blocked_site|1|sam|0"
        self.assertEqual(counterfire(), {"blocked_inventory": 1})
        rows.pop(-2)
        for detail in ("100|0|1|1|3", "32|0|0|0|3", "32|0|33|0|3", "32|0|4|0|2",
                       "32|0|4|0|0", "32|0|4|0|4", "32|1|10|0|3", "32|0"):
            rows[-1] = "counterfire|1|sam|" + detail
            self.assertIn("counterfire_result", counterfire())

    def test_one_point_per_native_capture_and_radio_destroy(self):
        def drill(mode, data, match=False, hits=()):
            setup = dict(RUN, mode=mode, drill=True, capture_check=True, nuke_receipts=hits)
            data = ["0|scenario|eligible|0", *data, "500|winner|axis"]
            rows = [f"mp_rust|{mode}|" + r for r in data]
            return summarize(setup, rows, require_match=match)["failures"]

        take = ["100|scenario|capture_xp|0", "100|scenario|credit|0|capture|1|0"]
        hq = take + ["100|scenario|hq_captured|1", "200|scenario|hq_destroyed|1",
                     "200|scenario|capture_xp|0", "200|scenario|credit|0|capture|2|0"]
        self.assertEqual(drill("koth", hq), {})
        self.assertIn("capture_credit", drill("koth", hq[:-1]))
        self.assertIn("capture_credit", drill("koth", hq + [hq[-1]]))
        self.assertIn("capture_credit", drill("koth", hq[:-1] + ["200|scenario|credit|1|capture|2|0"]))
        self.assertIn("hq_cycle", drill("koth", take))
        self.assertIn("capture_run", drill("koth", hq, match=True))
        nuke = ["100|scenario|nuke_start|axis|0"]
        direct = "1:30 K;bot;0;axis;A;bot;0;axis;A;nuke_mp;999999;MOD_EXPLOSIVE;none"
        hits = nuke_receipts(["0:00 InitGame", direct, "1:40 ShutdownGame:", "0:00 InitGame", direct])
        self.assertEqual(hits, [("0", "0", "axis")])
        self.assertEqual(drill("gtnw", take + nuke, hits=hits), {})
        for wrong in ([], hits * 2, [("1", "0", "axis")], [("0", "0", "allies")]):
            self.assertIn("nuke_finish", drill("gtnw", take + nuke, hits=wrong))
        self.assertIn("capture_credit", drill("gtnw", nuke, hits=hits))

    def test_nuke_bot_fallback_needs_both_callbacks_and_the_final_frame(self):
        kill = (500, 0, "combat", "kill", "MOD_EXPLOSIVE", "victim=0,weapon=nuke_mp", "", "axis")
        death = (500, 0, "lifecycle", "death", "MOD_EXPLOSIVE", "attacker=0,weapon=nuke_mp", "", "axis")
        hits = bot_nuke_receipts([kill, death])
        self.assertEqual(hits, [("500", "0", "0", "axis")])
        for rows in ([kill], [death], [kill, death, death], [kill, (499, *death[1:])]):
            self.assertEqual(bot_nuke_receipts(rows), [])
        data = ["0|scenario|eligible|0", "100|scenario|capture_xp|0", "100|scenario|credit|0|capture|1|0",
                "100|scenario|nuke_start|axis|0", "500|winner|axis"]
        events = ["mp_rust|gtnw|" + r for r in data]
        setup = dict(RUN, mode="gtnw", drill=True, capture_check=True, bot_receipts=hits)
        self.assertEqual(summarize(setup, events)["failures"], {})
        self.assertIn("nuke_callbacks", summarize(dict(setup, nuke_receipts=[]), events)["failures"])
        self.assertIn("nuke_finish", summarize(dict(setup, bot_receipts=hits * 2), events)["failures"])
        setup["bot_receipts"] = [("499", "0", "0", "axis")]
        self.assertIn("nuke_callbacks", summarize(setup, events)["failures"])

    def test_missing_mod_zone_cannot_pass_on_rotation(self):
        failed = summarize(dict(RUN, zone_errors=1), ["mp_rust|war|500|" + event for event in MATCH])
        self.assertEqual(failed["failures"]["asset_zone"], 1)

    def test_map_scan_requires_whole_registry_and_each_flight_path(self):
        rows = [MATCH[0], "airspace|12|64|1215|0|1|0|1|default|1|3", "airspace_done|1|1216",
                f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|"]

        def scan():
            return summarize(dict(RUN, equipment=20, exercise=["scan"]),
                             ["mp_rust|war|100|" + r for r in rows])["failures"]
        self.assertEqual(scan(), {})
        rows[-1] += ",heli"
        self.assertIn("map_services", scan())
        rows[-1] = f"services|1|{OFFERS}|1|1|1|0|1|"
        self.assertIn("map_services", scan())
        rows.pop()
        self.assertIn("map_services", scan())

    def test_sky_trace_must_keep_roofs_and_provide_a_visible_site(self):
        def scan(sample, end="1|1216", bot="1|3"):
            data = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|",
                    "airspace|12|" + sample + "|" + bot, "airspace_done|" + end]
            return summarize(dict(RUN, equipment=20, exercise=["scan"]),
                             ["mp_rust|war|100|" + r for r in data])["failures"]
        self.assertEqual(scan("64|4160|1|1|1|1|default", "1|0"), {})
        self.assertIn("airspace_incomplete", scan("64|1215|0|1|0|1|default", "2|1216"))
        self.assertIn("airspace_sample", scan("64|invalid|0|1|0|1|default"))
        self.assertIn("no_bot_approach", scan("64|1215|0|1|0|1|default", bot="0|0"))
        self.assertIn("no_drop_site", scan("64|170|0|0|1|1|wood"))
        self.assertIn("no_reaper_sight", scan("64|1215|0|1|0|0|default"))
        for point in ["64|182|0|1|0|1|metal", "64|1160|0|1|0|1|default",
                      "550|1216|0|1|1|1|default", "64|4160|1|0|1|1|default"]:
            self.assertIn("airspace_roof", scan(point))

    def test_dual_inventory_requires_independent_magazines_and_reserves(self):
        from arsenal_profiles import PROFILES
        rows = [MATCH[0], f"pair_done|0|{2 * (len(PROFILES)-1) - 5}"]
        sidearms = {"asp": (7, 10), "makarov": (8, 12), "p99": (12, 18), "cz75": (12, 18),
                    "tac45": (10, 14), "fiveseven": (20, 30), "python": (6,), "mp412": (6,),
                    "executioner": (5,), "fmg9": (36, 54), "kap40": (15, 20), "b23r": (15, 21),
                    "m1216": (16, 20), "ksg": (14, 20), "ksg12": (12, 16), "s12": (10, 14),
                    "olympia": (2,), "usas12": (6, 9), "hs10": (4, 6)}
        for key in PROFILES:
            if key == "mp932":
                continue
            for option in ("none", "xmags"):
                inventory = "47|59|9|11"
                if key in sidearms:
                    slot = int(option == "xmags")
                    if slot >= len(sidearms[key]):
                        continue
                    size = sidearms[key][slot]
                    side_limit = {"s12": 40, "usas12": 24}.get(key, 59)
                    inventory = f"47|{min(side_limit, 3 * size)}|9|{min(11, size - 2)}"
                if key in {"m60e4", "m249saw"}:
                    inventory = "107|59|9|11" if option == "none" else "157|59|9|11"
                if key in {"rpk", "hk21", "stoner63", "qbb", "mg36", "hamr", "mk48", "lsat", "m60", "pkp", "mk46"}:
                    capacity = {"rpk": (40, 80), "hk21": (30, 60), "stoner63": (30, 60), "qbb": (75, 100),
                                "mg36": (100, 150), "hamr": (75, 100), "mk48": (100, 135), "lsat": (100, 135),
                                "m60": (100, 200), "pkp": (100, 150), "mk46": (100, 150)}[key][option == "xmags"]
                    inventory = f"{capacity+7 if capacity > 56 else 47}|59|9|11"
                if key == "g11" and option == "xmags":
                    continue
                if key == "fad" and option == "xmags":
                    inventory = "67|59|9|11"
                if key == "pdw57" and option == "xmags":
                    inventory = "72|59|9|11"
                if key == "mp7" and option == "xmags":
                    inventory = "67|59|9|11"
                if key == "l118a":
                    inventory = "15|59|3|11" if option == "none" else "21|59|5|11"
                if key in {"psg1", "as50", "msr", "dsr50", "ballista", "rsass", "svuas", "xpr50", "m21classic"}:
                    size = {"psg1": (5, 10), "as50": (5, 10), "msr": (5, 10), "dsr50": (5, 7),
                            "ballista": (7, 10), "rsass": (20, 30), "svuas": (12, 18),
                            "xpr50": (8, 12), "m21classic": (10, 15)}[key][option == "xmags"]
                    inventory = f"{min(47, 3 * size)}|59|{min(9, size - 2)}|11"
                if key == "l96a1":
                    inventory = "15|59|3|11" if option == "none" else "30|59|8|11"
                if key == "stakeout":
                    inventory = "47|12|9|2" if option == "none" else "47|18|9|4"
                if key == "r870":
                    inventory = "47|24|9|6" if option == "none" else "47|33|9|9"
                if key == "r700":
                    inventory = "12|59|2|11" if option == "none" else "18|59|4|11"
                if key in {"w1200", "service"}:
                    inventory = "47|21|9|5" if option == "none" else "47|30|9|8"
                rows.append(f"pair_ready|0|{key}|{option}|1|{inventory}")
                for slot in (0, 1):
                    rows.append(f"pair_reload|0|{key}|{option}|{slot}|1|1|1|1")

        def check():
            return summarize(dict(RUN, equipment=24), ["mp_rust|war|50|" + r for r in rows])["failures"]
        self.assertEqual(check(), {})
        for gun, limit, over in (("s12", 40, 42), ("usas12", 24, 27)):
            pos = next(i for i, row in enumerate(rows) if f"|{gun}|xmags|1|47|" in row and row.startswith("pair_ready|"))
            original = rows[pos]
            rows[pos] = original.replace(f"|47|{limit}|", f"|47|{over}|")
            self.assertIn("paired_loadout", check())
            rows[pos] = original
        rows[-1] = rows[-1][:-1] + "0"
        self.assertIn("pair_reload_result", check())
        rows[-1] = rows[-2]
        self.assertIn("pair_reload_result", check())
        rows[-3] = "|".join(rows[-3].split("|")[:-4] + ["5", "59", "9", "11"])
        self.assertIn("paired_loadout", check())
        del rows[-3:]
        self.assertIn("paired_loadout", check())

    def test_delivery_matches_the_slot_crate_and_actual_inventory(self):
        rows = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|",
                "calling|0|sentry", "native|0|sentry|airdrop_sentry_minigun|23|0",
                "crate_flight|airdrop_sentry_minigun|sentry|180",
                "crate_landed|airdrop_sentry_minigun|sentry|180",
                "crate_claimed|0|airdrop_sentry_minigun|sentry|180|sentry"]

        def drop(route=False, walk=False):
            return summarize(dict(RUN, equipment=20, exercise=["sentry"], require_route=route, walk_crates=walk),
                             ["mp_rust|war|100|" + r for r in rows])["failures"]
        self.assertEqual(drop(), {})  # Legacy manifest without a route requirement.
        self.assertIn("crate_route", drop(True))
        for event in ("crate_unreachable|0|180", "crate_route|0|181|0|0", "crate_route|0|180|1|1"):
            rows.insert(-1, event)
            self.assertIn("crate_route", drop(True))
            rows.pop(-2)
        rows.insert(-1, "crate_route|0|180|0|0")
        self.assertEqual(drop(True), {})
        self.assertIn("crate_walk", drop(True, True))
        approach = "crate_walk|0|180|275|60|26|13|10|1|1"
        rows.insert(-1, approach)
        self.assertEqual(drop(True, True), {})
        for index, value in ((1, "1"), (2, "181"), (3, "79"), (4, "90"), (5, "2"), (6, "95"),
                             (7, "0"), (8, "0"), (9, "0")):
            fields = approach.split("|")
            fields[index] = value
            rows[-2] = "|".join(fields)
            self.assertIn("crate_walk", drop(True, True))
        rows.pop(-2)
        for fields in ("0|airdrop_sentry_minigun|sentry|180|none", "0|airdrop_sentry_minigun|sentry|125|sentry",
                       "1|airdrop_sentry_minigun|sentry|180|sentry"):
            rows[-1] = "crate_claimed|" + fields
            self.assertIn("crate_delivery", drop())
        rows.pop()
        self.assertIn("crate_delivery", drop())

    def test_emergency_requires_four_distinct_boxes_to_land_after_release(self):
        rows = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|",
                "calling|0|emergency", "native|0|emergency|airdrop_mega|21|0"]
        cargo = [f"airdrop_mega|uav|{n}" for n in range(120, 124)]

        def flight(arrivals, time=300, access=None):
            log = ["mp_rust|war|100|" + r for r in rows]
            log += ["mp_rust|war|200|crate_flight|" + r for r in cargo]
            log += [f"mp_rust|war|{time}|crate_landed|" + r for r in arrivals]
            if access is not None:
                log += ["mp_rust|war|300|crate_strip|" + r for r in access]
            run = dict(RUN, equipment=20, exercise=["emergency"], require_route=access is not None)
            return summarize(run, log)["failures"]

        self.assertEqual(flight(cargo[::-1]), {})
        access = [box + "|1" for box in cargo]
        self.assertEqual(flight(cargo[::-1], access=access), {})
        for checks in ([], access[:3], access[:3] + access[:1], access + access[:1],
                       access[:3] + [cargo[3] + "|0"], access[:3] + [cargo[3].replace("uav", "ammo") + "|1"]):
            self.assertIn("emergency_route", flight(cargo, access=checks))
        self.assertIn("emergency_route", flight(cargo, time=400, access=access))
        for landing in (cargo[:3], cargo + cargo[:1], cargo[:3] + cargo[:1],
                        cargo[:3] + ["airdrop_mega|emp|123"]):
            self.assertIn("emergency_delivery", flight(landing))
        self.assertIn("emergency_delivery", flight(cargo, 150))

    def test_ammo_refill_requires_the_same_empty_weapon_owner_and_crate(self):
        rows = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|",
                "calling|0|airdrop", "native|0|airdrop|airdrop|21|0",
                "crate_flight|airdrop|ammo|133", "crate_landed|airdrop|ammo|133",
                "crate_claimed|0|airdrop|ammo|133|ammo"]

        def check(extra):
            return summarize(dict(RUN, equipment=20, exercise=["airdrop"]),
                             ["mp_rust|war|100|" + r for r in rows + extra])["failures"]
        self.assertIn("crate_ammo", check([]))
        self.assertIn("crate_ammo", check(["crate_empty|1|133"]))
        self.assertIn("crate_ammo", check(["crate_empty|0|132"]))
        self.assertEqual(check(["crate_empty|0|133"]), {})

    def test_outdoor_trial_requires_escort_crates_and_reaper_impact(self):
        rows = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|",
                "calling|0|escort", "called|0|escort|0|0", "calling|1|reaper", "called|1|reaper|0|0",
                "bw_air|0|escort|81", "device|0|supply|118", "removed|0|supply",
                "bw_remote|1|start|reaper", "bw_remote|1|missile|11", "bw_remote|1|release|reaper"]

        def launch(slots=True, cargo=81, impact=330):
            data = ["mp_rust|war|150|" + r for r in rows + ["bw_air|0|cargo|" + str(cargo)]]
            if slots:
                data += ["mp_rust|war|10|open_site|0|10", "mp_rust|war|10|open_site|1|36"]
            if impact:
                data.append(f"mp_rust|war|{impact}|bw_remote|1|impact|4")
            return summarize(dict(RUN, equipment=20, exercise=["escort", "reaper"]), data)["failures"]
        self.assertEqual(launch(), {})
        self.assertIn("open_field", launch(slots=False))
        self.assertIn("escort_delivery", launch(cargo=11))
        self.assertIn("reaper_hits", launch(impact=0))
        self.assertIn("reaper_hits", launch(impact=120))

    def test_vehicle_kill_needs_owner_life_and_the_correct_camera(self):
        actions = ["air_kit|0|assault", "calling|0|pave", "native|0|pave|helicopter_flares|15|0",
                   "opponent_kill|0|1|pavelow_minigun_mp", "bw_point|0|streak|1", "winner|axis"]
        for n in (0, 1):
            actions.extend([f"leftover|{n}|0|0|0|0|0", f"replay_begin|{n}|1", f"replay_exit|{n}|0|-1|0|-1"])

        def check(pilot, rows=actions):
            data = [MATCH[0], *rows, "pilot|1|0|misc_turret|pavelow_minigun_mp|" + pilot]
            return summarize(dict(RUN, bots=2, equipment=23, exercise=["pave"]),
                             ["mp_rust|war|100|" + r for r in data])["failures"]
        self.assertEqual(check("0|0|0|1|1|19"), {})
        for pilot in ("0|1|0|1|1|19", "0|0|1|1|1|19"):
            self.assertIn("pilot_credit", check(pilot))
        for pilot in ("0|0|0|0|1|19", "0|0|0|1|0|19", "0|0|0|1|1|-1"):
            self.assertIn("pilot_replay", check(pilot))
        self.assertIn("pilot_credit", check("0|0|0|1|1|19", [r.replace("streak", "direct") for r in actions]))
        self.assertIn("pilot_replay", check("0|0|0|1|1|19", actions[:-1]))

    def test_draws_respect_rank_and_never_lose_the_last_cost_band(self):
        defaults = dict(assault="uav|predator|heli", support="radar|counter|sam",
                        specialist="fastreload|marathon|bulletaccuracy")
        records = [MATCH[0]]
        for rank in (3, 4, 8, 14, 30, 70, 94, 95, 100):
            for name, picks in defaults.items():
                kit = picks if rank > 3 else "none|none|none"
                records.extend(f"draw|0|{rank}|{name}|{n}|{kit}" for n in range(8))

        def check(data):
            return summarize(dict(RUN, equipment=22), ["mp_rust|war|100|" + r for r in data])["failures"]
        self.assertEqual(check(records), {})
        self.assertIn("draw_coverage", check(records[:-1]))
        self.assertIn("draw_locked", check([*records[:1], "draw|0|3|assault|0|uav|predator|heli", *records[2:]]))
        for bad in ["uav|predator|pave", "none|none|none", "radar|counter|sam"]:
            copy = records[:]
            copy[25] = "draw|0|4|assault|0|" + bad
            self.assertIn("draw_kit", check(copy))
        self.assertIn("draw_cost", check([r.replace("70|support|0|radar|counter|sam", "70|support|0|vest|counter|sam")
                                          for r in records]))

    def test_preset_rechecks_both_slots_at_every_perk_and_level_change(self):
        full = "scar30|reflex|silencer|deserteaglegold|none|none|radar|counter|emp"
        single = full.replace("silencer", "none")
        empty = "none|none|none"
        stages = dict(bling=full, again=full, ordinary=single, pair=single,
                      starter="|".join([empty] * 3),
                      demoted="scar30|reflex|none|" + empty + "|" + empty)
        for key in ("switch", "reserved", "blocked"):
            stages[key] = single.replace("deserteaglegold", "none")
        for key in ("replaced", "invalid"):
            stages[key] = full.replace("scar30|reflex|silencer", empty)

        def evaluate(mode="expanded", **extra):
            values = {**stages, **extra}
            rows = [MATCH[0]] + [f"recall|0|{k}|{int(k != 'invalid')}|1|{v}" for k, v in values.items()]
            return summarize(dict(RUN, equipment=21, inventory=mode),
                             ["mp_rust|war|100|" + r for r in rows])["failures"]
        self.assertEqual(evaluate(), {})
        reverse = full.replace("reflex|silencer", "silencer|reflex")
        self.assertEqual(evaluate("standard", retired=single, reverse=reverse, denied=reverse), {})
        self.assertIn("recall_result", evaluate("standard", retired=single, reverse=reverse, denied=single))
        self.assertIn("recall_result", evaluate("standard", retired=full, reverse=reverse, denied=reverse))
        stages["starter"] = empty + "|" + empty + "|radar|counter|sam"
        self.assertIn("recall_result", evaluate())
        stages["starter"] = "|".join([empty] * 3)
        stages["reserved"] = single
        self.assertIn("recall_result", evaluate())
        del stages["reserved"]
        self.assertIn("recall_result", evaluate())

    def test_aircraft_needs_movement_visibility_and_equipment(self):
        rows = [MATCH[0], f"services|0|{OFFERS}|0|1|1|1|1|", f"services|1|{OFFERS}|0|1|1|1|1|"]

        def flight(kind="pave", step=250, seen=1, crew=0, guns=1, cargo=0):
            native = "helicopter_flares" if kind == "pave" else "helicopter_minigun"
            data = rows + [f"calling|0|{kind}", f"native|0|{kind}|{native}|15|0"]
            data += [f"flight|{kind}|{-step*i}|30|1600|{seen}|{crew}|{guns}" for i in range(12)]
            data += ["bw_air|0|cargo|507"] * cargo
            return summarize(dict(RUN, equipment=20, exercise=[kind]),
                             ["mp_rust|war|100|" + r for r in data])["failures"]
        self.assertEqual(flight(), {})
        self.assertIn("flight_path", flight(step=1))
        self.assertIn("flight_path", flight(seen=0))
        self.assertIn("pave_turrets", flight(guns=0))
        self.assertIn("gunner_delivery", flight("osprey", guns=0, crew=1))
        self.assertIn("gunner_delivery", flight("osprey", guns=0, cargo=4))
        self.assertEqual(flight("osprey", guns=0, crew=1, cargo=4), {})

    def test_controls_must_be_released_and_the_body_returned_to_play(self):
        data = [MATCH[0], "calling|0|reaper", "called|0|reaper|0|0", "input|0|reaper|0|0|0|11",
                "remote_exit|0|reaper|m4_mp|0|0|playing|0"]

        def controls():
            return summarize(dict(RUN, equipment=5), ["mp_rust|war|100|" + r for r in data])["failures"]
        self.assertEqual(controls(), {})
        data[-1] = "remote_exit|0|reaper|m4_mp|1|0|playing|0"
        self.assertIn("remote_input", controls())
        data[2] = "called|0|reaper|12|1"
        self.assertIn("deployment_result", controls())

    def test_specialist_caps_the_meter_one_point_earlier_with_hardline(self):
        rows = [MATCH[0], "allowance|0|0", "allowance|1|0", "allowance|2|1",
                "kit|0|assault|assault|0", "kit|1|support|support|0", "kit|2|specialist|specialist|0",
                "reset|0|assault|0|0", "reset|1|support|2|0", "reset|2|specialist|0|0",
                "tally|0|8|8", "tally|1|10|8", "tally|2|7|8", "moab_wait|1|24|0",
                "no_automatic|0|assault|25|0", "no_automatic|2|specialist|25|0", "bw_reward|1|moab|25",
                "moab_ready|1|23|1", "moab_press|1|1|0", "moab_done|1|0|1"]

        def exercise():
            data = ["mp_rust|war|100|" + r for r in rows]
            return summarize(dict(RUN, equipment=3, bots=3), data)["failures"]
        self.assertEqual(exercise(), {})
        rows[2] = "allowance|1|1"
        rows[-7] = "moab_wait|1|23|0"
        rows[-3] = "moab_ready|1|22|1"
        self.assertEqual(exercise(), {})
        rows[-4] = "bw_reward|1|moab|24"
        self.assertEqual(exercise(), {"moab_threshold": 1})
        rows[-4] = "bw_reward|2|moab|24"
        rows[3] = "allowance|2|0"
        self.assertEqual(exercise(), {"moab_threshold": 1, "tally_result": 1})
        rows[-1] = "moab_done|2|1|0"
        self.assertIn("moab_done_result", exercise())
        rows[-4] = "bw_reward|2|moab"
        self.assertIn("truncated_record", exercise())

    def test_storage_needs_a_full_package_on_the_next_map(self):
        data = ["mp_rust|war|450|" + event for event in (
            "stored|0|1|1|1", "recalled|0|support|ak47classic", "forget|0|1|0|1", MATCH[0])]
        next_map = "mp_terminal|war|500|map_package|0|support|radar/counter/emp"

        def missing(rows):
            return "rotated_package_result" in summarize(dict(RUN, equipment=7), rows)["failures"]

        self.assertFalse(missing(data + [next_map]))
        self.assertTrue(missing(data))
        self.assertTrue(missing(data + [next_map.replace("mp_terminal", "mp_rust")]))
        self.assertTrue(missing(data + [next_map.replace("emp", "sam")]))
        self.assertTrue(missing(data + [next_map, next_map]))

    def test_isolate_rotation_and_preserve_rounds(self):
        report = run(MATCH * 2 + ["chat|0|ignore_this_name"], extra=[
            "mp_terminal|war|0|init|ready", "mp_rust|war|0|device|1|sam|23"])
        self.assertEqual(report["failures"], {})
        self.assertEqual(report["round_results"], 2)
        self.assertEqual(report["packages"], {"assault": 1})
        self.assertEqual(report["replays"], 2)
        self.assertNotIn("ignore_this_name", json.dumps(report))

    def test_devices_and_sessions_must_match_by_owner_and_kind(self):
        failures = run(["device|1|sam|50", "removed|2|sam",
                        "bw_remote|1|start|reaper", "bw_remote|1|release|recon"], False)["failures"]
        self.assertEqual(failures["device_lifecycle"], 2)
        self.assertEqual(failures["remote_lifecycle"], 2)

    def test_report_individual_hud_leaks(self):
        for i in range(5):
            dirty = ["0"] * 5
            dirty[i] = "1"
            record = ["leftover|0|" + "|".join(dirty) if r.startswith("leftover") else r for r in MATCH]
            self.assertEqual(run(record)["failures"], {"visible_at_replay": 1})
        failures = run(MATCH[:-3] + ["replay_begin|0|1", "late_outcome|0|150|1",
                                    "replay_exit|0|1|-1|0|-1"])["failures"]
        self.assertEqual(failures, {"late_hud": 1, "camera_exit": 1})

    def test_distinguish_issued_weapons_and_unissued_reservations(self):
        data = ["arms|0|m4_mp|1|usp_mp|1|m4_mp", "locked|0|usp|none|specialty_onemanarmy",
                "variant|0|m4|none|none|m4_mp|1|rifle|30",
                "issue|0|m4|none|m4_mp|m4_mp|1|1"]
        self.assertEqual(run(data, False)["failures"], {})
        bad = ["issue|0|m4|none|m4_mp|m16_mp|1|1", "issue|0|m4|none|m4_mp|m4_mp|1|0",
               "variant|0|m4|none|none|m4_mp|1|rifle|0", "arms|0|m4_mp|0|usp_mp|1|m4_mp"]
        self.assertEqual(run(data + bad, False)["failures"], {"class_issue": 2, "variant": 1, "inventory": 1})

    def test_invalid_or_empty_input_is_not_a_pass(self):
        self.assertIn("empty_inventory", run([], False)["failures"])
        self.assertIn("truncated_record", run(["arms|0|m4_mp"], False)["failures"])
        self.assertIn("missing_leftover", run([r for r in MATCH if not r.startswith("leftover")])["failures"])
        self.assertIn("bad_record", run(MATCH, extra=["mp_creek|war|0|winner|axis"])["failures"])
        self.assertIn("rotation", summarize(dict(RUN, status="time_limit"), [])["failures"])
        self.assertIn("invalid_key", run(MATCH + ["bw_reward|0|untrusted text|3"])["failures"])

    def test_controlled_exercises_cannot_pass_without_the_requested_work(self):
        for probe, key in ((14, "profile_coverage"), (15, "level_coverage"), (16, "editor_coverage"),
                           (17, "packet_coverage"), (18, "strike_coverage")):
            data = ["mp_rust|war|500|" + event for event in MATCH]
            failures = summarize(dict(RUN, equipment=probe), data)["failures"]
            self.assertIn(key, failures)

    def test_class_transfer_rejects_misaddressed_replies_and_leaked_listeners(self):
        data = [MATCH[0], "packet_start|0|1"]
        data += [f"packet|0|{step}|famasauto|uav|0"
                 for step in ("complete", "duplicate", "incomplete", "misdirected", "empty")]
        data.append("packet|0|next|scar30|radar|0")
        self.assertEqual(run(data, False)["failures"], {})
        data[-1] = "packet|0|next|scar30|radar|1"
        data[-3] = "packet|0|misdirected|m4|none|0"
        self.assertEqual(run(data, False)["failures"], {"packet_result": 2})

    def test_strike_check_needs_starting_choices_and_each_rank_boundary(self):
        from arsenal_menu import catalog
        data = [MATCH[0], f"strike_done|0|{OFFERS}", "starter|0|assault|1",
                "starter|0|support|1", "starter|0|specialist|1"]
        rows = [f"strike_level|0|{key}|{reward.unlock}|0|1|0" for key, reward in catalog()[4].items()]
        self.assertEqual(run(data + rows, False)["failures"], {})
        self.assertIn("strike_coverage", run(data + rows[:-1], False)["failures"])
        self.assertIn("starter_coverage", run(data[:-1] + rows, False)["failures"])
        rows[-1] = rows[-1][:-1] + "1"
        self.assertEqual(run(data + rows, False)["failures"], {"strike_gate": 1})

    def test_profile_trigger_observes_runtime_switch_and_family(self):
        tag = "profile_trigger|0|famas_none_none_bwfamasauto_mp|"
        ok = tag + "1|1|assault_rifle|0.068"
        single = "profile_trigger|0|fal_none_none_bwg3_mp|0|0|semi_auto|0.148"
        partial = run([MATCH[0], ok, single], False)
        self.assertIn("trigger_coverage", partial["failures"])
        self.assertNotIn("trigger_mode", partial["failures"])
        for bad in ["0|1|assault_rifle|0.068", "1|0|assault_rifle|0.068",
                    "1|1|burst_rifle|0.068", "1|1|assault_rifle|0.059", "1|1|assault_rifle|nan"]:
            self.assertEqual(run([MATCH[0], tag + bad], False)["failures"]["trigger_mode"], 1)

    def test_burst_needs_a_full_trigger_cycle_and_the_real_runtime_count(self):
        from arsenal_profiles import PROFILES, variants, weapon_name
        bursts = {"m16classic": 3, "chicom": 3, "b23r": 3, "swat556": 3, "type95": 3, "g11": 3, "m8a1": 4, "m1216": 4}
        reports = [f"profile_burst|0|{weapon_name(key, a)}|{count}"
                   for key, count in bursts.items() for a in variants(PROFILES[key])]
        self.assertEqual(len(reports), 81)
        cycle = "profile_cycle|0|mp5k_none_none_bwchicom_mp|1|1|1|1|3|1"
        result = run([MATCH[0], cycle] + reports, False)["failures"]
        self.assertNotIn("burst_size", result)
        self.assertNotIn("burst_coverage", result)
        for missing in (reports[:-1], reports + reports[:1], reports[1:] + [reports[0][:-1] + "2"]):
            self.assertIn("burst_coverage", run([MATCH[0], cycle] + missing, False)["failures"])
        for shots in (1, 2, 4, 6):
            row = cycle[:-3] + str(shots) + "|1"
            self.assertEqual(run([MATCH[0], row] + reports, False)["failures"]["burst_size"], 1)

    def test_profile_handling_and_level_changes_check_each_field(self):
        rows = [MATCH[0], "profile_cycle|0|famas_none_none_bwfamasauto_mp|1|1|1|1|0|1",
                "boundary|0|famasauto|6|6|1|1|1|0|1|9", "boundary|0|vectorfast|14|14|0|1|1|0|1|4",
                "editor|0|partial|none|none|classic|1", "class_spawn|0|m4_mp|usp_mp|m4_mp"]
        failures = run(rows, False)["failures"]
        for key in ("profile_handling", "level_gate", "profile_issue", "editor_transaction", "editor_spawn"):
            self.assertEqual(failures[key], 1)

    def test_class_editor_requires_all_transactions_and_the_spawn_for_each_player(self):
        data = [MATCH[0], "class_spawn|0|scar_none_none_bwscar30_mp|deserteaglegold_mp|scar_none_none_bwscar30_mp"]
        data += ["editor|0|" + label + "|scar30|deserteaglegold|support|1"
                 for label in ["chosen", "partial", "overflow", "order", *(["reject"] * 8)]]
        data += ["editor|0|assault|m4|usp|assault|1", "editor|0|specialist|famasauto|none|specialist|1",
                 "editor|0|clear|none|none|specialist|1", "editor|0|under|none|none|specialist|1"]
        self.assertEqual(run(data, False)["failures"], {})
        lost = [v.replace("none|none|specialist", "none|none|classic") for v in data]
        self.assertEqual(run(lost, False)["failures"]["editor_transaction"], 2)
        self.assertIn("editor_coverage", run(data[:-1], False)["failures"])
        self.assertIn("missing_editor_spawn", run(data[:1] + data[2:], False)["failures"])


if __name__ == "__main__":
    unittest.main()
