"""Evaluate floor discontinuities, collision ramps, and footing along waypoints."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from routes import Network


@dataclass(frozen=True)
class Surface:
    support: tuple
    terrain: tuple
    normal: tuple

    def profile(self, reverse=False):
        h = self.support[::-1] if reverse else self.support
        return [round(b - a, 1) for a, b in zip(h, h[1:])]

    def max_rise(self, reverse=False):
        return max(self.profile(reverse))

    def slide_distance(self, length):
        # Bullet collision can be different from player clipping. Do not
        # classify a slanted texture below a flat clip plane as a slide.
        steep = sum(1 for n, a, b in zip(self.normal, self.terrain, self.support)
                    if 0 < n < 69 and -2 < b - a < 22)
        return length * steep / len(self.normal)


def segments(network: Network):
    links = sorted({tuple(sorted((i, j))) for i, node in enumerate(network.nodes) for j in node.links})
    return {link: tuple(round(x) for i in link for x in network.nodes[i].pos) for link in links}


def read_steps(path: Path, name, edges):
    lines = path.read_text("ascii").splitlines()
    if not lines or lines[0] != name + " steps" or lines[-1] != "done" or len(lines) != len(edges) + 2:
        raise ValueError(f"Incomplete step survey: {name}")
    result = {}
    for i, (key, coords) in enumerate(edges.items()):
        index, count, *values = map(int, lines[i + 1].split())
        if i != index or count <= 0 or len(values) != 3 * (count + 1):
            raise ValueError(f"Bad step sample: {name}")
        start, end = coords[2], coords[5]
        base = [start + (end - start) * k / count for k in range(count + 1)]
        def profile(column):
            return tuple(round(z + d, 2) for z, d in zip(base, values[column::3]))
        result[key] = Surface(profile(0), profile(1), tuple(values[2::3]))
    return result
