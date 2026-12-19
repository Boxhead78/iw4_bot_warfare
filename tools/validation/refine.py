"""Propose directed reroutes from measured navigation failures and real walks."""
from __future__ import annotations

import ast
from collections import Counter
import math
from pathlib import Path
import heapq
from routes import Network


def collect(net: Network, events):
    """Count only attempts that actually started on a connected waypoint."""
    good = Counter()
    failed = Counter()
    entry = Counter()
    slow = Counter()
    for row in events:
        if row[3] != "link":
            continue
        _, _, _, _, _, start, end, result, ms, src, dst = row
        a, b = int(start), int(end)
        if b < 0:
            continue
        origin = ast.literal_eval(src)
        if a < 0 or b not in net.nodes[a].links or math.dist(origin, net.nodes[a].pos) > 45:
            if result != "ok":
                entry[b] += 1
            continue
        if result != "ok":
            failed[a, b] += 1
            continue
        if math.dist(ast.literal_eval(dst), net.nodes[b].pos) <= 39:
            good[a, b] += 1
            if int(ms) > 1300 + math.dist(origin, net.nodes[b].pos) * 13:
                slow[a, b] += 1
    return good, failed, slow, entry


def bypass(nodes, links, source, dest):
    """Shortest available detour without the suspect link."""
    queue = [(0.0, source)]
    distances = {source: 0.0}
    while queue:
        cost, i = heapq.heappop(queue)
        if distances[i] < cost:
            continue
        if i == dest:
            return cost
        for j in links[i]:
            if (i, j) == (source, dest):
                continue
            new = cost + math.dist(nodes[i].pos, nodes[j].pos)
            if new < distances.get(j, math.inf):
                distances[j] = new
                heapq.heappush(queue, (new, j))
    return math.inf


def suggest(net, good, failed, slow, surfaces=None):
    """Rank repeat failures. A height probe alone is not evidence of a bad link."""
    changes = {}
    for edge, misses in failed.items():
        a, b = edge
        wins = good[edge]
        if misses >= 3 and misses > wins * 1.6 or misses >= 2 and wins == 0:
            changes[edge] = (misses - 0.25 * wins, "blocked")
        elif surfaces:
            s = surfaces[tuple(sorted(edge))]
            dist = math.dist(net.nodes[a].pos, net.nodes[b].pos)
            step = s.max_rise(a > b)
            slope = s.slide_distance(dist)
            if misses >= 2 and misses + slow[edge] > wins * 0.55 and (step > 18 or slope > 16):
                changes[edge] = (misses * 0.45, "slope")
    return changes


def write_candidate(source: Path, dest: Path, proposals, *, extra=(), avoid=(), protected=()):
    """Preserve all authored positions and attributes, and strong connectivity.

    The caller must survey any added edge first. A blocked link with no alternate
    route is explicitly reported for manual repair, never silently disconnected.
    """
    if dest.exists() or dest.resolve() == source.resolve():
        raise ValueError("Create a new navigation candidate")
    net = Network(source)
    goal = (len(net.nodes), len(net.nodes))
    if net.connected() != goal:
        raise ValueError("Repair the source components before rerouting")
    edges = [set(node.links) for node in net.nodes]
    for i, j in extra:
        if min(i, j) < 0 or max(i, j) >= goal[0] or i == j:
            raise ValueError("Invalid supplemental edge")
        edges[i].add(j)
    ranked = dict(proposals)
    for edge in avoid:
        ranked[edge] = (math.inf, "unsafe")
    changed = {}
    retained = {}
    for (i, j), (score, reason) in sorted(ranked.items(), key=lambda k: (-k[1][0], k[0])):
        if j not in edges[i]:
            raise ValueError(f"Unknown link: {i}->{j}")
        length = bypass(net.nodes, edges, i, j)
        if (i, j) in protected or not math.isfinite(length):
            retained[i, j] = reason
            continue
        if reason == "slope" and length > 850:
            retained[i, j] = reason
            continue
        edges[i].remove(j)
        changed[i, j] = (reason, round(length))
    lines = source.read_text(encoding="ascii").splitlines()
    out = [str(len(net.nodes))]
    for i in range(len(edges)):
        row = lines[i + 1].split(",")
        if set(net.nodes[i].links) != edges[i]:
            row[1] = " ".join(map(str, sorted(edges[i])))
            if net.nodes[i].jump and net.nodes[i].jump_link(net.nodes, edges[i]) is None:
                row[5] = ""
            if len(edges[i]) == 1 and row[2] == "crouch" and not row[3]:
                row[2] = "stand"
        out.append(",".join(row))
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("x", encoding="ascii", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    checked = Network(dest)
    if checked.connected() != goal or checked.summary()["issues"]:
        raise ValueError("Bad candidate, inspect the input and proposed detours")
    return changed, retained
