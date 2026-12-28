"""Fit local hand tracks to the authored weapon rigs and IW4 player arms."""

from __future__ import annotations

import collections
import json
import math
import re
import struct
from math import hypot
from types import SimpleNamespace

import arsenal_profiles as ap
import field_feed as fd
import field_local as loc
from field_bolt import Clip, decode, pack, read
from field_feed import add, apply, dot, envelope, inverse, product, reach, scale, sub, unit


def targets(q):
    return {
        a: v.lower() for a, v in q.items() if a.endswith("Anim") and v and v.lower().startswith("viewmodel_")
    }


def foreign_clip(z, q):
    h, _, _, r = z.anim(q)
    return decode(z, h, r)


def wrist(m, t, side):
    sh, el, wr = ("j_" + s + "_" + side for s in ("shoulder", "elbow", "wrist"))
    p = fd.add(
        m.p(sh, t),
        fd.add(fd.apply(m.r(sh, t), m.p(el, t)), fd.apply(fd.product(m.r(sh, t), m.r(el, t)), m.p(wr, t))),
    )
    return fd.apply(fd.inverse(m.r("tag_weapon", t)), fd.sub(p, m.p("tag_weapon", t)))


def xrig(z, uid):
    cfg = z.definition(uid)
    name = cfg["gunModel"].encode("ascii") + b"\0"
    b = z.b
    offset = 252 if z.black else 220
    at = b.index(name)
    if not (b[at - offset : at - offset + 4] == b"\xff" * 4):
        raise ValueError(name)
    n, roots = b[at - offset + 4 : at - offset + 6]
    ids = struct.unpack_from("<%dH" % n, b, at + len(name))
    tags = [z.slots[i] for i in ids]
    if not (tags[0] == "j_gun"):
        raise ValueError(tags[:2])
    non = n - roots
    start = at + len(name) + 2 * n
    parents = b[start : start + non]
    pos = start + 9 * non
    mat = pos + 16 * non + n
    result = {}
    for i, k in enumerate(tags):
        q = struct.unpack_from("<8f", b, mat + 32 * i)
        if not 0.95 <= sum(x * x for x in q[:4]) <= 1.05:
            raise ValueError((uid, k, q))
        result[k] = (
            tags[i - parents[i - roots]] if i >= roots else "-",
            tuple(round(x, 4) for x in q[4:7]),
            q[:4],
        )
    return result


def read_mesh(folder, filename):
    if not re.fullmatch(r"viewmodel_bw_[a-z0-9_]+", filename):
        raise ValueError("Unexpected viewmodel")
    path = folder / (filename + ".glb")
    if path.resolve() != path.absolute() or not path.is_file():
        raise ValueError("Missing or redirected weapon mesh")
    with path.open("rb") as f:
        magic, version, total, length, chunk = struct.unpack("<4sIII4s", f.read(20))
        if (
            magic != b"glTF"
            or version != 2
            or chunk != b"JSON"
            or total != path.stat().st_size
            or not 1 <= length <= min(8 * 1024 * 1024, total - 20)
        ):
            raise ValueError(f"Bad GLB header {filename}")
        return json.loads(f.read(length))


IDENTITY = (0.0, 0.0, 0.0, 1.0)
ZERO = (0.0, 0.0, 0.0)


def blend(a, b, t):
    return add(a, scale(sub(b, a), t))


def qblend(a, b, t):
    return unit(blend(a, scale(b, -1) if dot(a, b) < 0 else b, t))


def compact_track(track, rot):
    if not track:
        return None
    if len(track) == 1:
        return track
    first = track[0][1]
    eps = 1 if rot else 0.0001
    if all(max(map(abs, sub(val, first))) <= eps for t, val in track[1:]):
        return track[:1]
    return track


def armquat(m, t, side):
    sh, el, wr = ("j_" + s + "_" + side for s in ("shoulder", "elbow", "wrist"))
    return product(inverse(m.r("tag_weapon", t)), product(product(m.r(sh, t), m.r(el, t)), m.r(wr, t)))


