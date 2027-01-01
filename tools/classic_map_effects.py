"""Build the two private Classic map zones from the player's supplied files.

Nothing is downloaded. Keep every generated file outside the source tree.
The game converts each fastfile in the same way as mod.ff.
"""

import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from zipfile import ZipFile

import classic_sprint
import field_classic_io
import field_local as local
import strike_assets


SHIPMENT = "7388b9aaf63e3d17c39913bf7b9cac7547cc52d212527671fec5d1b2979b1695"
T5_COMMON = "7b2174dfc8d807420b689d24ad2bcff6f00851da70da15ce0ca2eb452307ec9e"
T5_IMAGES = "debaa1b82f1ef86528eac988e69dc17a9835256ae1e4e65ed66b66badcaff57a"
OUTDOOR = "5ed49203c29c0b80a3aded22668004c242a086a2007e1289aa06773b974904cf"
PIXEL = "particle_cloud_outdoor.hlsl"
PUFF = "gfx_fxt_smk_puff"
ICON = "hud_obit_dogs"
MATERIALS = (
    "gfx_fxt_spark_pcloud_02", "gfx_fxt_spark_single", "gfx_fxt_light_flare_phosphorous",
    "gfx_fxt_smk_light_old", "gfx_fxt_exp_fire", PUFF, "gfx_fxt_smk_gen",
    "gfx_fxt_smk_scattered", "gfx_fxt_smk_light", ICON, "gfx_fxt_fx_distortion_heat",
    "gfx_fxt_fx_distortion_water", "gfx_fxt_debris_clump", "gfx_fxt_debris_fine_clump",
)
# These images are already mounted. Use the same dimensions for linking,
# but never shadow their actual IW4 pixels with the T5 copies.
MOUNTED = {
    "fxt_smk_gen": "iw4x_00.iwd",
    "fxt_smk_light": "iw4x_00.iwd",
    "fxt_exp_fire": "iw_dlc10_00.iwd",
    "fxt_spark_single": "iw_dlc3_00.iwd",
    ICON: "iw_dlc3_00.iwd",
}
TEMPLATES = {
    "particle_cloud_add": "gfx_lightning",
    "effect_add_nofog": "gfx_lightning",
    "effect_zfeather_add_nofog": "gfx_lightning_atlas",
    "effect_zfeather": "gfx_smk_white_atlas",
    "distortion_scale_zfeather": "gfx_smk_white_atlas",
}


def iw4_image(source):
    """IWi 13 -> 8. Keep all data from the first mip through the last."""
    if len(source) < 49 or source[:4] != b"IWi\r" or source[5] not in (0xC0, 0xC3):
        raise ValueError("Unexpected T5 image header")
    fmt = source[4]
    width, height, depth = struct.unpack_from("<3H", source, 6)
    if fmt not in (2, 11, 12, 13) or depth != 1 or not width or not height:
        raise ValueError("Unexpected map image type")
    sizes = struct.unpack_from("<4I", source, 16)
    if sizes[0] != len(source) or sizes[-1] <= 48 or tuple(sorted(sizes, reverse=True)) != sizes:
        raise ValueError("Invalid mip offsets")
    header = struct.pack("<4sIBB3H4I", b"IWi\x08", 0x170 | (source[5] & 3), fmt, 0,
                         width, height, depth, *(n - 16 for n in sizes))
    return header + source[48:]


def export_materials(unlinker, folder, archive):
    result = subprocess.run(
        [unlinker, "--skip-obj", "--no-color", "--include-assets", "material", "-o", folder, archive],
        cwd=folder.parent, capture_output=True, timeout=180,
    )
    if result.returncode or not (folder / "materials").is_dir():
        raise ValueError(f"Cannot read private materials from {archive.name}")
    return folder / "materials"


def puff_parameters(game):
    # T5 common references the normal puff, but only defines its z20 variant.
    # Take the actual depth fade from the 2x1 IW4 Nuketown puff.
    source, checksum = local.SOURCES[0]
    zone = local.Zone(local.checked(game / source, checksum))
    begin, end = zone.find(PUFF, 120)
    header = zone.b[begin:begin + 120]
    if (header[10:12] != bytes((1, 2)) or header[80:83] != bytes((1, 2, 2))
            or zone.b[end + 20:end + 32] != b"featherParms"):
        raise ValueError("Unexpected puff layout")
    return struct.unpack_from("<4f", zone.b, end + 32)


