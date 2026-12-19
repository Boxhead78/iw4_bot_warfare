"""Walk real Bot Warfare routes in the private LAN runner without teleporting."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import random
import re
from report import audit, complete_navigation
from routes import Network
import run_matrix


def waypoints(path: Path, seed=1403, radius=48, select=None):
    net = Network(path)
    indices = list(range(len(net.nodes))) if select is None else list(select)
    if not indices or any(i < 0 or i >= len(net.nodes) for i in indices):
        raise ValueError(f"Unknown or empty waypoint selection for {path.name}")
    random.Random(seed).shuffle(indices)
    return [(f"wp{i}", *net.nodes[i].pos, radius) for i in indices]


def encode(rows):
    parts = []
    for label, x, y, z, radius in rows:
        if not re.fullmatch(r"[a-z0-9_]{1,36}", label) or not 1 <= radius <= 180:
            raise ValueError(f"Invalid order: {label}")
        parts.append(f"{label} {round(x)} {round(y)} {round(z)} {int(radius)};")
    if len(parts) == 0 or len(parts) > 200 or sum(map(len, parts)) > 5700:
        raise ValueError("Invalid batch size. Split the walk orders into smaller batches.")
    return "".join(parts)


def batches(rows, length=175):
    if not 1 <= length <= 200:
        raise ValueError("Invalid batch size")
    batch = []
    length_used = 0
    for row in rows:
        size = len(encode([row]))
        if len(batch) == length or length_used + size > 5700:
            yield batch
            batch, length_used = [], 0
        batch.append(row)
        length_used += size
    if batch:
        yield batch


def edge_orders(net, pairs):
    """Always use an existing direction and approach the source on foot."""
    for a, b in pairs:
        if not 0 <= a < len(net.nodes) or b not in net.nodes[a].links or a == b:
            raise ValueError(f"No directed connection {a} -> {b}")
        yield (f"edge_{a}_{b}", *net.nodes[a].pos, 32)


def walk(root, port, name, dest, rows, *, bots=14, speed=4, config=None, exits=False, edges=False):
    if not 2 <= bots <= 18 or not 1 <= speed <= 6:
        raise ValueError("Use 2 to 18 bots and speed 1 to 6")
    if dest.exists():
        raise FileExistsError(dest)
    run_matrix.check_lab(root, walking=True)
    orders = encode(rows)
    queue = root / "mods/mp_bots/scriptdata/bw_walk_queue.txt"
    params = {k: 0 for k in (
        "bots_play_fire", "bots_play_knife", "bots_play_nade", "bots_play_killstreak",
        "bots_play_turrets", "bots_play_obj", "bots_play_camp", "bots_play_target_other",
        "bots_play_take_carepackages", "bots_play_airstreak_avoidance", "bots_play_jumpdrop",
        "scr_war_scorelimit", "scr_war_timelimit")}
    params.update(bw_walk_queue=1, bw_walk_test=1, bw_spawn_check=1)
    if edges:
        if exits or not all(re.fullmatch(r"edge_[0-9]+_[0-9]+", row[0]) for row in rows):
            raise ValueError("An edge order must contain two indices")
        net = Network(root / f"mods/mp_bots/scriptdata/waypoints/{name}_wp.csv")
        checked = edge_orders(net, (tuple(map(int, row[0].split("_")[1:])) for row in rows))
        if encode(checked) != orders:
            raise ValueError("Start point differs from the graph")
        params["bw_edge_test"] = 1
    if exits:
        if not all(re.fullmatch(r"pad_[0-9]+_[0-9]+", row[0]) for row in rows):
            raise ValueError("Spawn orders need pad_<exit waypoint>_<trial> labels")
        n = run_matrix.waypoint_count(root / f"mods/mp_bots/scriptdata/waypoints/{name}_wp.csv")
        if any(int(row[0].split("_")[1]) >= n for row in rows):
            raise ValueError("Invalid exit waypoint")
        params.update(bw_exit_test=1, scr_war_playerrespawndelay=0, scr_war_waverespawndelay=0)
    with queue.open("x", encoding="ascii") as output:
        output.write(orders)
    try:
        info = run_matrix.play(root, port, name, "war", dest, bots=bots, speed=speed,
                               limit=max(320, len(rows) * 9), config=config, overrides=params)
    finally:
        if queue.is_file() and not queue.is_symlink() and queue.read_text("ascii") == orders:
            if dest.is_dir() and not (dest / "walk.txt").exists():
                queue.rename(dest / "walk.txt")
            elif not dest.exists():
                queue.unlink()
    lines = [r for r in audit(dest / "audit.log") if r[:2] == [name, "war"]]
    result = [r for r in lines if r[3] == "walk"]
    expected = Counter(r[0] for r in rows)
    if edges and Counter(r[4] for r in lines if r[3] == "segment") != expected:
        raise ValueError(f"Incomplete directed link exercise in {dest}")
    if (info["status"] != "walked" or not complete_navigation(lines, info.get("expected_waypoints"))
            or Counter(r[4] for r in result) != expected
            or not any(r[3:5] == ["walk_done", str(len(rows))] for r in lines)):
        raise ValueError(f"Incomplete walk in {dest}: {info['status']}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("maps", nargs="+")
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--orders", type=Path, help="Local JSON map of [id, x, y, z, radius] rows")
    choices.add_argument("--edges", type=Path, help="Local JSON mapping map IDs to [from, to] pairs")
    parser.add_argument("--seed", type=int, default=1403)
    parser.add_argument("--bots", type=int, default=14)
    parser.add_argument("--speed", type=int, default=4)
    parser.add_argument("--port", type=int, default=29815)
    args = parser.parse_args()
    custom = json.loads(args.orders.read_text(encoding="utf-8")) if args.orders else None
    pairs = json.loads(args.edges.read_text(encoding="utf-8")) if args.edges else None
    for name in args.maps:
        if not re.fullmatch(r"mp_[a-z0-9_]+", name):
            parser.error("Invalid map name")
        csv = args.root / f"mods/mp_bots/scriptdata/waypoints/{name}_wp.csv"
        orders = custom[name] if custom else waypoints(csv, args.seed)
        if pairs is not None:
            orders = list(edge_orders(Network(csv), pairs[name]))
        for i, batch in enumerate(batches(orders)):
            dest = args.output / name / str(i)
            rows = walk(args.root, args.port, name, dest, batch, bots=args.bots, speed=args.speed,
                        edges=pairs is not None)
            failed = [r[4] for r in rows if r[5] != "reached"]
            if pairs is not None:
                failed = [r[4] for r in audit(dest / "audit.log")
                          if r[3] == "segment" and r[5] != "crossed"]
            print(name, i, len(rows), "missed", failed, flush=True)


if __name__ == "__main__":
    main()