def rel(m, t, key):
    return apply(inverse(m.r("tag_weapon", t)), sub(m.p(key, t), m.p("tag_weapon", t)))


def armfit(m, t, side, delta):
    s, e, w = ("j_" + k + "_" + side for k in ("shoulder", "elbow", "wrist"))
    x, y, z = (m.r(k, t) for k in (s, e, w))
    a, b = m.p(e, t), m.p(w, t)
    full = add(apply(x, a), apply(product(x, y), b))
    desired = add(full, delta)
    near, far = abs(hypot(*a) - hypot(*b)) + 0.08, hypot(*a) + hypot(*b) - 0.12
    length = hypot(*desired)
    if length > far or length < near:
        new = scale(unit(desired), max(near, min(length, far)))
        offset = sub(desired, new)
        desired = new
    else:
        offset = ZERO
    if hypot(*delta) < 0.00025:
        return ZERO, (x, y, z)
    try:
        return offset, reach((x, y, z), (a, b), desired, side)
    except ValueError:
        return delta, (x, y, z)


class Reel:
    def __init__(self):
        self.slots = [""]
        self.lookup = {"": 0}
        self.actions = {}

    def slot(self, key):
        if key not in self.lookup:
            if not re.fullmatch("[a-z0-9_]+", key) or len(key) > 62:
                raise ValueError(("slot", key))
            self.lookup[key] = len(self.slots)
            self.slots.append(key)
        return self.lookup[key]

    def store(self, label, clip):
        fps = struct.unpack_from("<f", clip.head, 40)[0]
        buf = pack(clip, label, fps)
        if label in self.actions and buf != self.actions[label]:
            raise ValueError("action name collision")
        self.actions[label] = buf
        # Read every packed track back independently of the in-game loader.
        c = decode(SimpleNamespace(slots=self.slots, b=buf), buf[:88], 89 + len(label))
        if not (c.frames == clip.frames and c.rotations == clip.rotations and len(c.notes) == len(clip.notes)):
            raise ValueError(
                "Invalid data for c.frames==clip.frames and c.rotations==clip.rotations and len(c.notes)"
            )
        for n, m in zip(c.notes, clip.notes):
            if not (m[0] == n[0] and abs(m[1] - n[1]) < 0.0000001):
                raise ValueError("Invalid data for m[0]==n[0] and abs(m[1]-n[1])<.0000001")
        for k, tr in c.positions.items():
            r = clip.positions[k]
            if not (len(tr or []) == len(r or [])):
                raise ValueError("Invalid data for len(tr or [])==len(r or [])")
            if tr:
                if not (all(t == u and max(map(abs, sub(v, w))) < 0.02 for (t, v), (u, w) in zip(tr, r))):
                    raise ValueError(
                        "Invalid data for all(t==u and max(map(abs,sub(v,w)))<.02 for(t,v),(u,w)in zip(tr,r))"
                    )
        return label

    def fixture(self):
        return loc.native_fixture(
            self, [(2, k) for k in self.actions.values()], temp=2048 + max(map(len, self.actions.values()))
        )


def pivot(z, cl, tag="tag_clip"):
    m = fd.Motion(z, cl)
    if tag not in m.names:
        return None
    last = m.p(tag, cl.frames)
    d = [hypot(*sub(m.p(tag, t), last)) for t in m.frames]
    if max(d) < 0.95:
        return None
    k = max(i for i, s in enumerate(d) if s > 0.31) + 1
    if k >= cl.frames - 1:
        return None
    return k


def rephase(old, n, j):
    if old is None:
        return (lambda t: t), (lambda t: t)
    a, b = old / n, j / n
    if not 0 < a < 1 or not 0 < b < 1:
        raise ValueError("Invalid seat")

    def warp(t, start, end):
        return t * end / start if t <= start else end + (t - start) * (1 - end) / (1 - start)

    return (lambda t: warp(t, a, b)), (lambda t: n * warp(t / n, b, a))


