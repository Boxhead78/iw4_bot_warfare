"""Check directed Bot Warfare navigation and estimate route costs to objectives.

Graph distances are screening metrics. A passing graph cannot replace engine
collision checks, in-game traversal, scoring trials or observed spawn exposure.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import heapq
import math
from pathlib import Path
from statistics import median

from placement import Survey, parse_entities, layout, starts


def vector(field: str):
    point = tuple(map(float, field.split()))
    if len(point) != 3 or not all(math.isfinite(x) for x in point):
        raise ValueError(f"Invalid coordinate: {field!r}")
    return point


@dataclass
class Node:
    pos: tuple
    links: tuple[int, ...]
    kind: str
    angles: tuple | None
    target: tuple | None


class Network:
    def __init__(self, path: Path):
        with path.open(encoding="utf-8-sig", newline="") as src:
            rows = csv.reader(src)
            size = int(next(rows)[0])
            self.nodes = []
            for row in rows:
                if not row:
                    continue
                pos, links, kind, ang, target = (row + ["", ""])[:5]
                self.nodes.append(Node(vector(pos), tuple(map(int, links.split())), kind,
                                       vector(ang) if ang.strip() else None,
                                       vector(target) if target.strip() else None))
        if not size or len(self.nodes) != size:
            raise ValueError(f"Node count mismatch in {path}")
        self.reverse = [[] for _ in self.nodes]
        self.errors = Counter()
        for i, node in enumerate(self.nodes):
            self.errors["duplicate_links"] += len(node.links) - len(set(node.links))
            if node.kind == "javelin" and node.target is None:
                # The loader accepts old four-column targets outside Euler angle ranges.
                if node.angles and any(abs(v) > limit for v, limit in zip(node.angles, (180, 360, 90))):
                    node.target = node.angles
                    node.angles = None
                else:
                    self.errors["missing_target"] += 1
            if node.kind in ("claymore", "grenade", "tube") and node.angles is None:
                self.errors["missing_angles"] += 1
            for j in node.links:
                if j == i or not 0 <= j < size:
                    raise ValueError(f"Invalid link {i} -> {j} in {path}")
                cost = math.dist(node.pos, self.nodes[j].pos)
                self.reverse[j].append((i, cost))
        self.road = [i for i, node in enumerate(self.nodes)
                     if len(node.links) > 1 and node.kind not in ("tube", "claymore", "javelin", "grenade")]
        if not self.road:
            self.road = list(range(size))

    def connected(self) -> tuple[int, int]:
        def reachable(reverse):
            stack, visited = [0], {0}
            while stack:
                i = stack.pop()
                links = (j for j, _ in self.reverse[i]) if reverse else self.nodes[i].links
                for j in links:
                    if j not in visited:
                        visited.add(j)
                        stack.append(j)
            return len(visited)
        return reachable(False), reachable(True)

    def approach(self, point):
        # Discourage a shortcut to a different storey immediately above or below.
        return min((math.dist(point, self.nodes[i].pos) +
                    max(0, abs(point[2] - self.nodes[i].pos[2]) - 48) * 2, i) for i in self.road)

    def costs_to(self, point):
        last, target = self.approach(point)
        costs = [math.inf] * len(self.nodes)
        costs[target] = last
        pending = [(last, target)]
        while pending:
            d, i = heapq.heappop(pending)
            if d > costs[i]:
                continue
            for j, step in self.reverse[i]:
                if d + step < costs[j]:
                    costs[j] = d + step
                    heapq.heappush(pending, (d + step, j))
        return costs

    def summary(self):
        forward, reverse = self.connected()
        kinds = Counter(node.kind for node in self.nodes)
        angles = sum(node.kind == "crouch" and len(node.links) == 1 and node.angles is not None
                     for node in self.nodes)
        return dict(points=len(self.nodes), links=sum(len(v) for v in self.reverse),
                    forward=forward, reverse=reverse, issues=sum(self.errors.values()),
                    camps=angles, **dict(kinds))

    def routes(self, survey: Survey):
        initial = {}
        pairs = {"dom": "flag_primary", "ctf": "ctf_flag_", "sab": "sab_bomb",
                 "sd": "bombzone_", "dd": "dd_bombzone_", "gtnw": "gtnw_zone",
                 "arena": "flag_arena"}
        targets = dict(survey.sites)
        if "flag_arena" not in targets and "flag_primary_b" in targets:
            targets["flag_arena"] = targets["flag_primary_b"]
        if not any(k.startswith("dd_bombzone") for k in targets):
            targets.update({"dd_" + k: v for k, v in survey.sites.items() if k.startswith("bombzone")})
        for mode, prefix in pairs.items():
            for team in ("allies", "axis"):
                group = starts(survey.groups, mode, team, survey.name)
                initial[team] = [self.approach(p) for p in group]
            for label, point in targets.items():
                if not (label.startswith(prefix) or mode == "sd" and label == "sd_bomb"):
                    continue
                costs = self.costs_to(point)
                def team_cost(team):
                    samples = [gap + costs[i] for gap, i in initial[team]]
                    return round(median(samples)) if samples and all(map(math.isfinite, samples)) else None
                a, b = team_cost("allies"), team_cost("axis")
                yield dict(map=survey.name, mode=mode, label=label, allies=a, axis=b,
                           gap=abs(a - b) if a is not None and b is not None else None,
                           approach=round(self.approach(point)[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("waypoints", nargs="+", type=Path)
    parser.add_argument("--entities", type=Path, help="Local directory of active .d3dbsp.ents files")
    args = parser.parse_args()
    for path in args.waypoints:
        name = path.name.removesuffix("_wp.csv")
        net = Network(path)
        print(name, net.summary())
        if args.entities:
            raw = (args.entities / (name + ".d3dbsp.ents")).read_text(encoding="ascii", errors="ignore")
            for row in net.routes(Survey(name, *layout(parse_entities(raw)))):
                print(row)


if __name__ == "__main__":
    main()
