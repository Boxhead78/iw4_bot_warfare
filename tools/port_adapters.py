"""Build local, map-specific spawn supplements for older IW4x community ports.

Only the operator's installed source metadata is used. Never distribute, commit
or bundle the resulting .ents files with the public mod. The game expects a
complete local entity string rather than an additive list of new spawn points.
"""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


LAYOUTS = json.loads(Path(__file__).with_name("spawn_layouts.json").read_text(encoding="utf-8"))
PORTS = frozenset({
    "mp_bakaara", "mp_summit", "mp_bo2carrier", "mp_bo2paintball",
    "mp_bo2plaza", "mp_box_hjacked", "mp_bo2yemen", "mp_vac_2_snow",
    "mp_winter_bakaara", "mp_seatown_snow", "mp_matmata_new",
}) | frozenset(LAYOUTS)
ENTITY = re.compile(rb"\{[^{}]*\}")
CLASS = re.compile(rb'(?m)^\s*"?classname"?\s+"([^"]+)"')


def matmata_layout(source: bytes, entities: list[tuple[bytes, bytes]]) -> bytes:
    """Local supplemental layout for the TDM/FFA-only Matmata port."""
    if sha256(source).hexdigest() != "ec491c7ac253dd7b85a8df2e2ef2267d5dea81d7055c69c66b6f763de5276287":
        raise ValueError("Check the geometry of this Matmata revision before adding objectives")
    additions = []

    def clone(donor: str, *targets: str):
        found = [data for key, data in entities if key == donor.encode("ascii")]
        if not found:
            raise ValueError(f"No {donor} found in local map")
        for data in found:
            for target in targets:
                additions.append(data.replace(donor.encode("ascii"), target.encode("ascii"), 1))

    def add(name: str, pos: str, kind: str, **fields: str):
        obj = dict(classname=kind, targetname=name, origin=pos, **fields)
        additions.append(("{\n" + "".join(f'"{k}" "{v}"\n' for k, v in obj.items()) + "}").encode("ascii"))

    def model(name: str, pos: str, model_name: str, group: str, **kwargs: str):
        add(name, pos, "script_model", model=model_name, script_gameobjectname=group,
            spawnflags="4", angles="0 90 0", **kwargs)

    clone("mp_tdm_spawn", "mp_dom_spawn")
    for team, duty in (("allies", "attacker"), ("axis", "defender")):
        clone(f"mp_tdm_spawn_{team}_start", f"mp_sab_spawn_{team}_start",
              f"mp_dom_spawn_{team}_start", f"mp_sd_spawn_{duty}")

    # Spread respawns along the protected third of each team's side.
    for key, obj in entities:
        if key != b"mp_tdm_spawn":
            continue
        x, y, _ = map(float, re.search(rb'"origin"\s+"([^"]+)"', obj)[1].split())
        if 9350 < x + y < 11550:
            continue
        side = b"allies" if x + y < 9350 else b"axis"
        additions.append(obj.replace(key, b"mp_sab_spawn_" + side, 1))

    # Chosen from the in-engine floor and player-hull survey. The middle point
    # is within about 40 travel units of equal cost from the two starting areas.
    for i, pos in enumerate(("3160 5800 65", "4200 6640 56", "4560 7760 74"), 1):
        add("flag_descriptor", pos, "script_origin", script_linkname=f"flag{i}",
            script_linkto="flag1 flag3" if i == 2 else "flag2")
    model("sd_bomb", "2840 5360 -4", "mil_tntbomb_mp", "sd")
    model("sab_bomb", "4200 6640 -17", "mil_tntbomb_mp", "sab")
    for i, pos in enumerate(("4160 7080 -20", "5720 6120 -62")):
        model(f"bw_site{i}_auto1", pos, "com_bomb_objective", "bombzone", target=f"bw_site{i}_defuse")
    for i, pos in enumerate(("3240 5320 -6", "5320 7160 -24")):
        model(f"bw_base{i}_auto1", pos, "com_bomb_objective", "sab")
    for i, pos in enumerate(("3640 6040 -2", "3200 7440 15", "4960 5240 7", "4280 7520 -11",
                             "4640 5440 1", "4280 6320 2", "5320 7160 -25", "3800 4880 3")):
        x, y, z = map(int, pos.split())
        model("hq_hardpoint", f"{x} {y} {z + 30}", "com_laptop_2_open", "hq", target=f"bw_hq{i}_base")
        model(f"bw_hq{i}_base", pos, "com_plasticcase_beige_big", "hq")
    return source + b"\n" + b"\n".join(additions)


def spawn_class(key: str) -> bytes:
    if not re.fullmatch(r"mp_(?:tdm|dom|dm|sab|ctf|sd|dd)_spawn(?:_[a-z]+){0,2}", key):
        raise ValueError(f"Unknown spawn family: {key}")
    return key.encode("ascii")