def reload_plan(z, uid, q):
    profile = ap.PROFILES[uid]
    candidates = {}
    if uid in ("w1200", "r700", "stakeout", "hs10"):
        return None, {}
    # On the belt-fed actions, the latch must close behind the belt.
    # On the break action the round is seated before the barrels return.
    fixed = {
        "m60": (204, 281),
        "m60e4": (214, 291),
        "m249saw": (134, 155),
        "python": (61, 93),
        "olympia": (80, 130),
    }
    for k, ms in [("reloadAnim", profile.reload), ("reloadEmptyAnim", profile.empty)]:
        if k not in q or not q[k]:
            continue
        cl = foreign_clip(z, q[k])
        if uid in fixed:
            f, expected = (115, 168) if uid == "olympia" and k == "reloadEmptyAnim" else fixed[uid]
            if expected != cl.frames:
                raise ValueError((uid, k, cl.frames))
        elif uid == "mpl":
            f = next(round(t * cl.frames) for i, t in cl.notes if z.slots[i].endswith("mpl_mag_in")) + 1
        else:
            f = pivot(z, cl, {"asp": "j_clip_empty", "psg1": "tag_clip_small"}.get(uid, "tag_clip"))
        if f:
            candidates[k] = (f, cl.frames, ms)
    if not candidates:
        return None, {}
    target = round(sum(ms * f / n for f, n, ms in candidates.values()) / len(candidates))
    # There is only one reloadAddTime for both animations. Leave time to
    # finish both actions after the magazine locks, particularly on the L96.
    target = min(target, min(round(ms * (0.25 + 0.75 * f / n)) for f, n, ms in candidates.values()))
    seats = {k: (f, round(n * target / ms)) for k, (f, n, ms) in candidates.items()}
    if any(y <= 0 or y >= candidates[k][1] for k, (x, y) in seats.items()):
        raise ValueError((uid, candidates, seats))
    return target, seats


def rig_for(folder, q):
    nodes = read_mesh(folder, q["gunModel"])["nodes"]
    return {
        p["name"]: tuple(p.get("translation", ZERO))
        for p in nodes
        if p.get("name", "").startswith(("tag_", "j_", "bullet_joint"))
    }


def lower_elbow(angles, lengths, amount):
    """Keep the M249 elbow below the view while the hand lays the belt."""
    a, b, c = angles
    upper, fore = lengths
    elbow = apply(a, upper)
    wrist = add(elbow, apply(product(a, b), fore))
    axis = unit(wrist)
    center = scale(axis, dot(elbow, axis))
    offset = sub(elbow, center)
    # Rotate around the shoulder-wrist axis without changing the elbow
    # angle, the reach of either segment or the wrist orientation.
    target = (0.0, 0.6, -1.0)
    pole = sub(target, scale(axis, dot(axis, target)))
    if min(hypot(*offset), hypot(*pole)) < 0.001:
        return angles
    guide = unit(blend(unit(offset), unit(pole), amount))
    moved = add(center, scale(guide, hypot(*offset)))
    new_a = product(fd.turn(elbow, moved), a)
    new_b = product(fd.turn(sub(wrist, elbow), sub(wrist, moved)), product(a, b))
    return new_a, product(inverse(new_a), new_b), product(inverse(new_b), product(product(a, b), c))


