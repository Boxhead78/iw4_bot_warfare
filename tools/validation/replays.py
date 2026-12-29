"""Verify the last opposing kill, actual spectator snapshots and the cleanup in each round."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

from report import audit, details, events, write_csv


def feed_interrupted(feed_ms, end, impact):
    """The pilot can keep watching a lingering impact without returning to their weapon."""
    # The timestamp of an immediate cut belongs to the operator's view of the blast.
    return feed_ms >= 550 and end - impact > feed_ms - 150


def presentation_faults(index, states, target):
    """Check independent LAN probes. Old recordings do not include these signals."""
    problems = set()
    samples = index["presentation"]
    begin = index["replay_begin"]
    done = index["result_finished"]
    winner = index["winner"][0][4] if index["winner"] else ""
    switch = winner in ("halftime", "overtime")
    if not begin or len(done) != 1 or len(index["prior_hud"]) != 1:
        return {"missing_hud_probe"}
    start = int(begin[0][2])
    result = int(done[0][2])
    # Halftime and overtime call map_restart immediately upon completion.
    # Their replays occupy the reserved tail of the result phase.
    if switch:
        if result < start + target or start < int(index["end"][0][2]) + 2000:
            problems.add("switch_overlap")
    elif result >= start:
        problems.add("result_overlap")
    if not samples or len(samples) * 250 + 150 < target or any(len(r) < 10 for r in samples):
        return problems | {"incomplete_hud_probe"}
    title = done[0][4]
    if title not in ("1", "2") or (switch and title != "2") or any(r[4] != title for r in samples):
        problems.add("wrong_title")
    if any(r[6] != "0" or r[8:10] != ["0", "0"] for r in samples):
        problems.add("stale_hud")
    if any(r[5] != "1" for r in samples) or [r[4] for r in index["timer_after"]] != ["0"]:
        problems.add("timer_lifetime")
    if len(states["presentation"]) != 1:
        return problems | {"missing_presentation"}
    time, effect, _ = states["presentation"][0]
    impact = int(effect.get("impact_ms", "-1"))
    shot = int(states["started"][-1][1].get("shot_ms", "-1"))
    history = [int(r[7]) for r in index["replay_frame"]]
    if effect.get("result") != title or effect.get("card_slot") != "7":
        problems.add("wrong_card_or_title")
    if not 0 < impact < target or not start <= time <= start + 100:
        problems.add("impact_time")
    # Retiming is valid only for a strictly shorter archive. Check the
    # chain against both the previous deadline and actual spectator frames.
    due = time + impact
    last = time
    corrections = states["retimed"]
    for when, update, _ in corrections:
        archive = int(update.get("archive_ms", "-1"))
        previous = int(update.get("previous_ms", "-1"))
        left = int(update.get("impact_ms", "-1"))
        if (not last < when < due or abs(when + previous - due) > 1
                or not 0 < left < previous or abs(when + left - shot - archive) > 50):
            problems.add("bad_retime")
        last, due = when, when + left
    if feed_interrupted(int(effect.get("feed_ms", "-1")), start + target, due):
        problems.add("remote_view_ended")
    if index["trim_history"] or index["trim_test"]:
        trims = index["trim_history"]
        if [int(row[5]) for row in trims] != [600, 200]:
            problems.add("trim_exercise")
        for row in trims:
            stamp, before, amount = map(int, row[2:3] + row[4:6])
            if not any(0 <= when - stamp <= 50 and int(update["archive_ms"]) == before - amount
                       for when, update, _ in corrections if "archive_ms" in update):
                problems.add("missed_trim")
    if corrections:
        settled = [r for r in index["replay_frame"] if last + 50 <= int(r[2]) <= due + 250]
        if ({r[4] for r in settled} != {r[4] for r in begin} or
                any(abs(int(r[7]) + shot - due) > 50 for r in settled)):
            problems.add("audience_clock")
    if not history or abs(due - (shot + min(history))) > 50:
        problems.add("impact_alignment")
    active = [int(r[2]) for r in samples if r[7] == "1"]
    if effect.get("native_fx") != "1" or not active:
        problems.add("missing_slow_motion")
    elif not -300 <= max(active) - due <= 50:
        problems.add("slow_motion_window")
    return problems


def hud_metrics(index, states):
    """Include the IW4 HUD samples in new CSV exports, leaving absent data empty."""
    frames = index["presentation"]
    start = int(index["replay_begin"][0][2]) if index["replay_begin"] else None

    def delta(event):
        return start - int(index[event][0][2]) if start is not None and index[event] else ""

    def count(field):
        values = [r[field] for r in frames if len(r) > field]
        return values.count("1") if len(values) == len(frames) and values else ""

    effect = states["presentation"][0][1] if states["presentation"] else {}
    launch = states["started"][-1][1] if states["started"] else {}
    clock_delay = states["presentation"][0][0] - start if states["presentation"] and start is not None else ""
    impact = effect.get("impact_ms", "")
    if states["retimed"] and states["presentation"]:
        when, update, _ = states["retimed"][-1]
        impact = str(when + int(update.get("impact_ms", "-1")) - states["presentation"][0][0])
    return dict(result_to_start_ms=delta("end"), result_signal_delta_ms=delta("result_finished"),
                title=" ".join(sorted({r[4] for r in frames})), hud_samples=len(frames),
                clock_visible=count(5) if index["hud_test"] else "",
                clock_after=index["timer_after"][0][4] if index["timer_after"] else "",
                old_prompt=count(8) if index["hud_test"] else "",
                submenu=count(9) if index["hud_test"] else "", splash=count(6),
                slowmo_active=count(7), impact_ms=impact, retimings=len(states["retimed"]),
                shot_age_ms=launch.get("age_ms", ""), clock_delay_ms=clock_delay,
                history_ms=min((int(r[7]) for r in index["replay_frame"]), default=""))


def summarize(rows, messages, *, strict=True):
    """Report server-side viewer state. No client image is inferred from this evidence."""
    index = defaultdict(list)
    for row in rows:
        index[row[3]].append(row)
    states = defaultdict(list)
    for time, state, detail in messages:
        states[state].append((time, details(detail), detail))

    expected = int(index["end"][0][4]) if index["end"] else 0
    kills = shots = index["opponent_kill"]
    records = states["record"]
    result = index["winner"][0][4] if index["winner"] else ""
    # New observers capture the attacker's side at the instant of the kill.
    # Older captures have neither tag and retain their legacy selection rule.
    decided = result in ("axis", "allies") or result.startswith("player_")
    tagged = any(len(r) >= 10 for r in shots) or any("side" in f for _, f, _ in records)
    if decided and tagged:
        shots = [r for r in kills if len(r) >= 10 and r[9] == result]
        records = [r for r in records if r[1].get("side") == result]
    starts = states["started"]
    begin = index["replay_begin"]
    end = index["replay_end"]
    exits = index["replay_exit"]
    frames = index["replay_frame"]
    outcomes = index["late_outcome"]
    viewers = Counter(r[4] for r in begin)
    observed = Counter(r[4] for r in frames)
    durations = [int(r[5]) for r in end]
    faults = set()
    reason = ""
    if begin and not end:
        faults.add("aborted")
    if not expected:
        faults.add("missing_end")
    if decided and tagged and (any(len(r) < 10 for r in kills)
                               or any("side" not in f for _, f, _ in states["record"])):
        faults.add("missing_side")
    if len(starts) > 1 or any(n != 1 for n in viewers.values()):
        faults.add("duplicate")
    if states["skipped"]:
        reason = states["skipped"][0][2].split(",")[0]
        if starts or len(states["skipped"]) != 1:
            faults.add("mixed")
        if reason == "no_valid_kill" and (kills or states["record"] or begin):
            faults.add("unexplained_skip")
        if reason == "no_winner_kill" and (not decided or not tagged or shots or records or begin):
            faults.add("unexplained_skip")
        if reason == "outside_buffer":
            fields = states["skipped"][0][1]
            if int(fields.get("archive_ms", "-1")) >= int(fields.get("age_ms", "0")) + 300:
                faults.add("available")
        if reason not in ("no_valid_kill", "no_winner_kill", "outside_buffer", "shooter_left"):
            faults.add("unknown_skip")
    elif not starts:
        faults.add("missing")
    if starts:
        time, shown, _ = starts[-1]
        if len(states["finished"]) != 1 or len(states["client_started"]) != 1:
            faults.add("lifecycle")
        last = records[-1][1] if records else {}
        for key in ("attacker", "victim", "weapon", "shot_ms"):
            if key not in last or shown.get(key) != last[key]:
                faults.add("selection")
        if strict and (not shots or shots[-1][4:7] != [shown.get(k) for k in ("attacker", "victim", "weapon")]):
            faults.add("last_kill")
        follow = shown.get("attacker")
        if shown.get("posthumous") == "1":
            if not shots or len(shots[-1]) < 9 or shots[-1][8] != "0":
                faults.add("unconfirmed_posthumous")
            follow = shown.get("victim")
        if shown.get("view", follow) != follow:
            faults.add("perspective")
        if len(viewers) != expected or observed.keys() != viewers.keys():
            faults.add("audience")
        target = int(shown.get("duration_ms", "0"))
        if index["hud_test"] and expected:
            faults.update(presentation_faults(index, states, target))
        if not durations or target <= 0 or any(abs(v - target) > 50 for v in durations):
            faults.add("duration")
        if any(n * 250 + 150 < target for n in observed.values()):
            faults.add("truncated")
        offsets = set()
        for row in frames:
            if row[5] != "spectator" or row[6] != follow or row[9] != "1":
                faults.add("perspective")
            offsets.add(int(row[7]))
        age = int(shown.get("age_ms", "0"))
        if not offsets or min(offsets) <= age or max(offsets) - age >= target:
            faults.add("outside_window")
        if begin and (max(int(r[2]) for r in begin) - min(int(r[2]) for r in begin) > 50 or
                      abs(int(begin[0][2]) - int(shown.get("shot_ms", "-10000")) - age) > 51):
            faults.add("sync")
    if viewers != Counter(r[4] for r in end):
        faults.add("exit_count")
    if strict and viewers != Counter(r[4] for r in exits):
        faults.add("cleanup_count")
    if any(r[5:9] != ["0", "-1", "0", "-1"] for r in exits):
        faults.add("cleanup_state")
    if any(r[6] != "0" for r in outcomes):
        faults.add("late_overlay")
    if outcomes and (len(outcomes) != len({r[4] for r in outcomes}) or
                     any(r[4] not in viewers for r in outcomes)):
        faults.add("overlay_viewer")
    return dict(result=result, expected=expected,
                kills=len(kills), starts=len(starts), viewers=len(viewers), frames=len(frames),
                humans=sum(r[5] == "0" for r in begin), exits=len(exits),
                duration_ms=min(durations, default=0), maximum_ms=max(durations, default=0),
                native_requests=len(states["native"]), limited=len(states["buffer_limited"]),
                hud_probes=len(outcomes), hud_remaining=sum(r[6] != "0" for r in outcomes),
                skipped=reason, issues=" ".join(sorted(faults)), **hud_metrics(index, states))


def replay_segments(events_iter, starts):
    """Match the audit to each map start even if a restart resets the server clock."""
    recorded = []
    cuts = []
    for time, _, kind, action, state, data, _ in events_iter:
        if (kind, action) == ("map", "start"):
            cuts.append(len(recorded))
        if (kind, action) == ("server", "final_killcam"):
            recorded.append((time, state, data))
    if any(b <= a for a, b in zip(starts, starts[1:])):
        # Keep a partial final round empty if the server never reached its
        # first map-start tick. Never borrow the next round's cleanup.
        return [recorded[cuts[i]:cuts[i + 1] if i + 1 < len(cuts) else None] if i < len(cuts) else []
                for i in range(len(starts))]
    return [[r for r in recorded if low <= r[0] < high]
            for low, high in zip(starts, starts[1:] + [float("inf")])]


def inspect(path: Path, *, strict=True):
    info = json.loads((path / "run.json").read_text())
    name, mode = info["map"], info["mode"]
    raw = [r for r in audit(path / "audit.log") if r[:2] == [name, mode]]
    cuts = [i for i, row in enumerate(raw) if row[3] == "init"]
    messages = replay_segments(events(path / "bot_ai_test.log", name, mode), [int(raw[i][2]) for i in cuts])
    result = []
    for order, start in enumerate(cuts, 1):
        segment = raw[start:cuts[order]] if order < len(cuts) else raw[start:]
        report = summarize(segment, messages[order - 1], strict=strict)
        result.append(dict(map=name, mode=mode, round=order, **report))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    rows = [r for f in sorted(args.folder.glob("mp_*/*/run.json")) for r in inspect(f.parent)]
    write_csv(rows, args.csv)
    if any(r["issues"] for r in rows):
        raise SystemExit("Some round replays need review")


if __name__ == "__main__":
    main()
