"""Pack four local weapon materials per engine material slot.

The original mesh, bone layout, user interface and every applied camouflage
layer remain separate. Only the opaque base metal and its specular sampler
use the combined addressing. All full-sized BC1 blocks are kept verbatim.
"""

import json
from pathlib import Path
import struct


def layout(weapons):
    """Use complete groups in build order so adding a weapon never shifts older pages."""
    keys = [name for name, (edge, _) in weapons.items() if edge == 1024]
    return {f"bw_sheet_{offset//4:02d}": keys[offset:offset+4]
            for offset in range(0, len(keys) - 3, 4)}


def texture_sizes(textures, pages):
    sizes = dict(textures)
    for page, members in pages.items():
        if len(set(members)) != 4:
            raise ValueError(f"Incomplete page {page}")
        for suffix in ("", "_s"):
            edge, = {sizes.pop(name + suffix) for name in members}
            sizes[page + suffix] = edge * 2
    return sizes


def join_levels(parts, edge, bc1):
    """Rearrange native payloads, preserving the per-weapon mip chains."""
    def rows(size):
        return max(1, size // 4) if bc1 else size

    if len(parts) != 4 or edge < 8 or edge & (edge - 1):
        raise ValueError("Invalid page")
    unit = 8 if bc1 else 4
    fmt = 11 if bc1 else 1
    lengths = [unit * rows(1 << n)**2 for n in range(edge.bit_length())]
    header = struct.pack("<4sIBB3H", b"IWi\x08", 0x100, fmt, 0, edge, edge, 1)
    if any(v[:16] != header or len(v) != 32 + sum(lengths) for v in parts):
        raise ValueError("Incompatible level layout")
    result = bytearray(32)
    offsets = []
    pos = 32
    # The bottom mip is a single texel or block. BC1 levels below 8x8
    # have a single block too. Use one authored fallback at that distance.
    result.extend(parts[0][32:32+unit])
    offsets.append(len(result))
    for level, length in enumerate(lengths):
        if bc1 and level < 2:
            result.extend(parts[0][pos:pos+length])
        else:
            width = rows(1 << level) * unit
            for left, right in ((0, 1), (2, 3)):
                for n in range(pos, pos+length, width):
                    result.extend(parts[left][n:n+width])
                    result.extend(parts[right][n:n+width])
        pos += length
        offsets.insert(0, len(result))
    struct.pack_into("<4sIBB3H4I", result, 0, b"IWi\x08", 0x100, fmt, 0, edge*2, edge*2, 1, *offsets[:4])
    return bytes(result)


def retile(src, weapon, sheet, index):
    """Change this material's UVs without touching the separate paint or reflex surfaces."""
    magic, version, byte_count, length, kind = struct.unpack_from("<4sIII4s", src)
    if (magic, version, byte_count, kind) != (b"glTF", 2, len(src), b"JSON") or index not in range(4):
        raise ValueError("Expected exported GLB")
    glb = json.loads(src[20:20+length])
    body = bytearray(src[20+length:])
    if len(body) != struct.unpack_from("<I", body)[0]+8 or body[4:8] != b"BIN\0":
        raise ValueError("Missing embedded buffer")
    selected = {i for i, v in enumerate(glb["materials"]) if v["name"] == "mc/" + weapon}
    if not selected:
        raise ValueError(f"No {weapon} surface in generated model")
    for n in selected:
        glb["materials"][n]["name"] = "mc/" + sheet
    x, y = index % 2, index // 2
    views = {}
    for mesh in glb["meshes"]:
        for primitive in mesh["primitives"]:
            accessor = glb["accessors"][primitive["attributes"]["TEXCOORD_0"]]
            active = primitive["material"] in selected
            n = accessor["bufferView"]
            if n in views:
                if views[n] != active:
                    raise ValueError("Cannot move a shared finish layer")
                continue
            views[n] = active
            if not active:
                continue
            sub = glb["bufferViews"][n]
            if (accessor["componentType"] != 5126 or accessor["type"] != "VEC2" or
                    accessor.get("byteOffset", 0) or sub.get("byteStride", 8) != 8 or
                    sub["byteLength"] != 8 * accessor["count"] or sub["buffer"] != 0):
                raise ValueError("Unexpected coordinate format")
            start = 8 + sub.get("byteOffset", 0)
            for k in range(start, start+sub["byteLength"], 8):
                u, v = struct.unpack_from("<2f", body, k)
                if not (0 <= u <= 1 and 0 <= v <= 1):
                    raise ValueError(f"{weapon} uses a repeating texture")
                struct.pack_into("<2f", body, k, (x + u) * .5, (y + v) * .5)
    meta = json.dumps(glb, separators=(",", ":")).encode("ascii")
    meta += b" " * (-len(meta) % 4)
    head = struct.pack("<4sIII4s", b"glTF", 2, 20 + len(meta) + len(body), len(meta), b"JSON")
    return head + meta + body


def pack(raw: Path, zone, pages, save):
    """Call only for the fresh, private export, before invoking the linker."""
    for sheet, group in pages.items():
        structure = None
        for n, name in enumerate(group):
            old = "material,mc/" + name
            if zone.count(old) != 1:
                raise ValueError(f"Expected a single {name} export")
            if n:
                zone.remove(old)
            else:
                zone[zone.index(old)] = "material,mc/" + sheet
            mat = json.loads((raw / "materials/mc" / (name + ".json")).read_bytes())
            images = {name: sheet, name + "_s": sheet + "_s"}
            for entry in mat["textures"]:
                entry["image"] = images[entry["image"]]
            if structure is not None and mat != structure:
                raise ValueError("Mismatched surface settings")
            structure = mat
            for prefix in ("viewmodel_", "weapon_"):
                for suffix in ("", "_woodland"):
                    model = raw / "model" / (prefix + name + suffix + ".glb")
                    if suffix and not model.exists():
                        continue
                    if model.resolve() != model.absolute() or model.stat().st_nlink != 1:
                        raise ValueError("Expected a private generated mesh")
                    model.write_bytes(retile(model.read_bytes(), name, sheet, n))
        save(raw / "materials/mc" / (sheet + ".json"), json.dumps(structure, indent=2).encode("ascii"))
        for suffix, width in (("", 1024), ("_s", 512)):
            parts = [(raw / "images" / (name + suffix + ".iwi")).read_bytes() for name in group]
            save(raw / "images" / (sheet + suffix + ".iwi"), join_levels(parts, width, not suffix))