class Grip:
    def __init__(self, src, base, mesh, bind):
        self.src = src
        self.base = base
        self.mesh = mesh
        self.ri = wrist(src, 0, "ri")
        self.le = wrist(src, 0, "le")
        self.tr = wrist(base, 0, "ri")
        self.tl = wrist(base, 0, "le")
        self.rdr = {s: product(inverse(armquat(src, 0, s)), armquat(base, 0, s)) for s in ("ri", "le")}
        self.deltaR = product(inverse(src.r("tag_weapon", 0)), base.r("tag_weapon", 0))
        self.shift = sub(
            add(base.p("tag_weapon", 0), apply(base.r("tag_weapon", 0), self.tr)),
            add(src.p("tag_weapon", 0), apply(src.r("tag_weapon", 0), self.ri)),
        )
        self.mag = bind.get("tag_clip", ("-", ZERO))[1]
        self.magBase = src.p("tag_clip", 0) if "tag_clip" in src.names else ZERO
        self.slot = mesh.get("tag_clip", ZERO)
        self.bolt = bind.get("j_bolt", ("-", ZERO))[1]
        self.charge = mesh.get("j_bolt", self.bolt)

    def map_parts(self, uid, bind):
        self.uid = uid
        self.bones = bind
        self.clip = {
            "asp": "j_clip_empty",
            "psg1": "tag_clip_small",
            "olympia": "j_bolt",
            "python": "j_bolt",
        }.get(uid, "tag_clip")
        self.mag = bind.get(self.clip, ("-", ZERO))[1]
        self.magBase = self.src.p(self.clip, 0) if self.clip in self.src.names else ZERO
        if uid == "olympia":
            self.slot = self.mesh["j_reload"]
        if uid == "python":
            self.slot = add(self.mesh["j_cylinder_rot"], self.mesh["j_cylinder"])

    def belt_feed(self, m, t, result):
        # IW3 uses a quarter-turn bind pose on its lid and the first cartridge.
        # Each subsequent link bends in that local basis. Preserve the spacing
        # of the authored chain and the resting curve of the M240 contact rig.
        for target, source in (("j_ammo_cover", "j_ammocover"), ("j_reload", "j_bolt")):
            if source not in m.names:
                continue
            swing = product(m.r(source, t), inverse(self.src.r(source, 0)))
            result[target] = (sub(m.p(source, t), self.src.p(source, 0)), swing)
        base = IDENTITY
        instant = IDENTITY
        anchor = IDENTITY
        last = IDENTITY
        for i in range(14):
            source = "j_chain_bullets" + str(i)
            target = "j_ammo_0" + str(i + 1)
            if source not in m.names or target not in self.mesh:
                break
            base = product(base, self.src.r(source, 0))
            instant = product(instant, m.r(source, t))
            anchor = product(anchor, self.base.r(target, 0))
            angle = product(product(instant, inverse(base)), anchor)
            turn = product(inverse(last), angle)
            pos = self.base.p(target, 0)
            if not i:
                pos = add(pos, sub(m.p(source, t), self.src.p(source, 0)))
            result[target] = pos, turn
            last = angle

    def wheel(self, m, t, result):
        # The source loader moves in the cylinder's local space. The target
        # loader and cartridges are separate siblings of the crane.
        anchor = self.bones["tag_clip"][1]
        pivot = self.mesh["j_cylinder_rot"]
        turn = m.r("tag_clip", t) if "tag_clip" in m.names else IDENTITY
        spin = m.r("j_bolt", t) if "j_bolt" in m.names else IDENTITY
        origin = add(pivot, apply(turn, self.mesh["j_cylinder"]))
        source = add(anchor, apply(turn, sub(self.mag, anchor)))
        result["j_cylinder_rot"] = (ZERO, turn)
        result["j_cylinder"] = (ZERO, spin)
        both = product(turn, spin)
        for target, k in (("j_speed_loader", "tag_speedloader"), ("j_cylinder_ammo", "tag_bullets")):
            if k not in m.names or not 1 <= math.dist(m.p(k, t), ZERO) < 50:
                result[target] = ((-55.0, 0.0, -37.0), IDENTITY)
                continue
            bone, rest, q = self.bones[k]
            if not (bone == "j_bolt"):
                raise ValueError("Invalid data for bone=='j_bolt'")
            point = apply(both, add(sub(rest, self.mag), m.p(k, t)))
            shift = (0.80, 0.0, 0.0) if k == "tag_speedloader" else (0.38, 0.0, 0.0)
            if k == "tag_bullets" and m.source.frames == 93 and t >= 62:
                result[target] = ((-55.0, 0.0, -37.0), IDENTITY)
                continue
            if k == "tag_bullets" and m.source.frames == 93 and t >= 58:
                point = blend(add(point, shift), ZERO, envelope((t - 58) / 3.0))
            else:
                point = add(point, shift)
            result[target] = (sub(add(point, origin), self.mesh[target]), product(both, product(q, m.r(k, t))))
        return sub(origin, source)

    def fixed_arm(self, m, t, side, d, amount):
        # Keep the original joint chain, allowing the shoulder to move on
        # reaching the work envelope. The wrist follows the gun or magazine.
        root = add(m.p("j_shoulder_" + side, t), self.shift)
        if self.uid == "m249saw" and side == "le":
            destination = add(self.base.p("j_shoulder_le", 0), (-3.75, 1.65, -3.48))
            d = add(d, sub(root, destination))
            root = destination
        rest, pose = armfit(m, t, side, d)
        sh, el, wr = ("j_" + k + "_" + side for k in ("shoulder", "elbow", "wrist"))
        if self.uid == "m249saw" and side == "le":
            pose = lower_elbow(pose, (m.p(el, t), m.p(wr, t)), 0.78)
        qr = product(pose[2], qblend(IDENTITY, self.rdr[side], amount))
        return {sh: (add(root, rest), pose[0]), el: (m.p(el, t), pose[1]), wr: (m.p(wr, t), qr)}

    def pose(self, m, t):
        a = m.r("tag_weapon", t)
        b = product(a, self.deltaR)
        span = sub(apply(a, self.ri), apply(b, self.tr))
        shift = add(span, self.shift)
        result = {"tag_weapon": (add(m.p("tag_weapon", t), shift), b)}
        result.update(self.fixed_arm(m, t, "ri", ZERO, 1.0))
        left = wrist(m, t, "le")
        hand = envelope(1 - math.dist(left, self.le) / 3.2)
        relaxed = add(span, sub(apply(b, self.tl), apply(a, self.le)))
        around = add(span, sub(apply(b, self.slot), apply(a, add(self.mag, self.magBase))))
        if "j_bolt" in self.mesh and "j_bolt" in m.names:
            amount = envelope(1 - math.dist(left, add(self.bolt, m.p("j_bolt", t))) / 4)
            around = blend(around, add(span, sub(apply(b, self.charge), apply(a, self.bolt))), amount)
        if self.uid == "python":
            motion = self.wheel(m, t, result)
            around = add(span, apply(b, motion))
        elif self.uid == "olympia":
            for out, k in (("j_le_bullet", "j_shell_top"), ("j_ri_bullet", "j_shell_bottom")):
                if k in m.names:
                    result[out] = (m.p(k, t), m.r(k, t))
                else:
                    result[out] = (ZERO, IDENTITY)
            if "j_bolt" in m.names:
                result["j_reload"] = (ZERO, m.r("j_bolt", t))
        elif self.clip in m.names and "tag_clip" in self.mesh:
            key = self.clip
            if self.uid == "asp" and "j_clip_full" in m.names and t < 21:
                key = "j_clip_full"
            vec = sub(m.p(key, t), self.magBase)
            if self.uid == "mpl" and m.source.frames in (80, 108):
                entry = 59 if m.source.frames == 80 else 58
                settle = envelope((t - entry + 1) / 2.5)
                vec = scale(vec, 1 - settle)
            result["tag_clip"] = (vec, m.r(key, t))
        if self.uid == "m249saw":
            self.belt_feed(m, t, result)
        if self.uid in ("w1200", "stakeout"):
            # In these two rigs the left arm supports the receiver while the
            # trigger hand loads loose rounds. The stowed position in idle is
            # unrelated to the tube entrance.
            around = add(span, apply(b, sub(self.slot, self.mag)))
            if "j_pump" in m.names:
                result["j_pump"] = (sub(m.p("j_pump", t), self.src.p("j_pump", 0)), m.r("j_pump", t))
            if "tag_clip" in m.names:
                pos = m.p("tag_clip", t)
                if self.changing:
                    distance = envelope((1.45 - pos[0]) / 2.3)
                    dx = apply(inverse(b), sub(apply(a, self.mag), span))
                    pos = add(pos, scale(sub(dx, self.slot), distance))
                else:
                    pos = (3.0, 0.0, 1.4)
                result["tag_clip"] = pos, m.r("tag_clip", t)
        if self.uid == "rpk" and "tag_clip" in m.names:
            # The RPK's old pivot lies inside the curved magazine. Our magazine
            # is parented at the catch, so rotate about the physical grip point.
            grip = sub((5.96, -0.365, -4.28), self.slot)
            raw, rot = result["tag_clip"]
            result["tag_clip"] = add(raw, sub(grip, apply(rot, grip))), rot
            around = add(around, apply(b, grip))
        if self.uid == "l96a1" and "tag_bolt" in m.names and "tag_bolt_handle" in m.names:
            result["j_bolt"] = (m.p("tag_bolt", t), product(m.r("tag_bolt", t), m.r("tag_bolt_handle", t)))
        result.update(self.fixed_arm(m, t, "le", blend(around, relaxed, hand), hand))
        return result


