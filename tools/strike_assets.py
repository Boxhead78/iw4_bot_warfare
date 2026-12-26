"""Compile original strike package artwork for IW4. No stock texture inputs.

The atlas remains the source of truth. FFmpeg reads its subresources as
BGRA pixels. The game expects a separate non-streaming IWi 8 for every
menu material, with the original alpha preserved at import.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import os
import sys
import struct
import subprocess
import zipfile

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


FIELD_MODELS = {"bw_hound": 1024, "bw_guardian": 512, "bw_hunter": 256,
                "bw_rcxd": 512, "bw_dragon": 512}


def world(dest, zone, models=None):
    raw = dest / "raw"
    save(raw / "partclassification.csv", b"tag_origin,none\nhead,head\nneck1,neck\nchest,torso_upper\nhips,torso_lower\n")
    zone.append("techset,,mc_l_sm_r0c0")
    from strike_collision import attach
    for name in models or FIELD_MODELS:
        attach(raw, name)
        edge = FIELD_MODELS[name]
        save(raw / "images" / (name + ".iwi"), field_image(dest / (name + ".png"), edge))
        mat = field_material(name, name != "bw_hound")
        save(raw / "materials" / "mc" / (name + ".json"), json.dumps(mat, indent=2).encode("ascii"))
        zone.append("material,mc/" + name)
        zone.append("xmodel," + name)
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


FILES = ("mod.ff", "bw_assets.iwd")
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
        "field_cues": {path.name: digest(path) for path in strike_sounds.EXTRAS.values()},
        "game_streams": strike_sounds.STREAMS,
        "inputs": {name + ".png": digest(ART / (name + ".png")) for name in ATLASES},
        "sprites": {name: list(entries) for name, entries in ATLASES.items()},
        "models": FIELD_MODELS,
        "credit": hashlib.sha256(credit()).hexdigest(),
        "outputs": {name: digest(runtime / name) for name in FILES},
    }


def package(dest):
    """Package the linked field models, unit identification artwork and credit."""
    folder = dest / "runtime"
    zone = (dest / "zone_out/mod/mod.ff").read_bytes()
    if zone[:12] != b"IWffu100" + struct.pack("<I", 276):
        raise ValueError("Unsupported linker version")
    # OAT writes the wall clock in the language-independent IW4 time
    # field. Pin only that field so identical sprites have identical builds.
    save(folder / "mod.ff", zone[:13] + bytes(8) + zone[21:])
    with zipfile.ZipFile(folder / "bw_assets.iwd", "x") as archive:
        archive.writestr(zipfile.ZipInfo("credits/field-assets.txt"), credit(), compress_type=zipfile.ZIP_DEFLATED)
        for sprite in sorted([*ICONS.values(), *FIELD_MODELS]):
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
    ff = (runtime / "mod.ff").read_bytes()
    if ff[:12] != b"IWffu100" + struct.pack("<I", 276):
        raise ValueError("Expected an IW4 material zone")
    with zipfile.ZipFile(runtime / "bw_assets.iwd") as archive:
        expected = sorted("images/" + name + ".iwi" for name in [*ICONS.values(), *FIELD_MODELS])
        if (archive.namelist() != ["credits/field-assets.txt", *expected] or
                archive.read("credits/field-assets.txt") != credit()):
            raise ValueError("Unexpected asset manifest")
        hashes = set()
        for key in expected:
            raw = archive.read(key)
            name = Path(key).stem
            if name in FIELD_MODELS:
                check_albedo(raw, FIELD_MODELS[name], key)
            elif (len(raw) != 32 + 128*128*4 or raw[:16] != struct.pack("<4sIBB3H", b"IWi\x08", 0x173, 1, 0, 128, 128, 1)
                    or struct.unpack_from("<4I", raw, 16) != (len(raw),)*4
                    or max(raw[35::4]) < 245 or min(raw[35::4]) > 5):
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
    red = raw[sizes[1] + 2::64]
    if not red or sum(red) < 14 * len(red) or max(red) < 115:
        raise ValueError("Missing or dark material " + key)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def build_geometry(dest, blender, source):
    environment = dict(os.environ, TEMP=str(dest), TMP=str(dest), TMPDIR=str(dest),
                       PYTHONDONTWRITEBYTECODE="1")
    for builder in ("strike_geometry.py", "strike_devices.py"):
        # Parallel split-normal reductions can differ at packed-normal boundaries.
        threads = "1" if builder == "strike_geometry.py" else "5"
        subprocess.run([str(blender), "--background", "--factory-startup", "--disable-autoexec", "--threads", threads,
                        "--python-exit-code", "22", "--python", str(Path(__file__).with_name(builder).resolve()),
                        "--", str(dest), str(source)], cwd=dest, env=environment, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)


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
    save(dest / "zone_source/mod.zone", ("\n".join(zone)+"\n").encode("ascii"))
    subprocess.run([str(linker), "--no-color", "mod"], check=True, cwd=dest)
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
    args = parser.parse_args()
    generate(args.staging.resolve(), args.linker.resolve(),
             blender=args.blender.resolve(), shepherd=args.shepherd.resolve())
