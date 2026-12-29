"""Check which weapon surfaces each mounted hideTags selection suppresses."""

from __future__ import annotations

import argparse
import json
import re
import struct
import zipfile
from pathlib import Path


def sections(data: bytes):
    """Read the dense, single-skin GLBs produced by the armory tools."""
    magic, version, size, metadata, kind = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, kind) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Invalid armory GLB header")
    doc = json.loads(data[20 : 20 + metadata])
    start = 28 + metadata
    if struct.unpack_from("<I4s", data, start - 8) != (len(data) - start, b"BIN\0"):
        raise ValueError("Missing or incomplete model buffer")
    if len(doc["skins"]) != 1 or len(doc["buffers"]) != 1:
        raise ValueError("Expected one skinned weapon")
    names = [doc["nodes"][i]["name"] for i in doc["skins"][0]["joints"]]

    def array(index, kind, code):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        shape = struct.Struct("<" + code)
        if (
            view["buffer"] != 0
            or "sparse" in a
            or a.get("normalized")
            or a["type"] != kind
            or a["componentType"] != {"H": 5123, "f": 5126}[code[-1]]
            or view.get("byteStride", shape.size) != shape.size
        ):
            raise ValueError("Unsupported weapon accessor")
        offset = a.get("byteOffset", 0)
        first = start + view.get("byteOffset", 0) + offset
        n = shape.size * a["count"]
        if first < start or n <= 0 or first + n > len(data) or offset < 0 or offset + n > view["byteLength"]:
            raise ValueError("Outside vertex buffer")
        return list(shape.iter_unpack(memoryview(data)[first : first + n]))

    for mesh in doc["meshes"]:
        for piece in mesh["primitives"]:
            attributes = piece["attributes"]
            slots = array(attributes["JOINTS_0"], "VEC4", "4H")
            weights = array(attributes["WEIGHTS_0"], "VEC4", "4f")
            indices = array(piece["indices"], "SCALAR", "H")
            if len(slots) != len(weights) or len(indices) % 3 or piece.get("mode", 4) != 4:
                raise ValueError("Incomplete surface")
            used = set()
            for (v,) in set(indices):
                tags = {names[i] for i, w in zip(slots[v], weights[v], strict=True) if w > 0}
                if not tags:
                    raise ValueError("Unbound vertex")
                used.update(tags)
            yield doc["materials"][piece["material"]]["name"], frozenset(used)


def conflicts(pieces, hidden):
    """A hidden joint suppresses the entire IW4 surface, including unrelated parts."""
    count = 0
    for material, joints in pieces:
        off = joints & hidden
        if not off:
            count += 1
        elif joints - off:
            yield material, sorted(off), sorted(joints - off)
    if not count:
        yield "<whole model>", sorted(hidden), []


def choices(arsenal, *, all_models=False):
    masks = {}
    with zipfile.ZipFile(arsenal) as catalog:
        for record in catalog.infolist():
            if not record.filename.startswith("weapons/mp/") or record.is_dir():
                continue
            fields = catalog.read(record).decode("latin1").split("\\")
            if len(fields) % 2 == 0 and not fields[-1]:
                fields.pop()
            if fields[0] != "WEAPONFILE" or len(fields) % 2 != 1:
                raise ValueError(f"{record.filename}: invalid weapon definition")
            w = dict(zip(fields[1::2], fields[2::2], strict=True))
            mask = frozenset(w.get("hideTags", "").split())
            for slot, key in w.items():
                if slot not in ("gunModel", "worldModel") and not (
                    all_models and re.fullmatch(r"(?:gunModel|worldModel)[1-9][0-9]*", slot)
                ):
                    continue
                if key:
                    masks.setdefault(key, {}).setdefault(mask, record.filename)
    return masks


def audit(folder: Path, arsenal: Path):
    masks = choices(arsenal)
    scanned = 0
    checked = 0
    issues = []
    for path in sorted(folder.glob("*.glb")):
        name = path.stem
        targets = masks.get(name.removesuffix("_woodland"))
        if not targets:
            continue
        pieces = list(sections(path.read_bytes()))
        scanned += 1
        for hidden, variant in targets.items():
            checked += 1
            issues.extend((name, variant, *g) for g in conflicts(pieces, hidden))
    if not scanned:
        raise ValueError("No matching weapon models")
    return scanned, checked, issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", type=Path)
    parser.add_argument("arsenal", type=Path)
    args = parser.parse_args()
    models, selections, failures = audit(args.models, args.arsenal)
    print(f"{models} models, {selections} model and mask combinations, {len(failures)} conflicts")
    for model, weapon, material, hidden, visible in failures[:20]:
        print(model, weapon, material, "hidden", *hidden, "visible", *visible)
    raise SystemExit(int(bool(failures)))