def rot_frame(track, frame, q):
    sign = -1.0 if track and dot(q, track[-1][1]) < 0 else 1.0
    track.append((frame, tuple(round(x * 32767 * sign) for x in unit(q))))


def resample_track(track, frames, backward, rot):
    if not track or len(track) <= 1:
        return track
    result = []
    for t in range(frames + 1):
        v = fd.along(track, backward(t), rot)
        if rot:
            rot_frame(result, t, v)
        else:
            result.append((t, v))
    return compact_track(result, rot)


def motion_raw(a, tag, rot):
    return (a.source.rotations if rot else a.source.positions)[a.names[tag]]


def restage(pose, m, t, grip, turn, move):
    # Pivot about the firing wrist. Resolve the elbow in its own plane and
    # preserve the hand's world orientation relative to the carried object.
    def at(arm):
        shoulder, elbow, wrist = arm
        root, x = pose[shoulder]
        upper, y = pose[elbow]
        lower, z = pose[wrist]
        return add(root, add(apply(x, upper), apply(product(x, y), lower))), product(product(x, y), z)

    def chain(side):
        return ["j_" + i + "_" + side for i in ("shoulder", "elbow", "wrist")]

    center = at(chain("ri"))[0]

    def carry(p):
        return add(add(center, apply(turn, sub(p, center))), move)

    point, q = pose["tag_weapon"]
    pose["tag_weapon"] = carry(point), product(turn, q)
    for side in ("ri", "le"):
        sh, el, wr = chain(side)
        pos, orient = at((sh, el, wr))
        s = m.p(sh, t)
        x = m.r(sh, t)
        ref = add(add(s, grip.shift), add(apply(x, m.p(el, t)), apply(product(x, m.r(el, t)), m.p(wr, t))))
        rest, (a, b, c) = armfit(m, t, side, sub(carry(pos), ref))
        pose[sh] = (add(add(s, grip.shift), rest), a)
        pose[el] = (m.p(el, t), b)
        pose[wr] = (m.p(wr, t), product(inverse(product(a, b)), product(turn, orient)))
        end, _ = at((sh, el, wr))
        if math.dist(end, carry(pos)) > 0.003:
            raise ValueError(("wrist", side, t, math.dist(end, carry(pos))))
    return pose


