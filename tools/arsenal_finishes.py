"""Independent, tileable multiplayer finishes and shared IW4 model skins.

Model slots are in camoTable order. The progression list deliberately has
a different order. Only the broad exterior parts of our own meshes receive
a second coating. The sights, screws, ejection port and controls keep their
original surface and contrast. No image from an installed game is exported.
"""
import json
import struct

SLOTS = ("woodland", "desert", "arctic", "digital", "red_urban", "red_tiger", "blue_tiger", "orange_fall")
ORDER = (0, 2, 3, 1, 4, 5, 7, 6, 8)
TARGETS = (0, 5, 0, 0, 15, 30, 150, 75, 250)
LABELS = ("None", "Woodland", "Desert", "Arctic", "Digital", "Urban", "Red Tiger", "Blue Tiger", "Fall")
EDGE = 512
PAINT = {"bw_paint_" + s: EDGE for s in SLOTS}
COAT = {
    "bw_acr68": {"tawny", "plait", "blonde"},
    "bw_m14classic": {"linseed", "early", "heartwood"},
    "bw_m21classic": {"linseed", "early", "heartwood", "brunette"},
    "bw_m14ebr": {"drab", "aged", "smith"},
    "bw_falauto": {"parker", "night", "oxide", "gunbelt"},
    "bw_m4commando": {"night", "parker", "oxide"},
    "bw_m4classic": {"night", "parker", "oxide"},
    "bw_m16classic": {"night", "parker", "oxide"},
    "bw_famasauto": {"tufnol", "graphite", "blanch", "sling"},
    "bw_augrifle": {"moss", "evergreen", "tufnol"},
    "bw_tavorcqb": {"keel", "khaki", "graphite", "blanch"},
    "bw_vectorfast": {"polymer", "phosphor", "frame", "blueblack"},
    "bw_fulluzi": {"stamped", "ironoxide", "phosphor", "blueblack"},
    "bw_mp5compact": {"blueblack", "ebonite", "phosphor", "slab"},
    "bw_scar30": {"tanned", "loam", "marl"},
    "bw_scar556": {"river", "clasp", "graphite"},
    "bw_rpk": {"graphite", "enamel", "lacquer", "walnut"},
    "bw_hk21": {"parker", "enamel", "graphite", "ash"},
    "bw_hamr": {"field", "sandcoat", "graphite", "jasper"},
    "bw_stoner63": {"parker", "enamel", "graphite", "stipple"},
    "bw_mg36": {"enamel", "graphite", "parker", "carbon"},
    "bw_qbb": {"parker", "carbon", "enamel", "stipple"},
    "bw_m60": {"hardcoat", "oxidized", "blackpoly", "matt"},
    "bw_pkp": {"matt", "blackpoly", "alloyblack", "oxidized"},
    "bw_mk46": {"hardcoat", "matt", "blackpoly", "oxidized"},
    "bw_mk48": {"hardcoat", "bronze", "matt", "greenpoly"},
    "bw_lsat": {"hardcoat", "coyote", "sunbleach", "blackpoly"},
    "bw_ballista": {"dune", "bark", "khaki", "granite"},
    "bw_msr": {"khaki", "bark", "sable", "granite"},
    "bw_psg1": {"graphite", "blasted", "granite"},
    "bw_rsass": {"khaki", "dune", "granite", "graphite"},
    "bw_as50": {"granite", "blasted", "graphite"},
    "bw_xpr50": {"bark", "sable", "granite", "blasted"},
    "bw_dsr50": {"granite", "bark", "dune", "khaki"},
    "bw_svuas": {"spruce", "sable", "blasted", "granite"},
    "bw_enfield": {"evergreen", "forest", "jasper", "brushed"},
    "bw_type25": {"field", "clay", "jasper", "umber"},
    "bw_smr": {"keel", "carbon", "brushed", "jasper"},
    "bw_fad": {"field", "carbon", "jasper", "resin"},
    "bw_type95": {"keel", "magwell", "brushed", "carbon"},
    "bw_g11": {"forest", "jasper", "graphite", "resin"},
    "bw_galil": {"graphite", "brushed", "umber", "carbon"},
    "bw_an94": {"keel", "jasper", "brushed", "nylon"},
    "bw_cm901": {"jasper", "field", "clay", "brushed"},
    "bw_m27": {"brushed", "graphite", "carbon", "jasper"},
    "bw_swat556": {"jasper", "carbon", "brushed", "magwell"},
    "bw_m8a1": {"jasper", "field", "graphite", "resin"},
    "bw_pdw57": {"palm", "graphite", "clay", "carbon", "slab"},
    "bw_chicom": {"frame", "groove", "carbon", "resin", "slab"},
    "bw_mpl": {"parker", "blacked", "oil"},
    "bw_kiparis": {"tex", "parker", "resin"},
    "bw_spectre": {"blacked", "parker", "resin"},
    "bw_evo": {"frame", "groove", "slab"},
    "bw_pp90m1": {"parker", "resin", "slate"},
    "bw_mp7": {"polymer", "frame", "groove", "trim"},
    "bw_pm9": {"kiln", "chestnut", "pressed", "zinc"},
    "bw_mac11": {"stamped", "oxide", "pressed", "deep"},
    "bw_pm63": {"zinc", "pressed", "trim", "chestnut"},
    "bw_msmc": {"dune", "earth", "stamped", "frame"},
    "bw_l118a": {"sand", "loam", "ceramic", "blued"},
    "bw_l96a1": {"moss", "grip", "ceramic", "blued"},
    "bw_r700": {"stock", "olive", "forest", "blued", "enamel"},
    "bw_m60e4": {"slate", "shadow", "phosphate", "anodized"},
    "bw_m249saw": {"olive", "forest", "phosphate", "slate", "anodized"},
    "bw_g3": {"forest", "olive", "slate", "panel", "blued"},
    "bw_g36c": {"basalt", "pebble", "panel", "rim"},
    "bw_mp44": {"oak", "brunette", "slate", "oil", "walnut"},
    "bw_skorpion": {"oil", "slate", "deep", "walnut", "brunette"},
}
# Low-light reflection, mid-tone, field and accent in display space.
COLORS = {
    "woodland": ((36, 36, 29), (78, 64, 46), (84, 94, 60), (138, 128, 88)),
    "desert": ((74, 57, 48), (128, 98, 70), (173, 146, 105), (203, 185, 143)),
    "arctic": ((56, 61, 64), (107, 118, 124), (163, 172, 172), (207, 209, 201)),
    "digital": ((48, 52, 48), (93, 92, 75), (128, 131, 109), (159, 154, 129)),
    "red_urban": ((35, 38, 40), (125, 44, 37), (85, 88, 85), (160, 157, 145)),
    "red_tiger": ((24, 23, 24), (53, 42, 42), (157, 34, 30), (189, 57, 41)),
    "blue_tiger": ((21, 28, 36), (40, 54, 72), (45, 93, 165), (82, 133, 186)),
    "orange_fall": ((48, 39, 29), (96, 56, 28), (165, 80, 31), (191, 131, 64)),
}


