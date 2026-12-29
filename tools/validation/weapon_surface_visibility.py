"""Verify weapon hideTags against the linked IW4 surfaces and their bone masks.

OAT may combine primitives that use the same material. Testing only the GLB
can miss a mixed surface in the final zone. This reader accepts the armory's
single-LOD 32-bit layout and rejects unsupported layouts rather than skipping
a model. The seven derived finishes share the Woodland geometry. Check their
reference groups and apply each finish's own selection to that geometry.
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_local
from validation.check_model_surfaces import choices, conflicts

MODEL = re.compile(rb"((?:viewmodel|weapon)_bw_[a-z0-9_]+)\0")
FINISH = re.compile(r"_(?:desert|arctic|digital|red_urban|blue_tiger|red_tiger|orange_fall)$")
INLINE = b"\xff" * 4
MODEL_SIZE = 304
SURFACE_SIZE = 64


def joints(raw: bytes) -> list[str]:
    """Resolve the script-string indices referenced by XModel.boneNames."""
    n, strings, count, entries = struct.unpack_from("<IiIi", raw, 40)
    if not (1 < n <= 65536 and count and strings == entries == -1):
        raise ValueError("Unsupported IW4 asset or script-string table")
    start = 56 + 4 * n
    if start > len(raw):
        raise ValueError("Incomplete script-string table")
    result = []
    for (ref,) in struct.iter_unpack("<i", raw[56:start]):
        if not ref:
            result.append("")
            continue
        if ref != -1:
            raise ValueError("Unexpected shared script string")
        end = raw.index(0, start)
        result.append(raw[start:end].decode("ascii"))
        start = end + 1
    return result


def direct(raw: bytes, pos: int, header: bytes, table: list[str]):
    """Read the explicit bone names and all LOD 0 XSurface.partBits."""
    bones, roots, count = header[4:7]
    if not (
        0 < roots <= bones <= 192
        and count
        and header[36:64] == INLINE * 7
        and struct.unpack_from("<HHi", header, 68) == (count, 0, -2)
    ):
        raise ValueError("Unsupported XModel or LOD")
    ids = struct.unpack_from(f"<{bones}H", raw, pos)
    if any(i >= len(table) or not table[i] for i in ids) or len(set(ids)) != bones:
        raise ValueError("Missing or repeated joint")
    # Per bone: script string, part class, base matrix. Per child: parent, quaternion, translation.
    offset = pos + 35 * bones + 21 * (bones - roots)
    if any(ref <= 0 for ref in struct.unpack_from(f"<{count}i", raw, offset)):
        raise ValueError("Expected references to preloaded materials")
    offset += 4 * count
    if struct.unpack_from("<iiH", raw, offset) != (-1, -1, count):
        raise ValueError("Invalid XModelSurfs")
    end = raw.index(0, offset + 36) + 1
    if end + count * SURFACE_SIZE > len(raw):
        raise ValueError("Truncated surface headers")
    pieces = []
    for i in range(count):
        surface = end + i * SURFACE_SIZE
        vertices, triangles = struct.unpack_from("<HH", raw, surface + 2)
        words = struct.unpack_from("<6I", raw, surface + 40)
        # IW4 numbers bones from the high bit of each little-endian 32-bit word.
        indices = [32 * k + b for k, word in enumerate(words) for b in range(32) if word & (1 << (31 - b))]
        if not vertices or not triangles or not indices or indices[-1] >= bones:
            raise ValueError(f"Invalid surface or bone mask at index {i}")
        pieces.append((f"surface {i}", frozenset(table[ids[j]] for j in indices)))
    return pieces


def models(raw: bytes, names: set[str]):
    """Validate all requested model records and the shared finish families."""
    try:
        table = joints(raw)
    except struct.error as error:
        raise ValueError("Incomplete IW4 asset table") from error
    records = {}
    for match in MODEL.finditer(raw):
        name = match[1].decode("ascii")
        if name not in names or match.start() < MODEL_SIZE:
            continue
        header = raw[match.start() - MODEL_SIZE : match.start()]
        if header[:4] != INLINE:
            continue
        if name in records:
            raise ValueError(f"Ambiguous XModel {name}")
        records[name] = header, match.end()
    missing = names - records.keys()
    if missing:
        raise ValueError(f"Missing XModel {min(missing)}")

    parts = {}
    for name, (h, offset) in records.items():
        if h[36:40] == INLINE:
            try:
                parts[name] = direct(raw, offset, h, table)
            except (ValueError, struct.error) as error:
                raise ValueError(f"{name} has invalid geometry ({error})") from error

    direct_count = len(parts)
    references, families = {}, {}
    for name in sorted(names - parts.keys()):
        h = records[name][0]
        carrier = FINISH.sub("_woodland", name)
        if carrier == name or carrier not in parts:
            raise ValueError(f"Missing explicit Woodland carrier for {name}")
        other = records[carrier][0]
        key = struct.unpack_from("<6I", h, 36) + struct.unpack_from("<I", h, 72)
        if (
            h[:36] != other[:36]
            or h[60:72] != other[60:72]
            or h[76:] != other[76:]
            or any(ptr >> 28 != 3 for ptr in key)
            or references.setdefault(carrier, key) != key
            or families.setdefault(key, carrier) != carrier
        ):
            raise ValueError(f"Inconsistent shared geometry for {name}")
        parts[name] = parts[carrier]
    return parts, direct_count


def audit(zone: Path, arsenal: Path):
    masks = {
        name: states
        for name, states in choices(arsenal, all_models=True).items()
        if name.startswith(("viewmodel_bw_", "weapon_bw_"))
    }
    if not masks:
        raise ValueError("No matching weapon models")
    parts, direct_count = models(field_local.payload(zone.read_bytes()), set(masks))
    issues = []
    checks = 0
    for name, states in masks.items():
        for hidden, variant in states.items():
            checks += 1
            issues.extend((name, variant, *problem) for problem in conflicts(parts[name], hidden))
    return direct_count, len(masks) - direct_count, checks, issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zone", type=Path)
    parser.add_argument("arsenal", type=Path)
    args = parser.parse_args()
    explicit, shared, checks, failures = audit(args.zone, args.arsenal)
    print(f"{explicit} explicit models, {shared} shared finishes, {checks} checks, {len(failures)} conflicts")
    for model, weapon, surface, hidden, visible in failures[:20]:
        print(model, weapon, surface, "hidden", *hidden, "visible", *visible)
    raise SystemExit(int(bool(failures)))