def extra_tracks(g, m):
    # Resolve local animated parts by their role on the matching rig.
    fields = {}
    for destination, source in (
        ("j_reload", "j_charging_handle"),
        ("j_reload", "j_bolt"),
        ("j_reload_plate", "j_load"),
        ("j_bolt", "tag_bolt"),
        ("tag_clip", "tag_clip_small"),
        ("j_main_cover", "j_reload_cover"),
        ("j_bullet_cover", "j_lid"),
        ("j_back_switch", "j_switch"),
    ):
        if (
            destination not in fields
            and destination in g.mesh
            and source in m.names
            and destination not in m.names
        ):
            fields[destination] = source
    if g.uid == "g36c" and "j_bolt_2" in m.names:
        fields["j_reload"] = "j_bolt_2"
    if g.uid in ("m60", "m60e4") and "j_bullets0" in m.names:
        for i in range(14):
            if "j_bullet" + str(i + 1) in g.mesh and "j_bullets" + str(i) in m.names:
                fields["j_bullet" + str(i + 1)] = "j_bullets" + str(i)
    return fields


def action_clip(z, r, g, cl, seat, note):
    m = fd.Motion(z, cl)
    a = g.base
    now, back = rephase(seat[0], cl.frames, seat[1]) if seat else rephase(None, 0, None)
    positions = {}
    rotations = {}
    # Retain MW2-only tracks such as sleeves and the digital sight mount.
    extra = extra_tracks(g, m)
    for key in sorted(set(a.names) | set(g.mesh).intersection(m.names) | set(extra)):
        if key == "tag_clip_02":
            positions[r.slot(key)] = [(0, (-39.0, 0.0, -27.0))]
            rotations[r.slot(key)] = None
            continue
        original = extra.get(key, key)
        copied = original in m.names and (
            key.startswith("j_")
            or key in ("tag_camera", "tag_weapon", "tag_clip", "tag_knife_attach")
            or key in g.mesh
        )
        one = m if copied else a
        for rot, field in ((0, positions), (1, rotations)):
            track = motion_raw(one, original if copied else key, rot)
            if not copied:
                track = track[:1] if track else None
            elif seat:
                track = resample_track(track, cl.frames, back, rot)
            field[r.slot(key)] = track
    q = {}
    p = {}
    for t in m.frames:
        u = back(t)
        pose = g.pose(m, u)
        if seat and g.uid in ("m4commando", "m16classic"):
            fraction = u / cl.frames
            lift = envelope(fraction / 0.24) * envelope((1 - fraction) / 0.27)
            if lift > 0:
                angle = 0.21 * lift
                rot = (math.sin(angle), 0.0, 0.0, math.cos(angle))
                shift = (2.65, -0.43, 1.55)
                if g.uid == "m4commando":
                    # Swing the short stock outside the eye ray. The original
                    # weapon points inward, covering the catch on our rig.
                    yaw, pitch = 0.325 * lift, -0.052 * lift
                    rot = product((0.0, math.sin(pitch), 0.0, math.cos(pitch)), rot)
                    rot = product((0.0, 0.0, math.sin(yaw), math.cos(yaw)), rot)
                    shift = (2.75, -1.55, 3.34)
                pose = restage(pose, m, u, g, rot, scale(shift, lift))
        if g.uid == "hs10" and g.changing:
            # One continuous hold from the first round to the last.
            fraction = u / cl.frames
            if cl.frames == 52:
                lift = envelope(fraction / 0.55)
            elif cl.frames == 41:
                lift = envelope((1 - fraction) / 0.58)
            elif cl.frames == 30:
                lift = 1.0
            else:
                raise ValueError(f"Unknown HS10 reload stage {cl.frames}")
            pose = restage(pose, m, u, g, IDENTITY, scale((3.75, 2.4, 1.76), lift))
        for key, (pv, qv) in pose.items():
            i = r.slot(key)
            p.setdefault(i, []).append((t, pv))
            rot_frame(q.setdefault(i, []), t, qv)
    for k in q:
        positions[k] = compact_track(p[k], False)
        rotations[k] = compact_track(q[k], True)
    notes = []
    for sid, t in cl.notes:
        if z.slots[sid] in ("sndnt#fly_gear_reload_plr", "sndnt#fly_gear_reload_pl"):
            # Do not let a generic cloth accent stop an adjacent mechanical note.
            if any(
                -0.11 < t - when < 0.145
                and z.slots[k].startswith("sndnt#")
                and not z.slots[k].startswith("sndnt#fly_gear")
                for k, when in cl.notes
            ):
                continue
        n = note(z.slots[sid], now(t))
        if n:
            notes.append((r.slot(n), now(t)))
    return Clip(cl.head, cl.frames, notes, rotations, positions)