def coat_uv(point, normal):
    """Box projection, chosen once per face so every side keeps its grain."""
    x, y, z = point
    nx, ny, nz = map(abs, normal)
    if nx > max(ny, nz):
        u, v = y + 3.8, z
    elif nz > ny:
        u, v = x, y + 2.4
    else:
        u, v = x, z
    return (u/10.4 + .382, v/10.4 + .483)


def color_map(ref):
    """Build the periodic pigment, grain and mip chain directly for the game."""
    import numpy as np
    # Fixed seeds and whole-period lattices keep the seam and the build stable.
    rng = np.random.default_rng(1907 + SLOTS.index(ref)*89)
    y, x = np.indices((EDGE, EDGE), dtype=np.float64) / EDGE

    def grain(u, v, sx, sy):
        grid = rng.uniform(-1, 1, (sy, sx))
        tx, ty = u*sx, v*sy
        nx, ny = np.floor(tx).astype(np.int32), np.floor(ty).astype(np.int32)
        a, b = tx-nx, ty-ny
        a, b = a*a*(3-2*a), b*b*(3-2*b)
        low = grid[ny % sy, nx % sx]*(1-a) + grid[ny % sy, (nx+1) % sx]*a
        high = grid[(ny+1) % sy, nx % sx]*(1-a) + grid[(ny+1) % sy, (nx+1) % sx]*a
        return low*(1-b) + high*b

    if ref in ("digital", "red_urban"):
        step = 88 if ref == "digital" else 60
        u, v = np.floor(x*step)/step, np.floor(y*step)/step
        value = grain(u, v, 9, 9) + 0.6*grain(u, v, 21, 22) + 0.36*grain(u, v, step, step)
        index = np.digitize(value, (-.56, -.13, .33))
    elif ref.endswith("_tiger"):
        # Long broken strokes with narrow black fingers and short forks.
        v = y + .048*grain(x, y, 4, 3) + .019*grain(x, y, 13, 9) + .006*grain(x, y, 39, 17)
        value = grain(x, v, 5, 24) + .43*grain(x, v, 7, 54) + .077*grain(x, v, 38, 86)
        index = np.digitize(value, (-.24, -.024, .62))
    else:
        sharp = ref == "orange_fall"
        side = 13 if sharp else 7
        u = x + .039*grain(x, y, 9, 6) + .012*grain(x, y, 21, 18)
        v = y + .055*grain(x, y, 6, 9) + .01*grain(x, y, 19, 23)
        a = grain(u, v, side, side+2) + .24*grain(u, v, 32, 27)
        b = grain(u, v, side+4, side+5) + .29*grain(u, v, 30, 36)
        index = np.where(a > .57, 0, np.where(b < -.34, 1, np.where(a > -.18, 2, 3)))
        if sharp:
            index = np.where(grain(x, y, 54, 64) > .71, 3, index)
    pigment = np.array(COLORS[ref], dtype=np.float64)[index]
    flecks = rng.normal(0, 4.2, (EDGE, EDGE))
    weather = 7*grain(x, y, 28, 24) + 3*grain(x, y, 14, 127) + flecks
    weather += np.where(grain(x, y, 63, 81) > .87, 14, 0)
    # Keep bright surfaces legible under the desert maps' direct sunlight.
    # Along the length of the receiver add short, broken wear marks.
    scuffs = grain(x, y, 16, 245) * grain(x, y, 9, 17)
    weather += np.where(scuffs > .58, 18, np.where(scuffs < -.51, -14, 0))
    scale = .79 if ref in ("orange_fall", "arctic", "desert") else .87
    rgb = np.clip(np.rint(pigment * scale + weather[:, :, None]), 0, 255).astype(np.uint8)
    block = np.full((EDGE, EDGE, 4), 255, dtype=np.uint8)
    block[:, :, :3] = rgb[:, :, ::-1]
    levels = []
    n = EDGE
    while n:
        levels.append(block.tobytes())
        n //= 2
        if n:
            block = ((block.reshape(n, 2, n, 2, 4).sum(axis=(1, 3)) + 2)//4).astype(np.uint8)
    offsets = [32 + sum(map(len, levels[i:])) for i in range(4)]
    header = struct.pack("<4sIBB3H4I", b"IWi\x08", 0x100, 1, 0, EDGE, EDGE, 1, *offsets)
    return header + b"".join(reversed(levels))


def materials(raw, zone):
    import strike_assets as assets
    for ref in SLOTS:
        name = "bw_paint_" + ref
        texture = assets.compressed_albedo(color_map(ref), EDGE)
        assets.save(raw / "images" / (name + ".iwi"), texture)
        material = assets.field_material(name)
        assets.save(raw / "materials/mc" / (name + ".json"), json.dumps(material, indent=2).encode("ascii"))
        zone.append("material,mc/" + name)


def register(raw, zone, name):
    """Reuse the painted mesh for all eight colorways on each weapon."""
    from strike_assets import save
    if name not in COAT:
        return
    for stem in ("viewmodel_", "weapon_"):
        source = stem + name + "_woodland"
        if not (raw / "xmodel" / (source + ".json")).is_file():
            raise ValueError("Missing paint surfaces for " + name)
        zone.append("xmodel," + source)
        for ref in SLOTS[1:]:
            label = stem + name + "_" + ref
            doc = dict(_type="xmodel", _version=2, _game="iw4",
                       fieldFinish=dict(source=source, material="mc/bw_paint_" + ref))
            save(raw / "xmodel" / (label + ".json"), json.dumps(doc, indent=2).encode("ascii"))
            zone.append("xmodel," + label)
