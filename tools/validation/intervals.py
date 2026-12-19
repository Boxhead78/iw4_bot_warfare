"""Recompute paired intervals from anonymous match rows. This optional analysis uses NumPy."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from pathlib import Path

from report import write_csv

RATES = (
    ("kills_min", "kills", "ms", 60000),
    ("deaths_min", "deaths", "ms", 60000),
    ("accuracy_pct", "hits", "shots", 100),
    ("headshot_pct", "headshots", "kills", 100),
    ("switches_min", "switches", "ms", 60000),
    ("flip_pct", "returns_250ms", "switches", 100),
    ("switchbacks_min", "returns_250ms", "ms", 60000),
    ("travel_min", "units", "ms", 60000),
    ("mantle_pct", "mantle_success", "mantle_start", 100),
    ("timeout_pct", "alignment_timeout", "mantle_start", 100),
    ("captures_dom_min", "captures", "dom_ms", 60000),
    ("early_pct", "early_deaths", "spawns", 100),
)


def blocks(rows):
    groups = defaultdict(dict)
    for row in rows:
        key = row["map"], row["mode"]
        pair = groups[key].setdefault(int(row["trial"]), {})
        phase = row["version"]
        if phase not in ("before", "after") or phase in pair:
            raise ValueError(f"Unknown or duplicate version in {key}")
        pair[phase] = row
    if not groups:
        raise ValueError("No trials")
    grouped = []
    for key, trials in groups.items():
        if len(trials) < 2 or any(len(pair) != 2 for pair in trials.values()):
            raise ValueError(f"Need at least two complete matched trials in {key}")
        grouped.append([trials[k] for k in sorted(trials)])
    return grouped


def intervals(rows, repetitions=10000, seed=20261219):
    import numpy as np

    groups = blocks(rows)
    pairs = [pair for group in groups for pair in group]
    # Resample pairs within each map/mode, with the original number of
    # matches per group. Bots, shots and deaths are not independent trials.
    rng = np.random.default_rng(seed)
    sizes = [len(g) for g in groups]
    boundaries = np.cumsum([0] + sizes)
    draws = rng.integers(0, np.repeat(sizes, sizes), size=(repetitions, len(pairs)))
    draws += np.repeat(boundaries[:-1], sizes)

    for metric, numerator, denominator, scale in RATES:
        estimates, measured = [], []
        for phase in ("before", "after"):
            num = np.array([int(p[phase][numerator]) for p in pairs], dtype=float)
            base = np.array([int(p[phase][denominator]) for p in pairs], dtype=float)
            if np.any(num < 0) or np.any(base < 0):
                raise ValueError(f"Negative count for {metric}")
            if base.sum() == 0:
                break
            sampled = base[draws].sum(axis=1)
            if np.any(sampled == 0):
                raise ValueError(f"Empty resampled denominator for {metric}")
            measured.append(round(float(num.sum() * scale / base.sum()), 3))
            estimates.append(num[draws].sum(axis=1) / sampled)
        if len(estimates) != 2:
            continue
        lo, hi = np.percentile(scale * (estimates[1] - estimates[0]), [2.5, 97.5])
        a, b = measured
        yield dict(metric=metric, before=a, after=b, difference=round(b - a, 3),
                   paired_p025=round(float(lo), 3), paired_p975=round(float(hi), 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matches", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.matches.open(encoding="utf-8-sig", newline="") as src:
        result = list(intervals(csv.DictReader(src)))
    write_csv(result, args.output)
