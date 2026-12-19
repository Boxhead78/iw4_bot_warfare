"""Read local entity metadata and plan player-hull and spawn-sightline measurements."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import product
import math
from pathlib import Path
import re
from statistics import median


def parse_entities(raw: str) -> list[dict]:
    blocks = re.findall(r"\{([^}]+)}", raw)
    return [dict(re.findall(r'^\s*"?([a-zA-Z0-9_]+)"?\s+"([^"]*)"', b, re.M)) for b in blocks]


def point(row: dict, delta: int = 0):
    x, y, z = (float(v) for v in row["origin"].split())
    return round(x), round(y), round(z + delta)


def midpoint(points):
    return tuple(sum(axis) / len(points) for axis in zip(*points))


def layout(entities: list[dict]) -> tuple[dict, dict]:
    """Record actual coordinates. The game still resolves the final floor at load time."""
    classes = defaultdict(list)
    targets = defaultdict(list)
    for row in entities:
        if "origin" not in row:
            continue
        key = row.get("classname", "")
        if key.startswith("mp_") and "_spawn" in key:
            classes[key].append(point(row))
        targets[row.get("targetname", "")].append(row)
    sites = {}
    for key in ["sd_bomb", "sab_bomb", "ctf_flag_allies", "ctf_flag_axis",
                "sab_bomb_allies", "sab_bomb_axis", "gtnw_zone", "flag_arena"]:
        if targets[key]:
            sites[key] = point(targets[key][0])
    for key in ["flag_primary", "bombzone", "dd_bombzone"]:
        for i, row in enumerate(targets[key]):
            label = row.get("script_label", "_" + str(i)).lower()
            sites[key + label] = point(row)
    if not targets["flag_primary"]:
        for row in targets["flag_descriptor"]:
            label = {"flag1": "_a", "flag2": "_b", "flag3": "_c"}.get(row.get("script_linkname"))
            if label:
                sites["flag_primary" + label] = point(row, -74)
    for i, row in enumerate(targets["hq_hardpoint"]):
        sites[f"hq_{i}"] = point(row, -30)
    for group in ["bombzone", "sab"]:
        models = [r for r in entities if r.get("classname") == "script_model"
                  and r.get("script_gameobjectname") == group and "origin" in r
                  and "_auto1" in r.get("targetname", "")]
        if group == "bombzone" and not targets["bombzone"] and not targets["dd_bombzone"]:
            for i, row in enumerate(models):
                sites["bombzone_" + chr(97 + i)] = point(row)
        if group == "sab" and len(models) == 2 and "sab_bomb_allies" not in sites:
            starts = classes["mp_sab_spawn_allies_start"] or classes["mp_tdm_spawn_allies_start"]
            if starts:
                ordered = sorted(models, key=lambda x: math.dist(point(x), midpoint(starts)))
                for team, row in zip(("allies", "axis"), ordered):
                    sites["sab_bomb_" + team] = point(row)
    for side in ("allies", "axis"):
        if "sab_bomb_" + side in sites:
            sites.setdefault("ctf_flag_" + side, sites["sab_bomb_" + side])
    if "sab_bomb" in sites:
        sites.setdefault("gtnw_zone", sites["sab_bomb"])
    return dict(classes), sites


def starts(classes: dict, mode: str, team: str, name: str):
    """Match the stock game type's starting group, before any side swap."""
    duty = "attacker" if team == "allies" else "defender"
    if name == "mp_shipment_long" and mode not in ("dm", "arena", "koth"):
        keys = [f"mp_cha_spawn_{team}_start"]
    elif mode == "dd":
        keys = [f"mp_dd_spawn_{duty}_start", f"mp_dd_spawn_{duty}", f"mp_sd_spawn_{duty}"]
    elif mode == "sd":
        keys = [f"mp_sd_spawn_{duty}"]
    else:
        group = {"war": "tdm", "arena": "tdm", "oneflag": "ctf", "gtnw": "ctf"}.get(mode, mode)
        keys = [f"mp_{group}_spawn_{team}_start"]
    return next((classes[k] for k in keys if classes.get(k)), [])


