"""Build local, map-specific spawn supplements for older IW4x community ports.

Only the operator's installed source metadata is used. Never distribute, commit
or bundle the resulting .ents files with the public mod. The game expects a
complete local entity string rather than an additive list of new spawn points.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess


PORTS = frozenset({
    "mp_bakaara", "mp_summit", "mp_bo2carrier", "mp_bo2paintball",
    "mp_bo2plaza", "mp_box_hjacked", "mp_bo2yemen", "mp_vac_2_snow",
    "mp_winter_bakaara", "mp_seatown_snow",
})
ENTITY = re.compile(rb"\{[^{}]*\}")
CLASS = re.compile(rb'(?m)^\s*"?classname"?\s+"([^"]+)"')


def supplement(original: bytes) -> bytes | None:
    """Copy missing spawn families, preserving every authored spawn and angle."""
    source = original.rstrip(b"\0\r\n")
    entities = []
    for obj in ENTITY.findall(source):
        field = CLASS.search(obj)
        if field:
            entities.append((field[1], obj))
    if not entities or entities[0][0] != b"worldspawn":
        raise ValueError("Invalid map metadata")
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
            for name, obj in entities:
                if name == donor:
                    additions.append(obj.replace(b'"' + name + b'"', b'"' + target + b'"', 1))

    if not additions:
        return None
    return source + b"\n" + b"\n".join(additions) + b"\n"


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
    return supplement(candidates[0].read_bytes())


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
