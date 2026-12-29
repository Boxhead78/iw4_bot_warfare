"""Verify complete LAN music probes per loaded map, including the negative control."""

from __future__ import annotations

import argparse
from pathlib import Path

TEAM = ("spawn", "victory", "defeat", "winning", "losing")
GLOBAL = (*(f"suspense_{i}" for i in range(6)), "nuke_music", "ui_pulse_text_type", "ui_pulse_text_delete")
REQUIRED = {(team, name) for team in ("allies", "axis") for name in TEAM} | {
    ("shared", name) for name in GLOBAL
}


def check(lines):
    """Keep distinct loads separate, even when the map name does not change."""
    results = []
    pending = {}
    current = None
    for line in lines:
        fields = line.rstrip("\r\n").split("|")
        if len(fields) < 4:
            continue
        name, mode, _, event, *args = fields
        if event not in {"init", "music", "music_end"}:
            continue
        if event == "init":
            if current is not None:
                raise ValueError(f"{current}: incomplete music probe")
            current = (name, mode)
            continue
        if current != (name, mode):
            raise ValueError(f"{name}: mismatched or missing load marker")
        if event == "music_end":
            if args != ["0"]:
                raise ValueError(f"{name}: negative control failed")
            if pending.keys() != REQUIRED:
                raise ValueError(f"{name}: missing cues {sorted(REQUIRED - pending.keys())}")
            for side in ("allies", "axis"):
                faction, spawn = pending[side, "spawn"]
                prefix = spawn.removesuffix("_spawn_music")
                if not prefix or any(
                    pending[side, signal] != (faction, f"{prefix}_{signal}_music") for signal in TEAM
                ):
                    raise ValueError(f"{name}: inconsistent faction cues for {side}")
            for i, key in enumerate(GLOBAL):
                want = f"mp_suspense_{i + 1:02d}" if key.startswith("suspense_") else key
                if pending["shared", key][1] != want:
                    raise ValueError(f"{name}: wrong shared cue for {key}")
            results.append((current, pending))
            pending, current = {}, None
            continue
        if len(args) != 5:
            raise ValueError(f"{name}: malformed music record")
        team, faction, key, alias, hit = args
        slot = (team, key)
        if slot in pending or slot not in REQUIRED:
            raise ValueError(f"{name}: duplicate or unknown cue {slot}")
        if hit != "1" or alias in {"", "-"} or (team != "shared" and faction in {"", "-"}):
            raise ValueError(f"{name}: unavailable {team} {faction} {key} {alias}")
        pending[slot] = (faction, alias)
    if current is not None or not results:
        raise ValueError(f"{current}: no complete music probe at end of log")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument("--maps", nargs="+", help="Require exactly these maps across all input logs")
    args = parser.parse_args()
    rows = []
    for path in args.logs:
        with path.open(encoding="latin1") as source:
            rows.extend(check(source))
    maps = {key[0] for key, _ in rows}
    if args.maps and set(args.maps) != maps:
        parser.error(f"unexpected or missing maps: {sorted(maps ^ set(args.maps))}")
    print(f"{len(maps)} maps, {len(rows)} loads, {sum(len(data) for _, data in rows)} successful lookups")


if __name__ == "__main__":
    main()
