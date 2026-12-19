"""Exclude measured hurt volumes and unsafe approaches from a navigation candidate."""
from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
from routes import Network


def sample(a, b, step=28):
    count = int(math.dist(a, b) / step) + 1
    for i in range(1, count):
        yield tuple(x + (y - x) * i / count for x, y in zip(a, b))


def scan_points(network: Network, starts=(), goals=(), floor=()):
    points = set(starts) | set(goals) | set(floor)
    for i, point in enumerate(network.nodes):
        points.add(point.pos)
        for j in point.links:
            if j < i and i in network.nodes[j].links:
                continue
            points.update(sample(point.pos, network.nodes[j].pos, 32))
    return sorted({(round(x), round(y), round(z) + h) for x, y, z in points for h in (4, 37, 65)})


def read_contacts(path, name, probes):
    rows = path.read_text("ascii").splitlines()
    if not rows or rows[0] != name + " hazard" or rows[-1] != "done" or len(rows) != len(probes) + 2:
        raise ValueError(f"Incomplete hazard survey: {name}")
    contacts = []
    for i, line in enumerate(rows[1:-1]):
        index, count, hit = map(int, line.split())
        if index != i or count <= 0 or hit < 0:
            raise ValueError(f"Bad hazard sample: {name}")
        if hit:
            contacts.append(probes[i])
    return contacts


def anchored_component(source: Path, dest: Path, unsafe, anchors):
    """Filter a bidirectional candidate. Leave authored routes and source files intact."""
    if source.resolve() == dest.resolve():
        raise ValueError("Keep the original file")
    net = Network(source)
    usable = {i for i, node in enumerate(net.nodes) if not unsafe(node.pos)}
    graph = {i: set() for i in usable}
    for i in usable:
        for j in net.nodes[i].links:
            if i not in net.nodes[j].links:
                raise ValueError("Handle authored one-way traversal manually")
            if j not in usable or j < i:
                continue
            if any(unsafe(p) for p in sample(net.nodes[i].pos, net.nodes[j].pos)):
                continue
            graph[i].add(j)
            graph[j].add(i)
    components = []
    remaining = set(usable)
    while remaining:
        stack = [remaining.pop()]
        group = set(stack)
        while stack:
            i = stack.pop()
            neighbors = graph[i] - group
            remaining.difference_update(neighbors)
            group.update(neighbors)
            stack.extend(neighbors)
        components.append(group)
    votes = Counter()
    for p in anchors:
        i = min(usable, key=lambda x: math.dist(net.nodes[x].pos, p))
        votes[next(j for j, group in enumerate(components) if i in group)] += 1
    selected = max(range(len(components)), key=lambda j: (votes[j], len(components[j])))
    active = components[selected]
    if len(active) < 0.70 * len(net.nodes) or votes[selected] != sum(votes.values()):
        raise ValueError("Safe component does not cover the playable area")
    old = source.read_text(encoding="ascii").splitlines()
    mapping = {i: j for j, i in enumerate(sorted(active))}
    lines = [str(len(mapping))]
    for i in mapping:
        data = old[i + 1].split(",")
        data[1] = " ".join(str(mapping[j]) for j in sorted(graph[i]))
        if net.nodes[i].jump and net.nodes[i].jump_link(net.nodes, graph[i]) is None:
            data[5] = ""
        if len(graph[i]) == 1 and data[2] == "crouch" and not data[3]:
            data[2] = "stand"
        lines.append(",".join(data))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")
    checked = Network(dest)
    if checked.connected() != (len(mapping), len(mapping)) or checked.summary()["issues"]:
        raise ValueError("Unsafe navigation candidate")
    return mapping
