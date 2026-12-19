"""Compare completed matched combat trials without exporting names or source logs."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from report import audit, gameplay, write_csv


def combat(folder, name, mode):
    raw = audit(folder / "audit.log")
    if not raw or raw[0][:2] != [name, mode] or raw[0][3] != "init":
        raise ValueError(f"Wrong initial map or mode in {folder}")
    rows = [r for r in raw if r[:2] == [name, mode]]
    ends = [r for r in rows if r[3] == "end"]
    # Paired performance runs stop at the next map's first init. Full mode
    # validation separately requires that map to reach a populated ready state.
    if not ends or not any(r[:2] != [name, mode] and r[3] == "init" for r in raw):
        raise ValueError(f"Missing match end or subsequent init in {folder}")
    if any(r[3] == "scenario" for r in rows):
        raise ValueError("Non-combat tests may not contribute to balance results")
    if max(int(r[4]) for r in ends) != 18:
        raise ValueError("Expected 18 players")
    stats, times, skills, camera = gameplay(folder / "bot_ai_test.log", name, mode)
    result = Counter({k: stats[k] for k in (
        "kills", "deaths", "self_kills", "headshots", "early_deaths", "switches",
        "returns_250ms", "mantle_start", "mantle_success", "alignment_timeout",
        "cells", "replans", "stuck", "orders", "sheltered", "shelter_ms",
        "longest_shelter_ms", "fire_wallbang", "fire_suppressive", "specialists")})
    result.update(matches=1, ms=int(ends[-1][2]), spawns=sum(int(r[9]) for r in ends),
                  steps=sum(int(r[10]) for r in ends), units=sum(int(r[11]) for r in ends),
                  shots=sum(int(r[12]) for r in ends), hits=sum(int(r[13]) for r in ends),
                  camera_done=camera["finished"], camera_skipped=camera["skipped"],
                  captures=sum(r[3] == "objective" and r[5] == "captured" for r in rows),
                  dom_ms=int(ends[-1][2]) if mode == "dom" else 0)
    for n in range(1, 9):
        result["profile_" + str(n)] = skills[str(n)]
    return dict(result), times


def metrics(trials):
    samples = list(trials)
    s = Counter()
    for row, _ in samples:
        s.update(row)
    s["longest_shelter_ms"] = max((row["longest_shelter_ms"] for row, _ in samples), default=0)
    t = sorted(v for _, times in samples for v in times)
    def rate(value, base, factor=100):
        return round(s[value] * factor / s[base], 3) if s[base] else None
    ratings = dict(
        kills_min=rate("kills", "ms", 60000), deaths_min=rate("deaths", "ms", 60000),
        accuracy_pct=rate("hits", "shots"), headshot_pct=rate("headshots", "kills"),
        response_samples=len(t), response_ms=median(t) if t else None,
        switches_min=rate("switches", "ms", 60000), flip_pct=rate("returns_250ms", "switches"),
        switchbacks_min=rate("returns_250ms", "ms", 60000),
        travel_min=rate("units", "ms", 60000), visits_per_match=rate("cells", "matches", 1),
        mantle_pct=rate("mantle_success", "mantle_start"), timeout_pct=rate("alignment_timeout", "mantle_start"),
        captures_dom_min=rate("captures", "dom_ms", 60000), early_pct=rate("early_deaths", "spawns"),
        mean_shelter_ms=rate("shelter_ms", "sheltered", 1))
    return dict(s) | ratings


def paired(first: Path, second: Path, name: str, mode: str):
    configs = [json.loads((folder / "launch.json").read_text())["config"] for folder in (first, second)]
    if configs[0] != configs[1]:
        raise ValueError(f"Different DVARs: {name} {mode}")
    return combat(first, name, mode), combat(second, name, mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pairs", type=Path, help="Local JSON array of [name, mode, old_folder, new_folder]")
    parser.add_argument("out", type=Path)
    opt = parser.parse_args()
    matches = json.loads(opt.pairs.read_text())
    values = [paired(Path(a), Path(b), name, mode) for name, mode, a, b in matches]
    rows = [dict(version=version, **metrics(pair[n] for pair in values))
            for n, version in enumerate(("before", "after"))]
    write_csv(rows, opt.out)


if __name__ == "__main__":
    main()
