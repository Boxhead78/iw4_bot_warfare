"""Estimate the center of the IW4 aim pose from isolated game frames.

The fixture uses symmetric marker pairs. Their measured separation gives
screen pixels per scene unit at each depth. Fit the heights independently
of FOV or screen dimensions. Measurements are in the virtual mesh's axes.
The optional frame reader needs Pillow, NumPy and OpenCV. It reads files
only, without opening a game, controlling input or capturing the desktop.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median

MARKS = (
    (1.0, 1.36, 3.55, 0.12, "laser"),
    (22.0, 2.52, 3.55, 0.31, "meas"),
    (11.0, 3.16, 4.35, 0.226, "blue"),
    (3.0, 1.24, 2.56, 0.083, "rose"),
    (15.0, 4.92, 6.05, 0.28, "cyan"),
)


def projection(pairs, width, height):
    points = []
    for x, half, z, _, key in MARKS:
        if key not in pairs:
            continue
        (u, a), (v, b) = pairs[key]
        dx, dy = u-v, a-b
        if dx < 0:
            dx, dy = -dx, -dy
        if dx < 68 or abs(dy) > dx*0.05:
            continue
        length = (dx*dx+dy*dy)**0.5
        ox = (u+v+1-width)*0.5
        oy = (a+b+1-height)*0.5
        # The reflex pose can have a small roll. Check symmetry in the
        # item's own axes, then project onto the perpendicular.
        if abs(ox*dx+oy*dy) > 6*length:
            continue
        baseline = z+(oy*dx-ox*dy)*2*half/(length*length)
        points.append((x+0.0635, baseline))
    if len(points) < 3 or max(x for x, _ in points)-min(x for x, _ in points) < 7:
        return None
    mx, my = (sum(t)/len(points) for t in zip(*points))
    slope = sum((x-mx)*(z-my) for x, z in points)/sum((x-mx)**2 for x, _ in points)
    intercept = my-slope*mx
    error = max(abs(intercept+slope*x-v) for x, v in points)
    if error > 0.045:
        return None
    return intercept, slope, len(points), error


def frame(path):
    import numpy as np
    import cv2
    from PIL import Image
    with Image.open(path) as src:
        pixels = np.asarray(src.convert("RGB"), dtype=np.int16)
    h, w, _ = pixels.shape
    r, g, b = pixels.transpose((2, 0, 1))
    masks = {
        "laser": (r > 99) & (g*5 < r*3) & (b*5 < r*3),
        "meas": (g > 92) & (r*4 < g*3) & (b*4 < g*3),
        "blue": (b > 80) & (r*5 < b*3) & (g*5 < b*4),
        "cyan": (g > 99) & (b > 90) & (r*5 < g*3) & (g*5 >= b*4) & (b*4 >= g*3),
        "rose": (r > 95) & (g*5 < r*3) & (b*5 > r*3),
    }
    pairs = {}
    for key, channel in masks.items():
        _, _, stats, centers = cv2.connectedComponentsWithStats(channel.astype(np.uint8))
        sizes = stats[1:, -1]
        if len(sizes) < 2:
            continue
        i, j = 1+np.argsort(-sizes)[:2]
        if stats[j, -1] >= 24:
            pairs[key] = centers[i], centers[j]
    return projection(pairs, w, h)


def collect(directory, gap):
    """Report consecutive stable marker clusters for comparison with the game log."""
    groups = []
    for path in sorted(directory.glob("*.ppm"), key=lambda f: int(f.stem)):
        hit = frame(path)
        if hit is None:
            continue
        tick = int(path.stem)
        if not groups or tick-groups[-1][-1][0] > gap or abs(hit[0]-groups[-1][-1][1]) > 0.095:
            groups.append([])
        groups[-1].append((tick, *hit))
    return [dict(first=g[0][0], last=g[-1][0], samples=len(g),
                 height=round(float(median(v[1] for v in g)), 4),
                 tilt=round(float(median(v[2] for v in g)), 5),
                 maximum_residual=round(float(max(v[4] for v in g)), 4))
            for g in groups if len(g) >= 2]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--gap", type=int, default=62)
    args = cli.parse_args()
    print(json.dumps(collect(args.directory, args.gap), indent=2))