def new_set(z, local, r, uid, meshes, handle):
    q = z.definition(uid)
    mw = ap.definition(ap.PROFILES[uid], ())
    if uid == "python":
        q = z.definition(uid, "_speed")
    mesh = rig_for(meshes, mw)
    bind = xrig(z, uid)
    idle = foreign_clip(z, q["idleAnim"])
    a = fd.Motion(z, idle)
    b = (
        fd.Motion(z, foreign_clip(z, mw["idleAnim"]))
        if uid == "r700"
        else fd.Motion(local, read(local, mw["idleAnim"], ""))
    )
    grip = Grip(a, b, mesh, bind)
    grip.map_parts(uid, bind)
    target, seats = reload_plan(z, uid, q)
    result = {}
    stamps = collections.defaultdict(list)
    names = {}

    def cue(k, ts):
        if k == "end":
            return "end"
        if k.startswith("rmbnt#"):
            return None
        if z.black and not k.startswith("sndnt#"):
            raise ValueError((uid, k))
        sound = k.split("#")[-1]
        if uid == "kiparis" and sound == "fly_kiparis_futz":
            return None
        if k not in names:
            alias = handle(sound)
            if alias:
                names[k] = alias
            else:
                raise ValueError(f"Missing note {sound}")
        stamps[field].append([names[k], ts])
        return names[k]

    entries = []
    for field, label in targets(q).items():
        if field in ("adsUpAnim", "adsDownAnim", "meleeAnim", "meleeChargeAnim"):
            continue
        if field not in mw and field not in ("emptyIdleAnim",):
            continue
        if (label, seats.get(field)) not in entries:
            entries.append((label, seats.get(field)))
            cl = foreign_clip(z, label)
            grip.changing = field.startswith("reload")
            new = action_clip(z, r, grip, cl, seats.get(field), cue)
            name = "viewmodel_bw_h_" + uid + "_" + str(len(entries))
            r.store(name, new)
        result[field] = "viewmodel_bw_h_" + uid + "_" + str(1 + entries.index((label, seats.get(field))))
    if target:
        result["reloadAddTime"] = round(target / 1000, 3)
    # IW4 takes seconds in the definition and quantizes these to milliseconds.
    # Keep the cartridge in the intro and award one per subsequent cycle.
    specs = {
        "w1200": (1.0, 0.600, 0.566, 0.250, 0.767),
        "stakeout": (1.0, 0.750, 0.567, 0.300, 0.767),
        "r700": (1.129, 0.959, 0.433, 0.259, 0.766),
        "hs10": (1.35, 1.0, 0.65, 0.25, 1.0),
    }
    if uid in specs:
        intro, first, loop, give, out = specs[uid]
        result.update(
            segmentedReload=1,
            reloadStartTime=intro,
            reloadStartAdd=1,
            reloadStartAddTime=first,
            reloadAmmoAdd=1,
            reloadTime=loop,
            reloadEmptyTime=loop,
            reloadAddTime=give,
            reloadEndTime=out,
        )
        for part in ("reload", "reloadEmpty", "reloadStart", "reloadEnd"):
            if part + "Anim" in stamps or part == "reloadEmpty" and "reloadAnim" in stamps:
                result[part + "SoundPlayer"] = ""
    return result, stamps, names