def apply_layout(source: bytes, plan: dict) -> bytes:
    """Apply measured changes to a local entity list of the verified revision only."""
    copies = {spawn_class(k): spawn_class(v) for k, v in plan.get("copy", {}).items()}
    replace = {spawn_class(k) for entry in plan["groups"] for k in entry.get("replace", [])}
    skip = {spawn_class(k): set(indices) for k, indices in plan.get("skip", {}).items()}
    expected = replace | set(copies) | set(copies.values()) | set(skip)
    seen = Counter()
    extra = []

    def update(match):
        obj = match[0]
        cls = CLASS.search(obj)
        if not cls:
            return obj
        key = cls[1]
        index = seen[key]
        seen[key] += 1
        if key in replace or key in copies or index in skip.get(key, ()):
            return b""
        for target, donor in copies.items():
            if key == donor:
                extra.append(obj[:cls.start(1)] + target + obj[cls.end(1):])
        return obj

    data = ENTITY.sub(update, source)
    if not expected.issubset(seen) or any(not ix.issubset(range(seen[k])) or len(ix) == seen[k]
                                          for k, ix in skip.items()):
        raise ValueError("Spawn layout does not match local entity list")
    for entry in plan["groups"]:
        for family in entry.get("replace", []) + entry.get("add", []):
            key = spawn_class(family)
            if not entry["points"] or not seen[key]:
                raise ValueError(f"No points or registered spawn class for {family}")
            for x, y, z, yaw in entry["points"]:
                if not all(type(v) is int and abs(v) < 131072 for v in (x, y, z)) or not 0 <= yaw < 360:
                    raise ValueError("Invalid measured spawn position")
                extra.append(('{\n"classname" "%s"\n"origin" "%d %d %d"\n"angles" "0 %d 0"\n}'
                              % (family, x, y, z, yaw)).encode("ascii"))
    data = data.rstrip() + b"\n" + b"\n".join(extra) + b"\n"
    if plan.get("swap_sab_sites"):
        # The winter Shipment port labels both bomb sites for the team
        # starting at the opposite end. Keep the matching defuse brush with
        # each plant brush. No geometry, flag or spawn is moved.
        pair = {b"allies": b"axis", b"axis": b"allies"}
        sites = Counter()

        def reverse_owner(match):
            key, team = match[1], match[2]
            sites[key.split(b'"')[-1], team] += 1
            return key + pair[team] + b'"'

        data = re.sub(rb'(?m)^(\s*"?targetname"?\s+"sab_bomb_(?:defuse_)?)(axis|allies)"',
                      reverse_owner, data)
        if sites != Counter((prefix, team) for prefix in (b"sab_bomb_", b"sab_bomb_defuse_")
                            for team in pair):
            raise ValueError("Both paired Sabotage sites are required")
    return data


def supplement(original: bytes, name: str = "") -> bytes | None:
    """Add missing families and apply map-specific fixes only to known revisions."""
    source = original.rstrip(b"\0\r\n")
    entities = []
    for obj in ENTITY.findall(source):
        field = CLASS.search(obj)
        if field:
            entities.append((field[1], obj))
    if not entities or entities[0][0] != b"worldspawn":
        raise ValueError("Invalid map metadata")
    if name == "mp_matmata_new":
        return supplement(matmata_layout(source, entities))
    classes = Counter(key for key, _ in entities)
    additions = []
    for team in (b"allies", b"axis"):
        for suffix in (b"", b"_start"):
            donor = b"mp_sab_spawn_" + team + suffix
            target = b"mp_ctf_spawn_" + team + suffix
            if classes[target]:
                continue
            if not classes[donor]:
                raise ValueError(f"No matching spawns for {target!r}")
            for key, obj in entities:
                if key == donor:
                    additions.append(obj.replace(b'"' + key + b'"', b'"' + target + b'"', 1))

    data = source + b"\n" + b"\n".join(additions) + b"\n" if additions else source
    if name in LAYOUTS:
        plan = LAYOUTS[name]
        if plan["revision"] != sha256(source).hexdigest():
            raise ValueError(f"Unverified local entity revision: {name}")
        return apply_layout(data, plan)
    return data if additions else None


def make_local_adapter(fastfile: Path, unlinker: Path, work: Path) -> bytes | None:
    """Use only the IW4x installation's converter, never a tool from a map download."""
    name = fastfile.stem
    if name not in PORTS or fastfile.suffix != ".ff":
        raise ValueError(f"Unrecognized map: {name}")
    work.mkdir(parents=True, exist_ok=False)
    subprocess.run(
        [str(unlinker.resolve(strict=True)), "--skip-obj", "--no-color",
         "--include-assets", "mapents", "-o", str(work.resolve()),
         str(fastfile.resolve(strict=True))],
        check=True, cwd=work, timeout=180,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    candidates = list(work.rglob("*.ents"))
    if len(candidates) != 1 or candidates[0].name not in {
        name + ".d3dbsp.ents", name + ".d3dbsp.d3dbsp.ents"
    }:
        raise ValueError(f"Expected a single entity list for {name}")
    return supplement(candidates[0].read_bytes(), name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Local IW4x installation")
    parser.add_argument("work", type=Path, help="Empty staging directory outside the repository")
    parser.add_argument("names", choices=sorted(PORTS), nargs="+")
    args = parser.parse_args()
    if args.work.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Use a staging directory outside the repository")
    for name in args.names:
        local = make_local_adapter(
            args.game / "usermaps" / name / (name + ".ff"),
            args.game / "Unlinker.exe", args.work / "input" / name,
        )
        if local is not None:
            output = args.work / "maps/mp" / (name + ".d3dbsp.ents")
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as file:
                file.write(local)
            print(f"Prepared local spawn data for {name}")


if __name__ == "__main__":
    main()