def material(name, t5, iw4, feather):
    if name == ICON:
        return strike_assets.material(name)
    src = json.loads((t5 / (name + ("_z20" if name == PUFF else "") + ".json")).read_text("utf8"))
    technique = src["techniqueSet"]
    dst = json.loads((iw4 / (TEMPLATES[technique] + ".json")).read_text("utf8"))
    if len(src["textures"]) != 1 or src["textures"][0]["name"] != "colorMap":
        raise ValueError(f"Unexpected channels for {name}")
    src["textures"][0].pop("isMatureContent")
    dst.update(sortKey=49, constants=src["constants"], textures=src["textures"],
               textureAtlas=src["textureAtlas"])
    if name == PUFF:
        if dst["constants"][0]["name"] != "featherParms":
            raise ValueError("Missing depth fade")
        dst["constants"][0]["literal"] = feather
    # Match the native IW4 additive cloud and distortion passes. Slot 44
    # is the optional wireframe pass. Distortion has no pass at index 4.
    if technique == "particle_cloud_add":
        dst.update(sortKey=48, techniqueSet=technique, stateBits=dst["stateBits"][:1])
        dst["stateBitsEntry"][44] = -1
    elif technique == "distortion_scale_zfeather":
        dst.update(sortKey=43, techniqueSet=technique, stateFlags=18)
        dst["stateBitsEntry"][4] = -1
    return dst


def firing_range(folder, game, bo, shipment, linker, unlinker):
    common = local.checked(bo / "zone/Common/common_mp.ff", T5_COMMON)
    images = local.checked(bo / "main/iw_04.iwd", T5_IMAGES)
    folder.mkdir()
    t5 = export_materials(unlinker, folder / "t5", common)
    iw4 = export_materials(unlinker, folder / "iw4", shipment)
    feather = puff_parameters(game)
    mats, textures = folder / "raw/materials", folder / "raw/images"
    mats.mkdir(parents=True)
    textures.mkdir()
    techniques, order, files = [], [], {}
    with ZipFile(images) as archive:
        for name in MATERIALS:
            spec = material(name, t5, iw4, feather)
            if spec["techniqueSet"] not in techniques:
                techniques.append(spec["techniqueSet"])
            image = spec["textures"][0]["image"]
            if not image.replace("_", "").isalnum() or not (image.startswith("fxt_") or image == ICON):
                raise ValueError(f"Unexpected image for {name}")
            key = "images/" + image + ".iwi"
            data = iw4_image(archive.read(key))
            if image in MOUNTED:
                with ZipFile(game / "main/iw4x/stage" / MOUNTED[image]) as mounted:
                    with mounted.open(key) as stream:
                        header = stream.read(16)
                if header[:3] != b"IWi" or header[8:16] != data[8:16]:
                    raise ValueError(f"Unexpected mounted image for {name}")
            else:
                files[key] = data
            (mats / (name + ".json")).write_text(json.dumps(spec), encoding="ascii")
            (textures / (image + ".iwi")).write_bytes(data)
            order.extend(("image," + image, "material," + name))

    refs = [">game,IW4", *("techset,," + value for value in techniques)]
    output = local.link(linker, folder, refs + ["material," + name for name in MATERIALS], [])
    if (len(files) != 9 or classic_sprint.playlist(unlinker, folder, folder / "zone_out/mod/mod.ff")
            != refs + order):
        raise ValueError("Unexpected Firing Range inventory")
    return output, dict(sorted(files.items()))


def bloc(folder, shipment, linker, unlinker):
    order = [">game,IW4", "pixelshader," + PIXEL]
    data = local.link(linker, folder, order, [shipment])
    program = local.payload(data).split(PIXEL.encode() + b"\0")[-1]
    if (classic_sprint.playlist(unlinker, folder, folder / "zone_out/mod/mod.ff") != order or
            hashlib.sha256(program).hexdigest() != OUTDOOR):
        raise ValueError("Unexpected Bloc shader")
    return data


def build(game: Path, black_ops: Path, oat: Path, destination: Path, arms: dict):
    """Add the local image delta to arms and write only the two map fastfiles."""
    repo = Path(__file__).resolve().parents[1]
    destination = destination.resolve()
    if destination.is_relative_to(repo) or destination.is_relative_to(game.resolve()):
        raise ValueError("Use a private build folder outside the game and repository")
    linker = local.checked(oat / "Linker.exe", local.LINKER)
    unlinker = local.checked(oat / "Unlinker.exe", field_classic_io.UNLINKER)
    shipment = local.checked(game / "zone/patch/patch_mp_shipment_long.ff", SHIPMENT)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination, prefix="effects-") as scratch:
        root = Path(scratch)
        snow = bloc(root / "bloc", shipment, linker, unlinker)
        fire, files = firing_range(root / "range", game, black_ops, shipment, linker, unlinker)
    zones = {"bw_fx_bloc.ff": snow, "bw_fx_firingrange.ff": fire}
    if not files.keys().isdisjoint(arms) or any((destination / name).exists() for name in zones):
        raise ValueError("Map resources already present")
    for name, data in zones.items():
        with (destination / name).open("xb") as file:
            file.write(data)
    arms.update(files)
