"""Build the optional local animation and character overlay for IW4x.

All inputs must match the reviewed local sources. The public zone supplies
its own ordered assets. Re-link it first without any extras and require
identical decompressed data before accepting an expanded build. Only the
user's local directory receives the new fastfile. No source zone is edited.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

import strike_assets

PUBLIC_SHA = "3dd158bd736891d81919af61060771054ccf1bcbcad0084f32342b189badb19e"
LOCAL_SHA = "77382c79ab02e32b732d811b11912cf5709ed78ce6a1222988179b9092cfae28"
LOCAL_AUDIO_SHA = "90839e2c2d4b9f601da5672138cc0c78a6f148821c3aaf4e478a43b40141b4e0"
LOCAL_HANDLING_SHA = "27ef9b5a85a69fcb789130a1df394fcdbfd5415169265586119cddcb90deaa78"
LOCAL_TRANSFER_SHA = "1c8bfda34880acd2741a8f713419562aaff96cd121faf2b25ceda002ed99cc9f"
LOCAL_SOUND_SHA = "31f67cccd909e32fefa4d4b5c0f88f61eb43d87c4f2e83c1bcc59308ab2aad06"
LOCAL_CLASSIC_SHA = "c6875eba300c41c8cfe2f9e55e7b9421e913c59724f2757ca650e4d720ccf255"
LINKER = "f71224a2da2a54f13f9159a2d454e12c7a619fd881f43bdc8ac18262637aaf4c"
SOURCES = (
    ("zone/iw4x/stage/dlc/mp_nuked.ff", "c6b73c194a100fbd719c31aa832cda8f727345e8bf04d6f03c3ce88a6511373d"),
    ("zone/english/so_takeover_estate.ff", "aa0c8074dfeab8fc4bf7565d6a1cc85f022b8e2827deb1a8538a182667229da8"),
    (
        "zone/iw4x/stage/english/common_mp.ff",
        "f12155578bc6a15465347edc0451810aa25f749e1dab9d2d7fc96e5306ee9d14",
    ),
)
DOG_MOVES = ("idle", "run", "run_attack", "attackidle_bark", "death_front")


def checked(path: Path, expected: str) -> Path:
    if path.resolve() != path.absolute() or not path.is_file() or strike_assets.digest(path) != expected:
        raise ValueError(f"Unknown or redirected local input: {path.name}")
    return path


def is_handling(stamp: str) -> bool:
    """Each full private build has a matching set of weapon bindings."""
    return stamp in (LOCAL_HANDLING_SHA, LOCAL_TRANSFER_SHA, LOCAL_SOUND_SHA)


def sound_plan(path: Path, stamp: str) -> Path | None:
    if stamp != LOCAL_SOUND_SHA:
        return None
    return path.with_name("weapon_handling.json")


def check_release(path: Path):
    """Deployment accepts only the matching build of the exact reviewed zone."""
    if strike_assets.distribution.digest(strike_assets.RUNTIME, "mod.ff") != PUBLIC_SHA:
        raise ValueError("The reviewed public fastfile is required")
    # The table and raw weapon files may name the private cues only when
    # their matching zone will be staged alongside them.
    if path.resolve() != path.absolute() or not path.is_file():
        raise ValueError(f"Unknown or redirected local input: {path.name}")
    stamp = strike_assets.digest(path)
    if stamp not in (LOCAL_SHA, LOCAL_AUDIO_SHA, LOCAL_CLASSIC_SHA) and not is_handling(stamp):
        raise ValueError(f"Unknown or redirected local input: {path.name}")
    return stamp != LOCAL_SHA


def payload(source: bytes) -> bytes:
    if source[:12] != b"IWffu100" + struct.pack("<I", 276):
        raise ValueError("Expected unencrypted IW4 version 276")
    data = zlib.decompress(source[21:])
    if len(data) < 72 or struct.unpack_from("<I", data)[0] != len(data) - 40:
        raise ValueError("Incorrect IW4 block length")
    return data


class Zone:
    """Read names from the explicitly pinned 64-bit inputs."""

    def __init__(self, path: Path):
        self.b = payload(path.read_bytes())
        self.slots = []
        n, _, a, _ = struct.unpack_from("<4Q", self.b, 40)
        if not (1 < n < 65536 and 1 < a < 100000):
            raise ValueError("Unexpected asset table")
        pos = 72
        refs = struct.unpack_from("<" + str(n) + "Q", self.b, pos)
        pos += n * 8
        for s in refs:
            if s:
                if s != 0xFFFFFFFFFFFFFFFF:
                    raise ValueError("Unknown script string offset")
                end = self.b.index(0, pos)
                self.slots.append(self.b[pos:end].decode("ascii"))
                pos = end + 1
            else:
                self.slots.append("")

    def find(self, name, offset):
        k = name.encode("ascii") + b"\0"
        pos = self.b.index(k)
        if self.b.count(k) != 1 or pos < offset:
            raise ValueError("Unexpected asset label: " + name)
        return pos - offset, pos + len(k)


def u(x):
    return struct.pack("<I", x)


def width(bs, size):
    if len(bs) != size:
        raise ValueError(f"Wanted {size} bytes, got {len(bs)}")
    return bs


def cast(p):
    if p not in (0, -1, -2):
        raise ValueError("Unexpected shared object")
    return struct.pack("<i", p)


class Block:
    def __init__(self, data, offset=0):
        self.body = data
        self.pos = offset

    def take(self, size):
        start = self.pos
        self.pos += size
        return width(self.body[start : self.pos], size)

    def string(self):
        return self.take(self.body.index(0, self.pos) - self.pos + 1)


def take_ref(raw, at):
    return cast(struct.unpack_from("<q", raw, at)[0])


def make_armature(zone, name):
    lo, hi = zone.find(name, 404)
    model = zone.b[lo : lo + 404]
    bones, root, parts, _ = model[4:8]
    pose = Block(zone.b, hi)
    mat = pose.take(bones * 2 + (bones - root) * 21 + bones * 33)
    links = struct.unpack("<" + str(parts) + "Q", pose.take(parts * 8))

    def section(i):
        d = model[92 + i * 56 : 148 + i * 56]
        return width(d[:8] + take_ref(d, 8) + d[16:40] + bytes(4) + d[48:52], 44)

    body = width(
        model[:36]
        + b"".join(take_ref(model, p) for p in range(36, 92, 8))
        + b"".join(section(i) for i in range(4))
        + model[316:320]
        + take_ref(model, 324)
        + model[332:340]
        + take_ref(model, 340)
        + model[348:384]
        + take_ref(model, 388)
        + take_ref(model, 396),
        304,
    )
    return pose, body + name.encode() + b"\x00" + mat, links


def dog_lod(pose):
    header = pose.take(48)
    count = struct.unpack_from("<H", header, 16)[0]
    h = take_ref(header, 0) + take_ref(header, 8) + header[16:44]
    label = pose.string()
    entries = [pose.take(88) for _ in range(count)]
    surfaces = []
    blocks = []
    for surf in entries:
        v, t = struct.unpack_from("<HH", surf, 2)
        blend = sum((2 * j + 1) * n for j, n in enumerate(struct.unpack_from("<4H", surf, 24)))
        rig = struct.unpack_from("<I", surf, 48)[0]
        if rig > 1 or not v or not t:
            raise ValueError("Unexpected shepherd mesh")
        surfaces.append(
            width(
                surf[:12]
                + take_ref(surf, 16)
                + surf[24:32]
                + take_ref(surf, 32)
                + take_ref(surf, 40)
                + surf[48:52]
                + take_ref(surf, 56)
                + surf[64:88],
                64,
            )
        )
        vertices = pose.take(blend * 2 + 32 * v)
        links = b""
        if rig:
            info = pose.take(16)
            if info[8:] != bytes(8):
                raise ValueError("Unexpected collision tree")
            links = info[:12]
        indices = pose.take(t * 6)
        if max(struct.unpack("<" + str(t * 3) + "H", indices)) >= v:
            raise ValueError("Invalid vertex index")
        blocks.append(vertices + links + indices)
    return width(h, 36) + label + b"".join(surfaces) + b"".join(blocks)


def native_fixture(zone, entries, *, temp=65536):
    # This stream is a linker input. The linker will compute final block sizes.
    keys = zone.slots
    strings = b"".join(u(0xFFFFFFFF if k else 0) for k in keys)
    strings += b"".join(k.encode() + b"\x00" for k in keys if k)
    table = struct.pack("<4I", len(keys), 0xFFFFFFFF, len(entries), 0xFFFFFFFF)
    assets = b"".join(u(kind) + cast(-2) for kind, data in entries)
    files = b"".join(body for kind, body in entries)
    raw = bytearray(table + strings + assets + files)
    header = b"IWffu100" + u(276) + bytes(9)
    sizes = (temp, 0, 131072, len(raw) * 2, 0, 0, len(raw), len(raw))
    raw = struct.pack("<10I", len(raw), 0, *sizes) + raw
    return header + zlib.compress(raw, 1)


def dog_clip(zone, key):
    label = "german_shepherd_" + key
    at, pos = zone.find(label, 132)
    raw = zone.b[at : at + 132]
    header = width(raw[:48] + b"".join(take_ref(raw, i) for i in range(52, 132, 8)), 88)
    cursor = Block(zone.b, pos)
    count = header[26]
    notes = header[27]
    b, s, i, rb, ri, frames = struct.unpack_from("<6H", header, 4)
    rs, ix = struct.unpack_from("<II", header, 32)
    if not (frames < 256 and not ix and not ri):
        raise ValueError("Unexpected clip length")
    parts = cursor.take(count * 2 + 8 * notes)
    delta = cursor.take(24)
    if any(delta[8:]) or delta[:8] not in (bytes(8), b"\xff" * 8):
        raise ValueError("Unexpected root motion")
    motion = take_ref(delta, 0) + bytes(8)
    if any(delta):
        ds = cursor.take(40)
        size = struct.unpack_from("<H", ds)[0]
        if not (0 < size <= frames) or ds[2]:
            raise ValueError("Unexpected stride")
        motion += ds[:4] + ds[8:32] + take_ref(ds, 32) + cursor.take(7 * (size + 1))
    body = cursor.take(b + 2 * s + 4 * i + 2 * rs + rb)
    return header + label.encode() + b"\0" + parts + motion + body


def dog_clips(zone):
    return [(2, dog_clip(zone, key)) for key in DOG_MOVES]


def dog_image(zone, name):
    start, end = zone.find(name, 40)
    img = zone.b[start : start + 40]
    result = width(take_ref(img, 0) + img[8:32] + take_ref(img, 32), 32)
    result += name.encode() + b"\x00"
    if name.startswith(","):
        if any(img[:8]):
            raise ValueError("Unexpected inline image")
        return result
    tex = zone.b[end : end + 16]
    if tex[-4:] != bytes(4) or tex[8:12] not in (b"DXT1", b"DXT5"):
        raise ValueError("Unrecognized texture storage")
    return result + tex


def dog_material(zone, fur):
    name = "mc/mtl_german_shepherd" + ("_fur" if fur else "")
    start, end = zone.find(name, 120)
    source = Block(zone.b, end)
    mat = zone.b[start : start + 120]
    maps, params, states = mat[80:83]
    technique = ",mc_l_sm_" + ("b" if fur else "r") + "0c0n0s0"
    if maps != 3 or params != 2 or states != (4 if fur else 6) or not zone.find(technique, 0):
        raise ValueError("Missing shepherd shader or texture")
    header = width(
        cast(-1) + mat[8:12] + mat[16:88] + cast(-2) + b"".join(take_ref(mat, i) for i in [96, 104, 112]), 96
    )
    shader = cast(-1) + bytes(200) + technique.encode() + b"\x00"
    images = (
        ("~german_shepherd_fur_spc-rgb&~f50a65d2", ",$identitynormalmap", "german_shepherd_fur_col")
        if fur
        else ("~german_shepherd_spc-rgb&germ~9a54af6d", "german_shepherd_nml", "german_shepherd_col")
    )
    channels = b"".join(source.take(16)[:8] + cast(-2) for _ in range(maps))
    defs = b"".join(dog_image(zone, s) for s in images)
    return header + name.encode() + b"\x00" + shader + channels + defs + source.take(params * 32 + states * 8)


def dog_body(z):
    p, body, refs = make_armature(z, "german_sheperd_dog")
    lods = b"".join(dog_lod(p) for _ in range(4))
    bone_bounds = p.take(56 * 28)
    mat = {key: dog_material(z, i) for i, key in enumerate(sorted(set(refs)))}
    if len(mat) != 2:
        raise ValueError("Unrecognized shepherd materials")
    return body + cast(-2) * len(refs) + b"".join(mat[k] for k in refs) + lods + bone_bounds


def dog_pack(zone):
    model = dog_body(zone)
    label = b"german_sheperd_dog\x00"
    if model.count(label) != 1 or model.index(label) != 304:
        raise ValueError("Unexpected shepherd name")
    outside = model.replace(label, b"bw_patrol_shepherd\x00")
    entries = []
    for _, clip in dog_clips(zone):
        if not clip.startswith(b"german_shepherd_", 88):
            raise ValueError("Unexpected shepherd motion")
        entries.append((2, clip[:88] + b"bw_patrol_" + clip[104:]))
    return native_fixture(zone, entries + [(4, outside)])


def rotor_fire(zone, aim, offset=None):
    suffix = "ads_fire" if aim else "fire"
    label = "viewmodel_bw_rotary_" + suffix
    at, pos = zone.find("viewmodel_m240_hb_" + suffix, 132)
    raw = zone.b[at : at + 132]
    header = bytearray(width(raw[:48] + b"".join(take_ref(raw, i) for i in range(52, 132, 8)), 88))
    source = Block(zone.b, pos)
    count = header[26]
    small, locked = header[22], header[24]
    b, s, i, rb, ri, frames = struct.unpack_from("<6H", header, 4)
    rs, ix = struct.unpack_from("<II", header, 32)
    if (count, frames, ix, ri) != (142, 9, 0, 0) or any(raw[-8:]) or any(header[j] for j in (18, 20, 23)):
        raise ValueError("Unexpected belt fire layout")
    bones = source.take(count * 2)
    extra = struct.pack("<H", zone.slots.index("tag_barrel_rotate"))
    if any(bones[j : j + 2] == extra for j in range(0, len(bones), 2)):
        raise ValueError("Barrel joint already referenced")
    notes = source.take(8 * header[27])
    indices = bytearray(source.take(b))
    sizes = source.take(s * 2)
    offsets = source.take(i * 4)
    quats = source.take(rs * 2)
    moves = source.take(rb)
    rotation = header[19]
    slot = header[17] + rotation
    lengths = struct.unpack_from("<" + str(rotation) + "H", sizes)
    position = sum(1 + n for n in lengths)
    if 4 * position != rs or rotation + 4 * header[21] + small != s or 6 * small + 3 * locked != i:
        raise ValueError("Unexpected hand or belt track")
    # The translation indices refer to slots in the rotation table.
    k = position
    if offset is not None:
        torso = zone.slots.index("tag_torso")
    moved = False
    visited = set()
    for j in range(count):
        ref = indices[k]
        if ref in visited or ref >= count:
            raise ValueError("Duplicate translation index")
        visited.add(ref)
        if offset is not None and struct.unpack_from("<H", bones, ref * 2)[0] == torso:
            from field_rotary import shift_torso

            if moved or not small <= j < small + locked:
                raise ValueError("Unexpected torso motion during fire")
            at = 12 * (2 * small + (j - small))
            point = struct.unpack_from("<3f", offsets, at)
            shifted = struct.pack("<3f", *shift_torso(point, offset))
            offsets = offsets[:at] + shifted + offsets[at + 12 :]
            moved = True
        if ref >= slot:
            indices[k] += 1
        k += 1
        if j < small:
            n = struct.unpack_from("<H", sizes, 2 * (s - small + j))[0]
            k += n + 1
    if offset is not None and not moved:
        raise ValueError("Missing torso in firing pose")
    if k != b or len(visited) != count:
        raise ValueError("Translation count mismatch")
    bones = bones[: slot * 2] + extra + bones[slot * 2 :]
    sizes = sizes[: rotation * 2] + struct.pack("<H", frames) + sizes[rotation * 2 :]
    indices.append(slot)
    indices[position:position] = bytes(range(frames + 1))
    # Like the belt segments, the cluster pivots in place. Its bind point
    # is already in the model. A second translation would detach the barrels.
    for n in range(frames + 1):
        half = math.pi * n / (6 * 0.052 * 30)
        quats += struct.pack("<4h", round(32767 * math.sin(half)), 0, 0, round(32767 * math.cos(half)))
    for j in (19, 25, 26):
        header[j] += 1
    struct.pack_into("<3H", header, 4, len(indices), len(sizes) // 2, len(offsets) // 4)
    struct.pack_into("<I", header, 32, len(quats) // 2)
    return (
        bytes(header)
        + label.encode()
        + b"\x00"
        + bones
        + notes
        + bytes(indices)
        + sizes
        + offsets
        + quats
        + moves
    )


def base_order():
    """Reconstruct the ordered list of public assets without loading game files."""
    import strike_assets as sa
    import strike_sounds

    entries = [">game,IW4", "techset,,2d"]
    entries.extend("material," + n for n in sa.ICONS.values())
    entries.extend(("material,,mc/mtl_weapon_red_dot2", "material,,mc/mtl_weapon_red_dot3",
                    "material,,mc/mtl_weapon_acog_2_reticle", "material,,mc/mtl_motion_tracker_screen",
                    "techset,,mc_l_sm_r0c0", "techset,,mc_l_sm_r0c0s0"))
    entries.extend("material,mc/" + n for n in sa.arsenal_finishes.PAINT)
    pages = {key: page for page, items in sa.PAGES.items() for key in items}
    for n in sa.FIELD_MODELS:
        material = "material,mc/" + pages.get(n, n)
        if material not in entries:
            entries.append(material)
        if n not in sa.ARM_MODELS:
            entries.append("xmodel," + n)
            continue
        models = ["xmodel," + start + n for start in ("viewmodel_", "weapon_")]
        entries.extend(models)
        if n in sa.INVENTORY:
            if n in sa.arsenal_finishes.COAT:
                entries.extend(f"{model}_{slot}" for model in models for slot in sa.arsenal_finishes.SLOTS)
            entries.extend(("material,card_" + n, "material,hud_" + n))
    import strike_carrier
    entries.extend("xmodel," + n for n in strike_carrier.RIGS)
    import strike_stations
    entries.append("xmodel," + strike_stations.MOUNT)
    entries.extend(
        "xanim,bw_" + clip
        for clip in (
            "dragon_spin",
            "hound_bark",
            "hound_idle",
            "hound_run",
            "hound_trot",
            "osprey_spin",
            "rcxd_drive",
            "rcxd_reverse",
            "rcxd_stop",
            "rover_drive",
            "rover_reverse",
            "rover_stop",
            "scout_spin",
        )
    )
    entries.extend("sound," + key for key in strike_sounds.CUES)
    sa.strike_radio.include(entries)
    entries.extend("material," + key for key in sa.MENU_BINDINGS)
    sa.strike_contacts.register(entries)
    return entries


def link(linker, folder, order, inputs):
    z = folder / "zone_source/mod.zone"
    z.parent.mkdir(parents=True)
    z.write_bytes(("\n".join(order) + "\n").encode("ascii"))
    load = [v for path in inputs for v in ("--load", path)]
    result = subprocess.run(
        [linker, "--no-color", *load, "mod"],
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=240,
    )
    if result.returncode or b"Finished with 0 warnings, 0 errors" not in result.stdout:
        raise ValueError(
            "Check local input inventory and linker: " + result.stdout[-300:].decode("utf-8", "replace")
        )
    buf = (folder / "zone_out/mod/mod.ff").read_bytes()
    payload(buf)
    # As in the public build only the eight-byte wall clock is normalized.
    return buf[:13] + bytes(8) + buf[21:]


def local_order():
    entries = base_order()
    models = ["xmodel,bw_patrol_shepherd", "xmodel,body_complete_sp_juggernaut"]
    clips = ["xanim,bw_patrol_" + n for n in DOG_MOVES]
    import field_rotary
    clips.extend("xanim," + field_rotary.label(key) for key in field_rotary.ACTIONS)
    clips.append("xanim,viewmodel_bw_bolt_reload_empty")
    import field_feed
    clips.extend("xanim," + field_feed.label(key) for key in field_feed.ACTIONS)
    pos = next(i for i, s in enumerate(entries) if s.startswith("xanim,"))
    entries[pos:pos] = models + clips
    return entries


def make_local(game: Path, linker: Path, out: Path, runtime: Path = strike_assets.RUNTIME,
               *, sound_roots=None, classic=None, handling=False, motions=None, text_cues=False, fit_hands=False):
    """Emit one private fastfile outside the repository and game installation."""
    out = out.absolute()
    game = game.resolve()
    root = Path(__file__).resolve().parents[1]
    if (
        out.exists()
        or out.resolve() != out
        or any(out.is_relative_to(r) for r in (root, game, runtime.resolve()))
    ):
        raise ValueError("Choose a fresh local build directory outside the project and game")
    if sound_roots is not None:
        if len(sound_roots) != 2 or any(
            x is None or x.resolve() != x.absolute() or not x.is_dir()
            or x.resolve().is_relative_to(root) or out.is_relative_to(x.resolve()) for x in sound_roots
        ):
            raise ValueError("Select both reviewed audio directories outside the project")
    if motions is not None and (
        not handling or not motions.is_dir() or motions.resolve() != motions.absolute()
        or motions.resolve().is_relative_to(root) or out.is_relative_to(motions.resolve())
    ):
        raise ValueError("Select an external private transfer directory with the complete handling build")
    if motions is not None:
        import field_transfer

        field_transfer.preflight(motions)
    if fit_hands and classic is None:
        raise ValueError("Hand fitting requires both classic weapon inputs")
    if handling and classic is None:
        raise ValueError("Additional weapon handling requires both classic weapon inputs")
    if classic is not None:
        if sound_roots is None:
            raise ValueError("The IW3 and T5 motions require the full sound set")
        classic.check(out)
    program = checked(linker.absolute(), LINKER)
    dog, suit, weapon = [checked(game / key, stamp) for key, stamp in SOURCES]
    reviewed = strike_assets.validate(runtime)["mod.ff"]
    out.mkdir()
    with tempfile.TemporaryDirectory(prefix="inputs-", dir=out) as folder:
        cache = Path(folder)
        public = strike_assets.distribution.write_verified(runtime, "mod.ff", cache / "mod.ff", reviewed)
        verify = link(program, cache / "control", base_order(), [public])
        if verify != public.read_bytes():
            raise ValueError("Local linker does not preserve the reviewed public build")
        del verify
        body = cache / "patrol.ff"
        body.write_bytes(dog_pack(Zone(dog)))
        actions = cache / "motion.ff"
        common = Zone(weapon)
        import field_bolt

        import field_rotary
        tracks = [(2, clip) for clip in field_rotary.actions(common)]
        tracks.append((2, field_bolt.empty(common)))
        import field_feed
        tracks.extend((2, clip) for clip in field_feed.gun_tracks(common))
        actions.write_bytes(native_fixture(common, tracks))
        del common
        order = local_order()
        inputs = [public, body, actions, suit]
        if text_cues:
            import field_text_audio

            field_text_audio.append(game, cache, order, inputs)
        if sound_roots is not None:
            from field_recordings import Sources, recordings
            from field_audio import fixture

            bank = Sources(*sound_roots)
            pairs = recordings(bank)
            added = ["sound," + cue for cue in pairs]
            if set(order).intersection(added):
                raise ValueError("Private sound alias shadows an existing cue")
            sound = cache / "effects.ff"
            sound.write_bytes(fixture(pairs))
            inputs.insert(0, sound)
            order.extend(added)
        updated = link(program, cache / "local", order, inputs)
        if classic is not None:
            from field_classic import extend, plan
            import field_bindings

            updated, cards, cues, extras = extend(
                classic, program, weapon, cache, order, updated,
                handling=(game, bank, sound_roots[1]) if handling else None,
                motions=motions, fit_hands=fit_hands,
            )
            if hashlib.sha256(plan(cards)).hexdigest() != field_bindings.PLAN_SHA:
                raise ValueError("Private animation cues do not match the reviewed weapon bindings")
            for name, info in (("cards.json", cards), ("mix.json", cues), *extras.items()):
                with (out / name).open("x", encoding="ascii") as f:
                    json.dump(info, f, indent=2)
    with (out / "mod.ff").open("xb") as dest:
        dest.write(updated)
    return hashlib.sha256(updated).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("linker", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fit-hands", action="store_true",
                        help="Fit imported hands and transferred shotgun reloads to the receiving IW4 rig")
    parser.add_argument("--text-cues", action="store_true",
                        help="Include the native MW2 typewriter sounds for map ports")
    parser.add_argument("--mw3-main", type=Path)
    parser.add_argument("--bo2-sound", type=Path)
    parser.add_argument("--iw3-zone", type=Path)
    parser.add_argument("--t5-zone", type=Path)
    parser.add_argument("--unlinker", type=Path)
    parser.add_argument("--viewmodels", type=Path)
    parser.add_argument("--handling", action="store_true",
                        help="Also fit the remaining inventory and match existing IW4x weapons")
    parser.add_argument("--motions", type=Path,
                        help="Use the verified private hand animation transfer in a full handling build")
    args = parser.parse_args()
    roots = (args.mw3_main, args.bo2_sound)
    if any(roots) and not all(roots):
        parser.error("The sound option requires both --mw3-main and --bo2-sound")
    rig = (args.iw3_zone, args.t5_zone, args.unlinker, args.viewmodels)
    classic = None
    if any(rig):
        if not (all(rig) and all(roots)):
            parser.error("Use --iw3-zone, --t5-zone, --unlinker and --viewmodels with both sound inputs")
        from field_classic import Inputs

        classic = Inputs(*rig)
    result = make_local(args.game, args.linker, args.output, sound_roots=roots if all(roots) else None,
                        classic=classic, handling=args.handling, motions=args.motions, text_cues=args.text_cues,
                        fit_hands=args.fit_hands)
    print("Private mod.ff SHA-256", result)
