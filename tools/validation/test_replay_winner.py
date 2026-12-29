"""An opposing trade cannot replace a winner's kill in the final replay."""

import unittest

import replays


def round_case(winner="axis", sides=("axis", "allies"), use=0, skip=""):
    def row(what, *args):
        return ["test", "war", "1000", what, *map(str, args)]

    rows = [row("winner", winner), row("end", 1)]
    messages = []
    for index, side in enumerate(sides):
        slot = 1 + index
        name = "w" + str(index)
        rows.append(row("opponent_kill", slot, 5, name, "MOD_RIFLE_BULLET", 1, side))
        messages.append((index, "record", f"attacker={slot},victim=5,weapon={name},shot_ms=900,side={side}"))
    if skip:
        messages.append((1000, "skipped", skip))
    else:
        slot = 1 + use
        messages.extend([(1000, "started", messages[use][2] + ",age_ms=100,duration_ms=250"),
                         (1000, "client_started", ""), (1250, "finished", "")])
        rows.extend([row("replay_begin", 0, 0), row("replay_frame", 0, "spectator", slot, 250, 0, 1),
                     row("replay_end", 0, 250), row("replay_exit", 0, 0, -1, 0, -1)])
    return replays.summarize(rows, messages)["issues"].split()


class ReplayWinnerTests(unittest.TestCase):
    def test_terminal_view_requires_three_snapshots_before_unlink(self):
        for feed in (-1, 50, 549, 1450):
            self.assertFalse(replays.feed_interrupted(feed, 92000, 90750))
        self.assertTrue(replays.feed_interrupted(1100, 92000, 90750))
        self.assertFalse(replays.feed_interrupted(1100, 92000, 91050))
        self.assertTrue(replays.feed_interrupted(950, 92000, 91150))
        self.assertFalse(replays.feed_interrupted(950, 92000, 91200))

    def test_map_restart_with_the_same_clock_does_not_merge_replays(self):
        def event(time, state):
            k, a = ("map", "start") if state == "active" else ("server", "final_killcam")
            return time, -1, k, a, state, "", None

        events = [event(50, "active"), event(8200, "record"), event(50, "active"),
                  event(6200, "record"), event(14100, "finished")]
        split = replays.replay_segments(events, [0, 0, 0])
        self.assertEqual([[r[0] for r in block] for block in split], [[8200], [6200, 14100], []])
        continuous = replays.replay_segments(events[:2] + events[-1:], [0, 10300])
        self.assertEqual([[r[0] for r in block] for block in continuous], [[8200], [14100]])

    def test_defender_wins_then_loses_a_late_trade(self):
        self.assertEqual(round_case(), [])
        self.assertEqual(round_case("allies", use=1), [])
        self.assertIn("last_kill", round_case(use=1))
        self.assertIn("selection", round_case(use=1))
        self.assertEqual(round_case(sides=("axis", "axis", "allies"), use=1), [])
        self.assertIn("last_kill", round_case(sides=("axis", "axis", "allies")))

    def test_free_for_all_and_undecided_intermediate_results(self):
        self.assertEqual(round_case("player_1", ("player_1", "player_2")), [])
        self.assertIn("last_kill", round_case("player_1", ("player_1", "player_2"), 1))
        for result in ("halftime", "overtime", "tie", ""):
            self.assertEqual(round_case(result, use=1), [])

    def test_empty_winning_side_never_plays_a_defeat(self):
        self.assertEqual(round_case(sides=("allies",), skip="no_winner_kill"), [])
        self.assertIn("last_kill", round_case(sides=("allies",)))
        self.assertIn("unexplained_skip", round_case(skip="no_winner_kill"))
        self.assertIn("unexplained_skip", round_case(sides=("allies",), skip="no_valid_kill"))
