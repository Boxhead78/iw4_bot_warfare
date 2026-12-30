"""Join the three first-person sprint clips of the private Classic build.

Only local action tracks are read. Keep timings, event markers and the
weapon's own run cycle. Re-seat the hands on the actual idle grips where
a converted action jumps between rigs. Never change stock shared clips.
"""

from __future__ import annotations

import math
import re
import struct
import subprocess
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import field_bolt as bolt
import field_carry
import field_classic_io
import field_classic_pose as pose
import field_local as local
import field_sleeves
from field_feed import Motion, add, apply, dot, envelope, inverse, product, scale, sub, unit

FIELDS = ("idleAnim", "sprintInAnim", "sprintLoopAnim", "sprintOutAnim")
WEAPON = "tag_weapon"
KNIFE = "tag_sp_sog_le"
ARMS = {side: tuple(f"j_{part}_{side}" for part in ("shoulder", "elbow", "wrist"))
        for side in ("le", "ri")}


def transform(m, key, t=0):
    return m.p(key, t), m.r(key, t)


def compose(a, b):
    return add(a[0], apply(a[1], b[0])), unit(product(a[1], b[1]))


def relative(a, b):
    r = inverse(a[1])
    return apply(r, sub(b[0], a[0])), unit(product(r, b[1]))


def mix(a, b, amount):
    return pose.blend(a[0], b[0], amount), pose.qblend(a[1], b[1], amount)


def wrist(m, side, t=0):
    sh, el, wr = ARMS[side]
    return compose(compose(transform(m, sh, t), transform(m, el, t)), transform(m, wr, t))


def exceeds(a, b, distance, degrees):
    return (math.dist(a[0], b[0]) > distance or
            abs(dot(a[1], b[1])) < math.cos(math.radians(degrees) / 2))


def discontinuous(idle, enter, loop, exit_):
    """Check all four joins and both grips inside the transferred motion."""
    joins = ((idle, 0, enter), (enter, enter.source.frames, loop),
             (loop, loop.source.frames, exit_), (exit_, exit_.source.frames, idle))
    anchors = (WEAPON, KNIFE, *(k for arm in ARMS.values() for k in arm))
    for a, end, b in joins:
        for key in anchors:
            if key in a.names and key in b.names and exceeds(transform(a, key, end), transform(b, key), .12, 2):
                return True
    for side in ARMS:
        if side == "le" and KNIFE in idle.names:
            continue
        grip = relative(transform(idle, WEAPON), wrist(idle, side))
        for m in (enter, loop, exit_):
            for t in m.frames:
                actual = relative(transform(m, WEAPON, t), wrist(m, side, t))
                if exceeds(actual, grip, .25, 3):
                    return True
    return False


