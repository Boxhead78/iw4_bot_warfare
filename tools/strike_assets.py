"""Compile original strike package artwork for IW4. No stock texture inputs.

The atlas remains the source of truth. FFmpeg reads its subresources as
BGRA pixels. The game expects a separate non-streaming IWi 8 for every
menu material, with the original alpha preserved at import.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import os
import sys
import struct
import subprocess
import zipfile

import strike_distribution as distribution
import strike_contacts
import strike_radio

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "strike"
ATLASES = {
    "package": ("ims strafe overwatch reaper assaultdrone jugger osprey vest "
                "trap sam recon advanced remote escort reconarmor moab").split(),
    "operations": ("rcxd napalm mortar valkyrie dogs gunship hunter guardian "
                   "hellstorm deathmachine warmachine dragonfire stealthhelo swarm").split(),
    "specialist": ("paint", "marksman"),
}
ICONS = {key: "bw_badge_" + key for names in ATLASES.values() for key in names}


def material(name):
    """Single 2D color map with ordinary alpha compositing and clamped edges."""
    sample = dict(filter="linear", mipMap="disabled", clampU=True, clampV=True, clampW=True)
    state = dict(alphaTest="disabled", blendOpAlpha="disabled", blendOpRgb="add",
                 colorWriteAlpha=True, colorWriteRgb=True, cullFace="none",
                 depthTest="disabled", depthWrite=False, dstBlendAlpha="zero", dstBlendRgb="invsrcalpha",
                 gammaWrite=False, polygonOffset="offset0", polymodeLine=False,
                 srcBlendAlpha="one", srcBlendRgb="srcalpha")
    return dict(_game="iw4", _type="material", _version=1, cameraRegion="none", constants=[],
                gameFlags=[], sortKey=34, stateBits=[state], stateBitsEntry=[-1]*4 + [0] + [-1]*43,
                stateFlags=3, surfaceTypeBits=0, techniqueSet="2d", textureAtlas=dict(columns=1, rows=1),
                textures=[dict(image=name, name="colorMap", samplerState=sample, semantic="colorMap")])


# These material definitions only exist while ui_mp is loaded. On joining
# a match IW4x drops that zone. Mount bindings to the installed images so
# the same stock controls work in both contexts, including stock macros.
# Each value gives image name, width, height and IWi pixel format.
MENU_BINDINGS = {
    "popup_button_selection_bar_short": ("mw2_popup_selection_bar_short", 504, 30, 3),
    "ks_button_selection_bar": ("mw2_ks_selection_bar", 330, 30, 3),
    "specialty_new": ("specialty_new", 64, 32, 13),
    "specialty_locked": ("specialty_locked", 64, 32, 13),
    "ks_button_check_bg": ("mw2_ks_check_bg", 30, 30, 3),
    "ks_button_check_fg": ("mw2_ks_check_fg", 30, 30, 1),
    "ks_button_check_locked": ("mw2_ks_check_locked", 30, 30, 1),
    "gradient_inset_rect": ("gradient_inset_rect", 128, 128, 3),
}


def binding(key):
    """Describe an external IWi to the linker without packaging its pixels."""
    name, width, height, fmt = MENU_BINDINGS[key]
    config = material(name)
    flags = 0x173
    stride = {1: 4, 3: 2, 13: 1}[fmt]
    sizes = [32 + width * height * stride] * 4
    if key == "gradient_inset_rect":
        config["textures"][0]["samplerState"].update(filter="aniso4x", mipMap="linear")
        flags = 0x171
        sizes = [32 + stride * sum(4**i for i in range(width.bit_length() - k)) for k in range(4)]
    header = struct.pack("<4sIBB3H4I", b"IWi\x08", flags, fmt, 0, width, height, 1, *sizes)
    return config, header + bytes(sizes[0] - len(header))


def bind_menu(raw, zone):
    # The linker needs dimension and sampler metadata. All build-time
    # stand-ins are empty and excluded by package()'s explicit file list.
    for key, (name, *_) in MENU_BINDINGS.items():
        spec, blank = binding(key)
        save(raw / "images" / (name + ".iwi"), blank)
        save(raw / "materials" / (key + ".json"), json.dumps(spec, indent=2).encode("ascii"))
        zone.append("material," + key)


def field_material(name, metal=False, surface=0):
    """Lit, depth-writing model surface with a shadow pass and no alpha test."""
    sample = dict(filter="aniso4x", mipMap="linear", clampU=False, clampV=False, clampW=False)
    depth = dict(alphaTest="disabled", blendOpAlpha="disabled", blendOpRgb="disabled",
                 colorWriteAlpha=False, colorWriteRgb=False, cullFace="back", depthTest="less_equal",
                 depthWrite=True, dstBlendAlpha="zero", dstBlendRgb="zero", gammaWrite=False,
                 polygonOffset="offset0", polymodeLine=False, srcBlendAlpha="one", srcBlendRgb="one")
    visible = dict(depth, colorWriteAlpha=True, colorWriteRgb=True)
    lit = dict(visible, gammaWrite=True)
    light = dict(lit, blendOpRgb="add", depthTest="equal", depthWrite=False, dstBlendRgb="one",
                 stencilFront={"fail": "keep", "func": "equal", "pass": "keep", "zfail": "keep"})
    states = [depth, visible, dict(depth, polygonOffset="offsetShadowmap"), lit, light,
              dict(depth, colorWriteRgb=True, depthWrite=False, polygonOffset="offset2", polymodeLine=True)]
    slots = [0, 1, 2, 1, 3] + [-1] * 4 + [3] * 28 + [4] * 3 + [-1] * 4 + [5, -1, 3, 3]
    tint = [1.0, 1.0, 1.0, 1.0]
    params = [0.12, 0.4, 1.6, 2.0] if metal else [0.02, 0.15, 1.0, 1.0]
    return dict(_game="iw4", _type="material", _version=1, cameraRegion="litOpaque",
                constants=[dict(name="envMapParms", literal=params), dict(name="colorTint", literal=tint)],
                gameFlags=["10", "40"], sortKey=1, stateBits=states, stateBitsEntry=slots,
                stateFlags=121, surfaceTypeBits=surface, techniqueSet="mc_l_sm_r0c0",
                textureAtlas=dict(columns=1, rows=1),
                textures=[dict(image=name, name="colorMap", samplerState=sample, semantic="colorMap")])


def field_image(src, size):
    """Encode the renderer's albedo as a mipmapped IW4 color map, smallest level first."""
    data = bytearray(32)
    offsets = []
    for power in range(size.bit_length()):
        edge = 2 ** power
        block = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(src), "-vf",
                                         f"scale={edge}:{edge}:flags=area", "-pix_fmt", "bgra",
                                         "-frames:v", "1", "-f", "rawvideo", "-"])
        if len(block) != 4 * edge * edge:
            raise ValueError(f"Bad mip level {edge}")
        data.extend(block)
        offsets.insert(0, len(data))
    struct.pack_into("<4sIBB3H4I", data, 0, b"IWi\x08", 0x100, 1, 0, size, size, 1, *offsets[:4])
    return bytes(data)


