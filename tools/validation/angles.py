"""Plan engine ray checks for tactical waypoints and evaluate lock-on surfaces."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import math
from pathlib import Path
from routes import Network


def forward(pitch, yaw):
    tilt, heading = math.radians(pitch), math.radians(yaw)
    return math.cos(tilt) * math.cos(heading), math.cos(tilt) * math.sin(heading), -math.sin(tilt)


def angles(p, q):
    x, y, z = [v - u for u, v in zip(p, q)]
    return -math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x)), 0


def integer(point):
    return tuple(round(x) for x in point)


@dataclass(frozen=True)
class Ray:
    node: int
    kind: str
    direction: tuple
    origin: tuple
    end: tuple
    height: int
    shift: float

    def coords(self):
        return integer(self.origin) + integer(self.end) + (self.height,)


def plan(network: Network, expand=False, launch_search=False):
    for i, wp in enumerate(network.nodes):
        kind = wp.kind
        if kind == "crouch" and len(wp.links) == 1:
            kind = "camp"
        if expand and kind == "stand" and len(wp.links) == 1:
            kind = "perch"
        if kind not in ("camp", "claymore", "grenade", "tube", "javelin", "perch"):
            continue
        if expand and kind in ("perch", "javelin"):
            neighbor = network.nodes[wp.links[0]].pos
            yaw = angles(wp.pos, neighbor)[1]
            for step in range(16):
                turn = (step + 8) % 16 - 8
                bearing = (yaw + turn * 22.5 + 180) % 360 - 180
                v = forward(0, bearing)
                end = tuple(c + 2048 * d for c, d in zip(wp.pos, v))
                yield Ray(i, "perch", (0, bearing, 0), wp.pos, end[:2] + (end[2] + 44,), 44, turn)
        elif kind != "javelin":
            if wp.angles is None:
                raise ValueError(f"No tactical angles on point {i}")
            pitch, yaw, _ = wp.angles
            turns = (0, 22.5, -22.5, 45, -45)
            if expand and kind in ("camp", "grenade", "tube"):
                turns += (67.5, -67.5, 90, -90, 112.5, -112.5, 135, -135, 157.5, -157.5, 180)
            for turn in turns:
                h = 44 if kind == "camp" else 58
                v = forward(pitch, yaw + turn)
                end = tuple(c + 2048 * d for c, d in zip(wp.pos, v))
                if kind == "camp" or expand:
                    end = end[:2] + (end[2] + h,)
                yield Ray(i, kind, (pitch, (yaw + turn + 180) % 360 - 180, 0), wp.pos, end, h, turn)

        # A grenade stop can serve as an alternative launcher position when
        # a mapper's first choice turns out to be under a roof.
        if kind not in ("javelin", "grenade", "perch") and not (
                expand and kind == "camp" and launch_search):
            continue
        h = 59
        eye = wp.pos[:2] + (wp.pos[2] + h,)
        candidates = {}
        for j in network.road:
            pt = network.nodes[j].pos
            dist = math.dist(eye, pt)
            if not 1270 < dist < 2480:
                continue
            pitch, yaw, _ = angles(eye, pt)
            sector = round(yaw / 15), round(pitch / 4)
            score = abs(dist - 1680) + max(0, abs(pitch) - 7) * 90
            if sector not in candidates or candidates[sector][0] > score:
                candidates[sector] = (score, pt)
        options = [pt for _, pt in sorted(candidates.values())[:32]]
        if kind == "javelin" and wp.target is not None:
            options.insert(0, wp.target)
        for point in options:
            q = tuple(u + (v - u) * 1.12 for u, v in zip(eye, point))
            yield Ray(i, "lock", angles(eye, point), wp.pos, q, h, 0)


def impacts(path: Path, name: str, rays):
    lines = path.read_text(encoding="ascii").splitlines()
    if not lines or lines[0] != name + " aim" or lines[-1] != "done" or len(lines) != len(rays) + 2:
        raise ValueError(f"Incomplete or wrong tactical survey for {name}")
    for i, line in enumerate(lines[1:-1]):
        index, gap, fraction, sky, clear, x, y, z = map(int, line.split())
        if index != i or not 0 <= fraction <= 1000:
            raise ValueError("Invalid ray sample")
        point = (x / 10, y / 10, z / 10)
        yield rays[i], gap, point, bool(sky and clear and fraction < 1000 and gap >= 1220)


def xyz(values):
    return " ".join(f"{v:.3f}".rstrip("0").rstrip(".") for v in values)


def tune(path: Path, survey: Path, destination: Path, expand=False, launch_search=False):
    """Write a separate candidate CSV. The original, node order and links are retained."""
    if path.resolve() == destination.resolve():
        raise ValueError("Keep the original navigation file")
    net = Network(path)
    rays = list(plan(net, expand, launch_search))
    name = path.name.removesuffix("_wp.csv")
    facing, locks = defaultdict(list), defaultdict(list)
    stats = Counter()
    for r, gap, point, lock in impacts(survey, name, rays):
        if r.kind != "lock":
            facing[r.node].append((r, gap))
        elif lock:
            # A surface far outside the walkable area is a poor tactical target.
            approach, _ = net.approach(point)
            if approach < 180:
                merit = -approach - abs(gap - 1650) * 0.1
                locks[r.node].append((merit, point))
    rows = path.read_text(encoding="ascii").splitlines()
    assigned = []
    spots = []
    for i, node in enumerate(net.nodes):
        if node.kind == "javelin":
            stats["old_javelin"] += 1
            if locks.get(i):
                spots.append(i)
    for i in sorted(locks, key=lambda k: len(locks[k]), reverse=True):
        if len(spots) >= stats["old_javelin"]:
            break
        if i not in spots and all(math.dist(net.nodes[i].pos, net.nodes[j].pos) > 400 for j in spots):
            spots.append(i)
    for i, node in enumerate(net.nodes):
        data = rows[i + 1].split(",")
        if i in spots:
            def value(pair):
                return pair[0] + min([math.dist(pair[1], p) * 0.1 for p in assigned] + [75])
            _, target = max(locks[i], key=value)
            eye = node.pos[:2] + (node.pos[2] + 59,)
            data[2:5] = ["javelin", xyz(angles(eye, target)), xyz(target)]
            assigned.append(target)
            stats["verified_javelin"] += 1
        elif expand and i in facing and facing[i][0][0].kind == "perch":
            # Give an off-route stop a clear field of view along a real lane.
            # A node with several links must remain usable for through traffic.
            ray, gap = max(facing[i], key=lambda v: min(1120, v[1]) - abs(v[0].shift) * 29)
            if len(node.links) == 1 and gap >= 195:
                data[2:5] = ["crouch", xyz(ray.direction), ""]
                stats["perch"] += 1
            else:
                data[2:5] = ["stand", "", ""]
                stats["connector"] += 1
        elif node.kind == "javelin":
            # No clear top attack from this point. Keep the connector.
            data[2:5] = ["stand", "", ""]
        elif i in facing:
            chosen, gap = facing[i][0]
            floor = dict(camp=245, claymore=95, tube=310, grenade=285)[chosen.kind]
            stats[chosen.kind] += 1
            if gap < floor:
                by_opening = lambda v: min(v[1], floor * 2) - abs(v[0].shift) * 2
                new, distance = max(facing[i], key=by_opening)
                if distance > gap:
                    data[3] = xyz(new.direction)
                    stats["adjusted"] += 1
                    gap = distance
                if gap < floor:
                    stats["short_" + chosen.kind] += 1
        rows[i + 1] = ",".join(data)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(rows) + "\n", encoding="ascii", newline="\n")
    checked = Network(destination)
    if checked.connected() != net.connected() or checked.summary()["issues"]:
        raise ValueError("Candidate did not pass the structural check")
    return stats