def continuous(rest, incoming, loop, outgoing, *, transferred=False, folded=False):
    """Keep the original path. Filter one-frame donor poses at both cuts."""
    if min(map(len, (incoming, loop, outgoing))) < 5:
        raise ValueError("Too few frames to join a sprint")
    # The converter sometimes copied one end frame of an unrelated idle
    # onto a loop. Derive the join from its two *moving* neighbours.
    run = list(loop[:-1])
    if transferred:
        # The imported loop was faded to an unrelated carrier pose over
        # five samples at each end. Join its two real running poses instead.
        width = max(1, min(5, len(run) // 5))
        a, b = run[-width], run[width]
        for j in range(1 - width, width):
            run[j] = mix(a, b, envelope((j + width) / (2 * width)))
    elif folded:
        # One knife has one moving half-cycle followed by a held frame.
        # Bring it back along that same stroke, keeping both hands in phase.
        for j in range(len(run) // 2 + 1, len(run)):
            run[j] = run[-j]
    else:
        run[0] = mix(run[-1], run[1], .5)
    for _ in range(2):
        run = [mix(v, mix(run[i - 1], run[(i + 1) % len(run)], .5), .5) for i, v in enumerate(run)]

    def bridge(raw, start, end):
        n = len(raw) - 1
        # The source capture occupies the middle. Ease the first and last
        # few frames into the actual resting pose and the repeating track.
        width = min(n / 2, 5)
        path = []
        for i, v in enumerate(raw):
            baseline = mix(start, end, envelope(i / n))
            # Limit residual motion away from the corrected grip trajectory.
            d = math.dist(v[0], baseline[0])
            angle = 2 * math.acos(min(1, abs(dot(v[1], baseline[1]))))
            factor = min(1.0, 2 / max(2, d), .33 / max(.33, angle))
            path.append(mix(baseline, v, factor * envelope(min(i, n - i) / width)))
        for _ in range(2):
            path = [start] + [mix(path[i], mix(path[i - 1], path[i + 1], .5), .5)
                              for i in range(1, n)] + [end]
        return path

    return bridge(incoming, rest, run[0]), run + [run[0]], bridge(outgoing, run[0], rest)


def seat(idle, side, target):
    """Keep the wrist on its handle without stretching either arm bone."""
    shoulder, elbow, hand = ARMS[side]
    advance = sub(target[0], wrist(idle, side)[0])
    shift, (a, b, _) = field_sleeves.retract(
        tuple(idle.r(k, 0) for k in ARMS[side]), (idle.p(elbow, 0), idle.p(hand, 0)), advance)
    return {
        shoulder: (add(idle.p(shoulder, 0), add(advance, shift)), a),
        elbow: (idle.p(elbow, 0), b),
        hand: (idle.p(hand, 0), unit(product(inverse(product(a, b)), target[1]))),
    }


def repair(uid, idle, enter, loop, exit_):
    """Build sprint-only transforms, with a second independent handle for dual knives."""
    actions = (enter, loop, exit_)
    if not discontinuous(idle, *actions):
        return None
    if any((m.names.keys() ^ idle.names.keys()) - {"tag_iron_sight"} for m in actions):
        raise ValueError("Different sprint rig")
    gun = transform(idle, WEAPON)
    grips = {s: relative(gun, wrist(idle, s)) for s in ARMS}
    paths = continuous(gun, *([transform(m, WEAPON, t) for t in m.frames] for m in actions),
                       transferred=uid in field_carry.FORM, folded=uid == "knife2")
    if KNIFE in idle.names:
        # The off-hand knife is a child of the *moving* weapon. Blend the
        # left wrist in torso space and recover the local child afterwards.
        mount = relative(wrist(idle, "le"), compose(gun, transform(idle, KNIFE)))
        left = continuous(wrist(idle, "le"), *([wrist(m, "le", t) for t in m.frames] for m in actions),
                          folded=uid == "knife2")
    result = []
    rest = {k: transform(idle, k) for k in idle.names}
    for i, m in enumerate(actions):
        frames = []
        for t, weapon in enumerate(paths[i]):
            frame = {WEAPON: weapon}
            for side, grip in grips.items():
                target = compose(weapon, grip)
                if side == "le" and KNIFE in idle.names:
                    target = left[i][t]
                    frame[KNIFE] = relative(weapon, compose(target, mount))
                frame.update(seat(idle, side, target))
            frames.append(frame)
        xyz, rotations = {}, {}
        # A sprint has no regrip or magazine exchange. Keep the rig-specific
        # idle offsets for fingers, magazine, sights, sleeves and equipment.
        for name, slot in m.names.items():
            if name not in rest:
                xyz[slot], rotations[slot] = m.source.positions[slot], m.source.rotations[slot]
                continue
            if name not in frames[0]:
                # Leave absent channels absent, e.g. an unanimated optic.
                idx = idle.names[name]
                track, angle = idle.source.positions[idx], idle.source.rotations[idx]
                xyz[slot] = [(0, rest[name][0])] if track else None
                rotations[slot] = angle[:1] if angle else None
                continue
            pos, rot = [], []
            for t, frame in enumerate(frames):
                p, q = frame.get(name, rest[name])
                pos.append((t, p))
                pose.rot_frame(rot, t, q)
            xyz[slot] = pose.compact_track(pos, False)
            rotations[slot] = pose.compact_track(rot, True)
        result.append(replace(m.source, positions=xyz, rotations=rotations))
    return result


class LocalClips:
    """Read inline IW4 x86 clips in a private mod. Common assets are x64."""

    def __init__(self, path):
        self.b = local.payload(path.read_bytes())
        num, table, count, entries = struct.unpack_from("<4I", self.b, 40)
        if not (0 < num < 65536 and 0 < count < 100000 and table == entries == 0xFFFFFFFF):
            raise ValueError("Unexpected Classic fastfile table")
        body = local.Block(self.b, 56)
        self.slots = []
        for (ref,) in struct.iter_unpack("<I", body.take(4 * num)):
            if ref not in (0, 0xFFFFFFFF):
                raise ValueError("Unexpected script string reference")
            self.slots.append(body.string()[:-1].decode("ascii") if ref else "")
        self.offsets = {}
        for match in re.finditer(rb"viewmodel_bw_[a-z0-9_]{2,90}\x00", self.b):
            pos = match.start()
            if pos < 88 or self.b[pos - 88:pos - 84] != b"\xff" * 4:
                continue
            key = match[0][:-1].decode("ascii")
            if key in self.offsets:
                raise ValueError("Ambiguous clip " + key)
            self.offsets[key] = (self.b[pos - 88:pos], match.end())

    def motion(self, name):
        return Motion(self, bolt.decode(self, *self.offsets[name]))


def catalogue(arms):
    """Treat variants as one joint fit only if all their animation names match."""
    groups = {}
    for path, data in arms.items():
        if not path.startswith("weapons/mp/"):
            continue
        row = data.decode("latin1").rstrip("\x00").split("\\")
        if row[0] != "WEAPONFILE":
            raise ValueError("Unexpected weapon " + path)
        if len(row) % 2 == 0 and not row[-1]:
            row.pop()  # Some mounted weapons have a trailing separator.
        fields = dict(zip(row[1::2], row[2::2], strict=True))
        idle, *actions = (fields[k] for k in FIELDS)
        if not any(k.startswith("viewmodel_bw_") for k in actions):
            continue
        ids = [re.fullmatch(r"viewmodel_bw_(?:h|sp|q8)_([a-z0-9]+)_\d+", k) for k in actions]
        if not all(ids) or len({m[1] for m in ids}) != 1 or len(set(actions)) != 3:
            raise ValueError("Inconsistent sprint set for " + path)
        key = ids[0][1]
        entry = groups.setdefault(key, ((idle, *actions), []))
        if entry[0] != (idle, *actions):
            raise ValueError("Different grip for " + path)
        entry[1].append(path)
    return groups


def playlist(unlinker, folder, archive):
    result = subprocess.run([unlinker, "--skip-obj", "--no-color", "--list", archive],
                            cwd=folder, capture_output=True, timeout=180)
    if result.returncode or b"Finished with 0 warnings, 0 errors" not in result.stdout:
        raise ValueError("Could not verify local inventory")
    rows = [s.replace(", ", ",", 1).replace("techniqueset,", "techset,", 1)
            for s in result.stdout.decode("latin1").splitlines() if re.match("^[a-z]+, ", s)]
    return [">game,IW4", *rows]


def store(reel, zone, label, clip):
    def slot(i):
        return reel.slot(zone.slots[i])

    reel.store(label, replace(clip, notes=[(slot(i), t) for i, t in clip.notes],
                              rotations={slot(i): v for i, v in clip.rotations.items()},
                              positions={slot(i): v for i, v in clip.positions.items()}))


def signature(zone, key):
    """Compare by joint names. Linking can reorder the script string table."""
    m = zone.motion(key)
    clip = m.source
    return (clip.frames, clip.head[16], clip.head[40:48],
            [(zone.slots[i], t) for i, t in clip.notes],
            {name: (clip.rotations[i], clip.positions[i]) for name, i in m.names.items()})


def verify(before, after, groups, changed, idle):
    """Check the final, re-linked clips after quantization, including the loop seam."""
    if before.offsets.keys() != after.offsets.keys():
        raise ValueError("Motion inventory changed")
    targets = {k for uid in changed for k in groups[uid][0][1:]}
    for key in before.offsets.keys() - targets:
        if signature(before, key) != signature(after, key):
            raise ValueError("Unrelated action changed on " + key)
    for uid, ((rest, *labels), _) in groups.items():
        if uid not in changed:
            continue
        start = idle(rest)
        run = [after.motion(k) for k in labels]
        if discontinuous(start, *run):
            raise ValueError("Sprint seam or grip remains on " + uid)
        if KNIFE in start.names:
            handle = relative(wrist(start, "le"), compose(transform(start, WEAPON), transform(start, KNIFE)))
            for m in run:
                for t in m.frames:
                    blade = compose(transform(m, WEAPON, t), transform(m, KNIFE, t))
                    if exceeds(relative(wrist(m, "le", t), blade), handle, .04, .1):
                        raise ValueError("Off-hand knife slipped on " + uid)
        for key, m in zip(labels, run, strict=True):
            orig = before.motion(key)
            a, b = orig.source, m.source
            if (a.frames != b.frames or a.head[16] != b.head[16] or a.head[40:48] != b.head[40:48]
                    or orig.names.keys() != m.names.keys()
                    or [(before.slots[i], t) for i, t in a.notes] != [(after.slots[i], t) for i, t in b.notes]):
                raise ValueError("Timing, rig or event changed on " + key)


def build(base, arms, common, oat, destination):
    """Build into an empty work directory only. Never touch the installed packages."""
    import paired_release

    destination = Path(destination).absolute()
    if destination.exists() or destination.resolve() != destination:
        raise ValueError("Use a new private sprint directory")
    base = local.checked(base, paired_release.ASSETS["mod.ff"])
    common = local.Zone(local.checked(common, local.SOURCES[2][1]))
    linker = local.checked(oat / "Linker.exe", local.LINKER)
    unlinker = local.checked(oat / "Unlinker.exe", field_classic_io.UNLINKER)
    groups = catalogue(arms)
    src = LocalClips(base)
    reel = pose.Reel()
    changed = {}

    @lru_cache(None)
    def idle(key):
        if key in src.offsets:
            return src.motion(key)
        return Motion(common, bolt.read(common, key, ""))

    for uid, ((rest, *labels), variants) in sorted(groups.items()):
        clips = repair(uid, idle(rest), *(src.motion(k) for k in labels))
        if clips is None:
            continue
        changed[uid] = len(variants)
        for name, clip in zip(labels, clips, strict=True):
            store(reel, src, name, clip)
    if not changed:
        raise ValueError("No matching Classic sprint sets")
    destination.mkdir()
    sequence = playlist(unlinker, destination, base)
    if len(sequence) - 1 != struct.unpack_from("<I", src.b, 48)[0]:
        raise ValueError("Incomplete linker inventory")
    overlay = destination / "sprint.ff"
    overlay.write_bytes(reel.fixture())
    # Only the named sprint records are supplied by the overlay. Keep the
    # input order and use the original archive for everything else.
    data = local.link(linker, destination, sequence, [overlay, base])
    output = destination / "zone_out/mod/mod.ff"
    output.write_bytes(data)
    if playlist(unlinker, destination, output) != sequence:
        raise ValueError("Sprint link changed the asset list")
    verify(src, LocalClips(output), groups, changed, idle)
    return output, changed