def compressed_albedo(raw, edge):
    """Transcode the opaque authored mip chain to IW4 DXT1.

    A 2048-square BGRA chain exceeds the image staging buffer on IW4x.
    The client and the mod builder only need the resulting IWi. The DDS
    encoder is needed solely when regenerating the artwork from source.
    """
    import io
    from PIL import Image, __version__
    if __version__ != "12.2.0":
        raise RuntimeError("The deterministic BC1 export requires Pillow 12.2.0")
    check_albedo(raw, edge, "source")
    data = bytearray(32)
    offsets = []
    pos = 32
    for power in range(edge.bit_length()):
        width = 1 << power
        size = width * width * 4
        image = Image.frombytes("RGB", (width, width), raw[pos:pos+size], "raw", "BGRX")
        pos += size
        stream = io.BytesIO()
        image.save(stream, "DDS", pixel_format="DXT1")
        dds = stream.getvalue()
        if dds[84:88] != b"DXT1" or len(dds) != 128 + 8 * max(1, width // 4)**2:
            raise ValueError(f"Bad BC1 payload for {width} texels")
        data.extend(dds[128:])
        offsets.insert(0, len(data))
    struct.pack_into("<4sIBB3H4I", data, 0, b"IWi\x08", 0x100, 11, 0, edge, edge, 1, *offsets[:4])
    return bytes(data)


def check_compressed(raw, edge, key):
    sizes = [32 + sum(8 * max(1, (1 << i) // 4)**2 for i in range(edge.bit_length() - skip)) for skip in range(4)]
    if (len(raw) != sizes[0] or raw[:32] != struct.pack("<4sIBB3H4I", b"IWi\x08", 0x100, 11, 0,
                                                       edge, edge, 1, *sizes)):
        raise ValueError("Invalid armament image " + key)
    if key.startswith("images/bw_paint_"):
        # A four-pigment skin has a small palette. Count full RGB565
        # endpoint pairs in the top mip instead of only the low byte.
        if len({raw[i:i+4] for i in range(sizes[1], len(raw), 128)}) < 192:
            raise ValueError("Insufficient finish detail " + key)
    else:
        # A low byte alone loses all five red bits and three green bits.
        # Check both complete RGB565 endpoints across the top mip. Include
        # material variation in addition to the size of the first palette.
        colors = {raw[i:i+4] for i in range(sizes[1], len(raw), 128)}
        if len({pair[:2] for pair in colors}) < 64 or len(colors) < 512:
            raise ValueError("Insufficient armament color detail " + key)


# Texture edge and HUD aspect ratio for each permanent class weapon.
INVENTORY = {"bw_service": (1024, 2), "bw_g3": (1024, 4), "bw_g36c": (1024, 4),
             "bw_mp44": (1024, 4), "bw_skorpion": (1024, 2),
             "bw_m60e4": (1024, 4), "bw_m249saw": (1024, 4),
             "bw_w1200": (1024, 4), "bw_r700": (1024, 4),
             "bw_stakeout": (1024, 4), "bw_r870": (1024, 4),
             "bw_l118a": (1024, 4), "bw_l96a1": (1024, 4),
             "bw_mp7": (1024, 2), "bw_pm9": (1024, 2), "bw_mac11": (1024, 2),
             "bw_pm63": (1024, 2), "bw_msmc": (1024, 2),
             "bw_mpl": (1024, 2), "bw_kiparis": (1024, 2), "bw_spectre": (1024, 2),
             "bw_evo": (1024, 2), "bw_pp90m1": (1024, 2),
             "bw_pdw57": (1024, 2), "bw_chicom": (1024, 2),
             "bw_asp": (1024, 2), "bw_makarov": (1024, 2), "bw_cz75": (1024, 2),
             "bw_p99": (1024, 2), "bw_fiveseven": (1024, 2), "bw_tac45": (1024, 2),
             "bw_python": (1024, 2), "bw_mp412": (1024, 2), "bw_executioner": (1024, 2),
             "bw_b23r": (1024, 2), "bw_kap40": (1024, 2), "bw_fmg9": (1024, 4),
             "bw_enfield": (1024, 4), "bw_type25": (1024, 4), "bw_smr": (1024, 4),
             "bw_fad": (1024, 4), "bw_type95": (1024, 4), "bw_g11": (1024, 4),
             "bw_m27": (1024, 4), "bw_cm901": (1024, 4), "bw_swat556": (1024, 4),
             "bw_m8a1": (1024, 4), "bw_galil": (1024, 4), "bw_an94": (1024, 4),
             "bw_msr": (1024, 4), "bw_ballista": (1024, 4), "bw_psg1": (1024, 4),
             "bw_rsass": (1024, 4), "bw_as50": (1024, 4), "bw_xpr50": (1024, 4),
             "bw_svuas": (1024, 4), "bw_dsr50": (1024, 4),
             "bw_rpk": (1024, 4), "bw_hk21": (1024, 4), "bw_hamr": (1024, 4),
             "bw_stoner63": (1024, 4), "bw_mg36": (1024, 4), "bw_qbb": (1024, 4),
             "bw_m60": (1024, 4), "bw_pkp": (1024, 4), "bw_mk46": (1024, 4),
             "bw_mk48": (1024, 4), "bw_lsat": (1024, 4),
             "bw_hs10": (1024, 4), "bw_olympia": (1024, 4), "bw_ksg": (1024, 4),
             "bw_ksg12": (1024, 4), "bw_s12": (1024, 4), "bw_usas12": (1024, 4),
             "bw_m1216": (1024, 4), "bw_scar556": (1024, 4), "bw_scar30": (1024, 4),
              "bw_mp5compact": (1024, 4), "bw_mp932": (1024, 2),
              "bw_vectorfast": (1024, 4), "bw_fulluzi": (1024, 4),
              "bw_famasauto": (1024, 4), "bw_augrifle": (1024, 4), "bw_tavorcqb": (1024, 4),
              "bw_acr68": (1024, 4), "bw_falauto": (1024, 4), "bw_m4commando": (1024, 4),
              "bw_m4classic": (1024, 4), "bw_m16classic": (1024, 4),
             "bw_m14classic": (1024, 4), "bw_m21classic": (1024, 4), "bw_m14ebr": (1024, 4)}
PORTRAITS = {**{"card_" + n: (512, 256) for n in INVENTORY},
             **{"hud_" + n: (256, 256 // ratio) for n, (_, ratio) in INVENTORY.items()}}
ARM_MODELS = ("bw_rotary", "bw_cylinder", *INVENTORY)
FIELD_MODELS = {"bw_hound": 1024, "bw_guardian": 512, "bw_hunter": 256,
                "bw_rcxd": 512, "bw_dragon": 512, "bw_rotary": 2048, "bw_cylinder": 2048,
                **{name: size for name, (size, _) in INVENTORY.items()}, "bw_osprey": 1024, "bw_scout": 512, "bw_rover": 1024}


ARM_FINISHES = {name + "_s": FIELD_MODELS[name] // 2 for name in ARM_MODELS}
import arsenal_atlas
import arsenal_finishes

PAGES = arsenal_atlas.layout(INVENTORY)
TEXTURES = arsenal_atlas.texture_sizes({**FIELD_MODELS, **ARM_FINISHES, **arsenal_finishes.PAINT}, PAGES)


def portrait(path, width, height):
    """Keep the original renderer's framing and straight-alpha channel."""
    data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                    "-frames:v", "1", "-pix_fmt", "bgra", "-f", "rawvideo", "-"])
    size = 32 + width * height * 4
    if len(data) != size - 32:
        raise ValueError(f"Bad portrait dimensions for {path.name}")
    return struct.pack("<4sIBB3H4I", b"IWi\x08", 0x173, 1, 0, width, height, 1, *([size]*4)) + data


def world(dest, zone, models=None):
    raw = dest / "raw"
    save(raw / "partclassification.csv",
         b"tag_origin,none\nhead,head\nneck1,neck\nchest,torso_upper\nhips,torso_lower\n"
         b"tag_weapon,none\nj_gun,none\ntag_flash,none\ntag_brass,none\ntag_clip,none\n"
         b"tag_clip_02,none\ntag_xmags_02,none\ntag_box_feed_02,none\n"
         b"tag_barrel_rotate,none\nj_reload,none\nj_front_end_reload,none\nj_grenade_round,none\n"
         b"j_bolt,none\nj_pump,none\nj_reload_plate,none\nbullet_joint,none\n"
         b"j_hammer,none\nj_cylinder_rot,none\nj_cylinder,none\nj_cylinder_ammo,none\nj_speed_loader,none\n"
         b"j_load,none\nj_back_lock,none\nj_back_switch,none\nj_le_bullet,none\nj_ri_bullet,none\n"
         b"j_reload_end,none\nj_bullet,none\ntag_box_feed,none\ntag_xmags,none\ntag_silencer,none\ntag_red_dot,none\ntag_sight_on,none\n"
         b"tag_eotech,none\ntag_acog_2,none\ntag_thermal_scope,none\n"
         b"tag_heartbeat,none\nj_motion_tracker_roty,none\nj_motion_tracker_rotz,none\n"
         b"tag_motion_tracker,none\ntag_screen_bl,none\ntag_screen_tl,none\n"
         b"tag_screen_br,none\ntag_screen_tr,none\ntag_foregrip,none\n")
    # Resolve the original MP sight on the client. Never ship a texture
    # or a replacement for the mounted material in this archive.
    zone.extend(("material,,mc/mtl_weapon_red_dot2", "material,,mc/mtl_weapon_red_dot3",
                 "material,,mc/mtl_weapon_acog_2_reticle", "material,,mc/mtl_motion_tracker_screen",
                 "techset,,mc_l_sm_r0c0", "techset,,mc_l_sm_r0c0s0"))
    if models is None:
        arsenal_finishes.materials(raw, zone)
    from strike_collision import attach
    for name in models or FIELD_MODELS:
        if name not in ARM_MODELS:
            attach(raw, name)
        edge = FIELD_MODELS[name]
        texture_data = field_image(dest / (name + ".png"), edge)
        if name in ARM_MODELS:
            texture_data = compressed_albedo(texture_data, edge)
        save(raw / "images" / (name + ".iwi"), texture_data)
        mat = field_material(name, name != "bw_hound")
        if name in ARM_MODELS:
            reflection = name + "_s"
            save(raw / "images" / (reflection + ".iwi"), field_image(dest / (reflection + ".png"), ARM_FINISHES[reflection]))
            mat["techniqueSet"] = "mc_l_sm_r0c0s0"
            spec = dict(mat["textures"][0], name="specularMap", semantic="specularMap", image=reflection)
            # IW4 walks sampler bindings in ascending semantic hash order.
            # specularMap (34ecccb3) must precede colorMap (a0ab1041).
            mat["textures"].insert(0, spec)
        save(raw / "materials" / "mc" / (name + ".json"), json.dumps(mat, indent=2).encode("ascii"))
        zone.append("material,mc/" + name)
        if name in ARM_MODELS:
            zone.extend(("xmodel,viewmodel_" + name, "xmodel,weapon_" + name))
        else:
            zone.append("xmodel," + name)
        if name in INVENTORY:
            arsenal_finishes.register(raw, zone, name)
            for kind in ("card_", "hud_"):
                image = kind + name
                save(raw / "images" / (image + ".iwi"), portrait(dest / (image + ".png"), *PORTRAITS[image]))
                save(raw / "materials" / (image + ".json"), json.dumps(material(image), indent=2).encode("ascii"))
                zone.append("material," + image)
    if models is None:
        arsenal_atlas.pack(raw, zone, PAGES, save)
        import strike_carrier
        strike_carrier.export(raw, zone)
        import strike_stations
        strike_stations.mount(raw, zone)
    for clip in sorted((raw / "xanim").glob("bw_*")):
        zone.append("xanim," + clip.name)


def texture(atlas: str, i: int, size=128) -> bytes:
    # Each source cell is an independent sprite, not a resampled fragment
    # of the other cells. The input atlases are never modified.
    if atlas not in ATLASES or not 0 <= i < len(ATLASES[atlas]) or size not in (64, 128, 256):
        raise ValueError("Invalid UI subresource")
    path = ART / (atlas + ".png")
    with path.open("rb") as f:
        header = f.read(26)
    if header[1:4] != b"PNG" or header[25] != 6:
        raise ValueError("Expected RGBA atlas")
    w, h = struct.unpack_from(">II", header, 16)
    if (w, h) != (1254, 1254):
        raise ValueError("Invalid icon grid")
    # Pixel-space sprite boundaries. The gold frames cover almost the full
    # square. The shorter Specialist plates are vertically centered.
    y, x = divmod(i, 4)
    if atlas == "package":
        start = (19, 327, 640, 954)[x]
        top = (41, 355, 668, 980)[y]
        width, height = 284, 254
    elif atlas == "operations":
        start = (13, 326, 640, 953)[x]
        top = (40, 353, 667, 980)[y]
        width, height = 288, 264
    elif atlas == "specialist":
        start, top = (18, 633)[x], 122
        width, height = 600, 510
    else:
        raise ValueError("Unknown source atlas")
    sprite = f"crop={width}:{height}:{start}:{top},scale={size}:{size}:flags=lanczos,format=bgra"
    bgra = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "1",
                           "-i", str(path), "-filter_threads", "1", "-vf", sprite, "-frames:v", "1",
                           "-threads", "1", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, check=True).stdout
    if len(bgra) != size*size*4 or max(bgra[3::4]) < 220:
        raise ValueError("Incomplete sprite")
    return struct.pack("<4sIBB3H4I", b"IWi\x08", 0x173, 1, 0, size, size, 1, *([32+len(bgra)]*4)) + bgra


FILES = distribution.FILES
RUNTIME = ART / "runtime"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def credit():
    return (ART / "Attribution.md").read_bytes().replace(b"\r\n", b"\n")


def manifest(runtime):
    import strike_sounds
    return {
        "cues": {name: list(settings) for name, settings in strike_sounds.CUES.items()},
        "bark": digest(strike_sounds.BARK),
        "radio": strike_radio.manifest(),
        "field_cues": {path.name: digest(path) for path in strike_sounds.EXTRAS.values()},
        "game_streams": strike_sounds.STREAMS,
        "inputs": {name + ".png": digest(ART / (name + ".png")) for name in ATLASES},
        "sprites": {name: list(entries) for name, entries in ATLASES.items()},
        "menu_images": {name: list(settings) for name, settings in MENU_BINDINGS.items()},
        "models": FIELD_MODELS,
        "air_contacts": {name: list(shape) for name, shape in strike_contacts.GLYPHS.items()},
        "pages": PAGES,
        "finishes": {name: list(arsenal_finishes.SLOTS) for name in arsenal_finishes.COAT},
        "specular": ARM_FINISHES,
        "portraits": {name: list(shape) for name, shape in PORTRAITS.items()},
        "credit": hashlib.sha256(credit()).hexdigest(),
        "outputs": {name: distribution.digest(runtime, name) for name in FILES},
    }


def check_page_bindings(payload):
    """Reject loose rifle materials after their textures moved into sheets.

    A dedicated server can load the same zone even when a client cannot
    locate a loose texture. Check the linked material names, not the list
    of images that happened to be included in the archive.
    """
    import re
    bound = {m[1].decode("ascii") for m in re.finditer(rb"mc/(bw_[a-z0-9_]{1,60})\0", payload)}
    loose = {model for page in PAGES.values() for model in page} & bound
    if loose:
        raise ValueError(f"Unpacked model materials: {sorted(loose)}")
    if missing := set(PAGES) - bound:
        raise ValueError(f"Missing material sheets: {sorted(missing)}")


def package(dest):
    """Package the linked field models, unit identification artwork and credit."""
    folder = dest / "runtime"
    zone = (dest / "zone_out/mod/mod.ff").read_bytes()
    if zone[:12] != b"IWffu100" + struct.pack("<I", 276):
        raise ValueError("Unsupported linker version")
    import zlib
    check_page_bindings(zlib.decompress(zone[21:]))
    # OAT writes the wall clock in the language-independent IW4 time
    # field. Pin only that field so identical sprites have identical builds.
    save(folder / "mod.ff", zone[:13] + bytes(8) + zone[21:])
    with zipfile.ZipFile(folder / "bw_assets.iwd", "x") as archive:
        archive.writestr(zipfile.ZipInfo("credits/field-assets.txt"), credit(), compress_type=zipfile.ZIP_DEFLATED)
        for sprite in sorted([*ICONS.values(), *TEXTURES, *PORTRAITS, *strike_contacts.GLYPHS]):
            key = "images/" + sprite + ".iwi"
            archive.writestr(zipfile.ZipInfo(key), (dest / "raw" / key).read_bytes(),
                             compress_type=zipfile.ZIP_DEFLATED)
    save(folder / "manifest.json", (json.dumps(manifest(folder), indent=2) + "\n").encode("ascii"))
    return validate(folder)


def validate(runtime=RUNTIME):
    """Reject partial builds, changed artwork, foreign files and stale exports."""
    contents = manifest(runtime)
    if json.loads((runtime / "manifest.json").read_text(encoding="ascii")) != contents:
        raise ValueError("Rebuild the strike artwork for this revision")
    if len(ICONS) != sum(map(len, ATLASES.values())):
        raise ValueError("Duplicate strike icon")
    ff = distribution.read(runtime, "mod.ff")
    if ff[:12] != b"IWffu100" + struct.pack("<I", 276):
        raise ValueError("Expected an IW4 material zone")
    with zipfile.ZipFile(io.BytesIO(distribution.read(runtime, "bw_assets.iwd"))) as archive:
        expected = sorted("images/" + name + ".iwi" for name in [*ICONS.values(), *TEXTURES, *PORTRAITS, *strike_contacts.GLYPHS])
        if (archive.namelist() != ["credits/field-assets.txt", *expected] or
                archive.read("credits/field-assets.txt") != credit()):
            raise ValueError("Unexpected asset manifest")
        hashes = set()
        for key in expected:
            raw = archive.read(key)
            name = Path(key).stem
            if name in ARM_MODELS or name in PAGES or name in arsenal_finishes.PAINT:
                check_compressed(raw, TEXTURES[name], key)
            elif name in TEXTURES:
                check_albedo(raw, TEXTURES[name], key)
                if (name in ARM_FINISHES or name.removesuffix("_s") in PAGES) and (
                        min(raw[35::4]) > 75 or max(raw[35::4]) < 164):
                    raise ValueError("Missing surface roughness " + key)
            else:
                w, h = PORTRAITS.get(name, strike_contacts.GLYPHS.get(name, (128, 128)))
                # The hostile Stealth Chopper slot must remain transparent.
                # A missing material there would expose a default contact.
                silent = name == strike_contacts.label("stealthhelo", "hostile")
                if (len(raw) != 32 + w*h*4 or
                        raw[:16] != struct.pack("<4sIBB3H", b"IWi\x08", 0x173, 1, 0, w, h, 1)
                        or struct.unpack_from("<4I", raw, 16) != (len(raw),)*4
                        or (any(raw[32:]) if silent else max(raw[35::4]) < 245)
                        or min(raw[35::4]) > 5):
                    raise ValueError("Invalid UI texture " + key)
            hashes.add(hashlib.sha256(raw).digest())
        if len(hashes) != len(expected):
            raise ValueError("Repeated artwork")
    return contents["outputs"]


def check_albedo(raw, edge, key):
    sizes = [32 + sum(4 * (1 << (i * 2)) for i in range(edge.bit_length() - skip)) for skip in range(4)]
    if (len(raw) != sizes[0] or raw[:32] != struct.pack("<4sIBB3H4I", b"IWi\x08", 0x100, 1, 0,
                                                       edge, edge, 1, *sizes)):
        raise ValueError("Invalid field texture " + key)
    # Detect unbound vertex color attributes and empty renderer output.
    # A saturated blue finish has very little red even in the highlights.
    channels = [raw[sizes[1] + c::64] for c in range(3)]
    if not channels[0] or sum(map(sum, channels)) < 42 * len(channels[0]) or max(map(max, channels)) < 115:
        raise ValueError("Missing or dark material " + key)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def build_geometry(dest, blender, source):
    environment = dict(os.environ, TEMP=str(dest), TMP=str(dest), TMPDIR=str(dest),
                       PYTHONDONTWRITEBYTECODE="1")
    for builder in ("strike_geometry.py", "strike_devices.py", "strike_aircraft.py", "strike_mobility.py", "strike_loadout.py", "arsenal_sidearms.py",
                    "arsenal_longarms.py", "arsenal_carbines.py", "arsenal_vintage.py",
                    "arsenal_compacts.py", "arsenal_belts.py", "arsenal_actions.py",
                       "arsenal_patrol.py", "arsenal_precision.py", "arsenal_machine.py", "arsenal_folded.py", "arsenal_bullpups.py", "arsenal_pistols.py",
                 "arsenal_revolvers.py", "arsenal_machinepistols.py",
                 "arsenal_bullpup_rifles.py", "arsenal_service_rifles.py",
                 "arsenal_marksmanship.py", "arsenal_heavy_rifles.py",
                 "arsenal_support_guns.py", "arsenal_belt_support.py",
                 "arsenal_magazine_shotguns.py", "arsenal_tube_shotguns.py",
                 "arsenal_folding_carbines.py", "arsenal_stocked.py", "arsenal_sliding.py",
                 "arsenal_carry.py", "arsenal_forward.py", "arsenal_heritage.py"):
        # Parallel split-normal reductions can differ at packed-normal boundaries.
        threads = "5" if builder == "strike_devices.py" else "1"
        subprocess.run([str(blender), "--background", "--factory-startup", "--disable-autoexec", "--threads", threads,
                        "--python-exit-code", "22", "--python", str(Path(__file__).with_name(builder).resolve()),
                        "--", str(dest), str(source)], cwd=dest, env=environment, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)


def export(runtime: Path, dest: Path):
    distribution.export(runtime, dest, validate(runtime))
    validate(dest)


def generate(dest, linker, selection=None, *, blender=None, shepherd=None):
    if dest.exists():
        raise FileExistsError("Use a new empty asset staging directory")
    raw = dest / "raw"
    zone = [">game,IW4", "techset,,2d"]
    for atlas, keys in ATLASES.items():
        for i, key in enumerate(keys):
            if selection and key not in selection:
                continue
            name = ICONS[key]
            save(raw / "images" / (name + ".iwi"), texture(atlas, i))
            save(raw / "materials" / (name + ".json"), json.dumps(material(name), indent=2).encode("ascii"))
            zone.append("material," + name)
    if not selection:
        if not blender or not shepherd:
            raise ValueError("An asset build needs Blender and the licensed Shepherd input")
        build_geometry(dest, blender, shepherd)
        world(dest, zone)
        import strike_sounds
        strike_sounds.export(raw, zone, save)
        strike_radio.include(zone)
        bind_menu(raw, zone)
        strike_contacts.contact_files(raw, save, material, zone)
    save(dest / "zone_source/mod.zone", ("\n".join(zone)+"\n").encode("ascii"))
    inputs = [] if selection else ["--load", str(strike_radio.link_input(dest).resolve())]
    subprocess.run([str(linker), "--no-color", *inputs, "mod"], check=True, cwd=dest)
    final = dest / "zone_out/mod/mod.ff"
    print(final.name, len(zone)-2, digest(final))
    if not selection:
        print(package(dest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("linker", type=Path)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--shepherd", type=Path, required=True)
    parser.add_argument("--checkout", type=Path, help="Fresh folder for Git-sized public parts")
    args = parser.parse_args()
    generate(args.staging.resolve(), args.linker.resolve(),
             blender=args.blender.resolve(), shepherd=args.shepherd.resolve())
    if args.checkout:
        export(args.staging.resolve() / "runtime", args.checkout.absolute())
