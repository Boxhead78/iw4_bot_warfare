"""Verify the last opposing kill, actual spectator snapshots and the cleanup in each round."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json

from report import audit, details, events, write_csv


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
    if effect.get("result") != title or effect.get("card_slot") != "7":
        problems.add("wrong_card_or_title")
    if not 0 < impact < target or not start <= time <= start + 100:
        problems.add("impact_time")
    if effect.get("native_fx") != "1" or not any(r[7] == "1" for r in samples):
        problems.add("missing_slow_motion")
    return problems


def summarize(rows, messages, *, strict=True):
    """Report server-side viewer state. No client image is inferred from this evidence."""
    index = defaultdict(list)
    for row in rows:
        index[row[3]].append(row)
    states = defaultdict(list)
    for time, state, detail in messages:
        states[state].append((time, details(detail), detail))

    expected = int(index["end"][0][4]) if index["end"] else 0
    shots = index["opponent_kill"]
    records = states["record"]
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
    if not expected:
        faults.add("missing_end")
    if len(starts) > 1 or any(n != 1 for n in viewers.values()):
        faults.add("duplicate")
    if states["skipped"]:
        reason = states["skipped"][0][2].split(",")[0]
        if starts or len(states["skipped"]) != 1:
            faults.add("mixed")
        if reason == "no_valid_kill" and (shots or records or begin):
            faults.add("unexplained_skip")
        if reason == "outside_buffer":
            fields = states["skipped"][0][1]
            if int(fields.get("archive_ms", "-1")) >= int(fields.get("age_ms", "0")) + 300:
                faults.add("available")
        if reason not in ("no_valid_kill", "outside_buffer", "shooter_left"):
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
    return dict(result=index["winner"][0][4] if index["winner"] else "", expected=expected,
                kills=len(shots), starts=len(starts), viewers=len(viewers), frames=len(frames),
                humans=sum(r[5] == "0" for r in begin), exits=len(exits),
                duration_ms=min(durations, default=0), maximum_ms=max(durations, default=0),
                native_requests=len(states["native"]), limited=len(states["buffer_limited"]),
                hud_probes=len(outcomes), hud_remaining=sum(r[6] != "0" for r in outcomes),
                skipped=reason, issues=" ".join(sorted(faults)))


def inspect(path: Path, *, strict=True):
    info = json.loads((path / "run.json").read_text())
    name, mode = info["map"], info["mode"]
    raw = [r for r in audit(path / "audit.log") if r[:2] == [name, mode]]
    records = [(t, state, data) for t, _, kind, action, state, data, _ in
               events(path / "bot_ai_test.log", name, mode) if (kind, action) == ("server", "final_killcam")]
    cuts = [i for i, row in enumerate(raw) if row[3] == "init"]
    result = []
    for order, start in enumerate(cuts, 1):
        segment = raw[start:cuts[order]] if order < len(cuts) else raw[start:]
        low = int(segment[0][2])
        high = int(raw[cuts[order]][2]) if order < len(cuts) else float("inf")
        report = summarize(segment, [r for r in records if low <= r[0] < high], strict=strict)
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