@dataclass
class Survey:
    name: str
    groups: dict
    sites: dict

    def inputs(self):
        points = sorted(set(p for spawns in self.groups.values() for p in spawns) | set(self.sites.values()))
        pairs = set()
        for mode in ("tdm", "arena", "dom", "sd", "dd", "sab", "ctf"):
            a, b = [starts(self.groups, mode, side, self.name) for side in ("allies", "axis")]
            for src, dst in product(a, b):
                pairs.add(tuple(sorted((src, dst))))
        return points, [a + b for a, b in sorted(pairs)]

    def measure(self, path: Path):
        positions, checks = self.inputs()
        rows = path.read_text(encoding="ascii").splitlines()
        if not rows or rows[0] != self.name + " placement" or rows[-1] != "done":
            raise ValueError(f"Incomplete or wrong map survey for {self.name}")
        samples = [list(map(int, row.split())) for row in rows[1:-1]]
        if [r[0] for r in samples] != list(range(len(positions) + len(checks))):
            raise ValueError("Incomplete measurements")
        floor = {}
        for pos, (_, z, space, exits, cover, lanes, mask) in zip(positions, samples):
            floor[pos] = dict(height=z/10, space=space, exits=exits, cover=cover,
                              lanes=lanes, mask=mask, delta=round(pos[2] - z/10, 1))
        visibility = {pair: v for pair, (_, v) in zip(checks, samples[len(positions):])}
        return floor, visibility

    def summary(self, path: Path):
        floor, visibility = self.measure(path)
        by_group = {}
        for family, spawns in self.groups.items():
            if not spawns:
                continue
            metrics = [floor[x] for x in spawns]
            by_group[family] = dict(count=len(spawns), unique=len(set(spawns)),
                                    no_exit=sum(m["exits"] == 0 for m in metrics),
                                    no_cover=sum(m["cover"] == 0 for m in metrics),
                                    median_exits=median(m["exits"] for m in metrics),
                                    median_cover=median(m["cover"] for m in metrics))
        opening = {}
        for mode in ("tdm", "dom", "sd", "dd", "sab", "ctf"):
            a, b = [starts(self.groups, mode, side, self.name) for side in ("allies", "axis")]
            visible = [visibility[min(src, dst) + max(src, dst)] for src, dst in product(a, b)]
            opening[mode] = dict(a=len(a), b=len(b), visible=sum(visible), pairs=len(visible),
                                 min_gap=round(min((math.dist(x, y) for x, y in product(a, b)), default=0)))
        return by_group, opening, {key: floor[origin] for key, origin in self.sites.items()}


def project(pos, floor):
    """Approximate placeSpawnpoint's drop. Keep raised surfaces and tunnels apart."""
    data = floor[pos]
    if not -16 < data["delta"] < 135:
        return pos
    return pos[:2] + (round(data["height"]),)


def opening_pairs(survey, floor):
    pairs = set()
    for mode in ("war", "arena", "dom", "sd", "dd", "sab", "ctf"):
        teams = [[project(p, floor) for p in starts(survey.groups, mode, side, survey.name)]
                 for side in ("allies", "axis")]
        for src, dst in product(*teams):
            pairs.add(min(src, dst) + max(src, dst))
    return sorted(pairs)


def read_sight(name, path, pairs):
    lines = path.read_text(encoding="ascii").splitlines()
    if not lines or lines[0] != name + " sight" or lines[-1] != "done" or len(lines) != len(pairs) + 2:
        raise ValueError(f"Incomplete or wrong map sight survey for {name}")
    sight = {}
    for i, line in enumerate(lines[1:-1]):
        index, torso, head = map(int, line.split())
        if index != i or torso not in (0, 1) or head not in (0, 1):
            raise ValueError("Invalid ray sample")
        sight[pairs[i]] = torso + 2 * head
    return sight
