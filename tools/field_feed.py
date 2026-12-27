"""Pose a supplied first-person rig against an alternate moving feed.

Positions in a weapon action are offsets from the bone binds. Hand anchors
are relative to tag_torso. Convert the contact change through tag_weapon,
then solve shoulder and elbow together, preserving the wrist orientation
and the pose of every finger. Never stretch the arm.
"""

from __future__ import annotations

from dataclasses import replace
from math import hypot, sqrt


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def scale(a, k):
    return tuple(x * k for x in a)


def unit(a):
    n = hypot(*a)
    if n < 0.000001:
        raise ValueError("Degenerate action vector")
    return scale(a, 1 / n)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y * k - z * j, z * i - x * k, x * j - y * i


def product(a, b):
    x, y = a[:3], b[:3]
    return (*add(cross(x, y), add(scale(x, b[3]), scale(y, a[3]))), a[3] * b[3] - dot(x, y))


def inverse(q):
    return (-q[0], -q[1], -q[2], q[3])


def apply(q, v):
    return add(v, scale(cross(q[:3], add(cross(q[:3], v), scale(v, q[3]))), 2))


def turn(a, b):
    x, y = unit(a), unit(b)
    return unit((*cross(x, y), 1 + dot(x, y)))


def along(track, frame, rotation=False):
    if not track:
        return (0.0, 0.0, 0.0, 1.0) if rotation else (0.0, 0.0, 0.0)
    t, a = track[0]
    for k, b in track[1:]:
        if frame < k:
            if rotation and dot(a, b) < 0:
                b = scale(b, -1)
            a = add(a, scale(sub(b, a), (frame - t) / (k - t)))
            break
        t, a = k, b
    return unit(a) if rotation else a


def reach(arm, source, target, anchor):
    """Preserve the elbow plane closest to the source performance."""
    a, b, c = arm
    upper, fore = source
    length, lower = hypot(*upper), hypot(*fore)
    first, second = apply(a, upper), apply(product(a, b), fore)
    axis = unit(target)
    d = hypot(*target)
    if not abs(length - lower) + 0.002 < d < length + lower - 0.002:
        raise ValueError(f"{anchor} wrist is out of reach, {d:.3f} for {length + lower:.3f}")
    along_axis = (d * d + length * length - lower * lower) / (2 * d)
    bend = unit(sub(first, scale(axis, dot(first, axis))))
    elbow = add(scale(axis, along_axis), scale(bend, sqrt(max(0, length * length - along_axis * along_axis))))
    new_upper = product(turn(first, elbow), a)
    new_fore = product(turn(second, sub(target, elbow)), product(a, b))
    return (
        new_upper,
        product(inverse(new_upper), new_fore),
        product(inverse(new_fore), product(product(a, b), c)),
    )


def envelope(t):
    x = min(1.0, max(0.0, t))
    return x * x * (3 - 2 * x)


class Motion:
    def __init__(self, zone, clip):
        self.source = clip
        self.names = {zone.slots[k]: k for k in clip.rotations}
        self.frames = range(clip.frames + 1)
        self.rot = {}
        self.pos = {}

    def r(self, name, t):
        return along(self.source.rotations[self.names[name]], t, True)

    def p(self, name, t):
        return along(self.source.positions[self.names[name]], t)

    def translate(self, name, t, delta):
        self.pos.setdefault(name, []).append((t, add(self.p(name, t), delta)))

    def rotate(self, name, t, value):
        frames = self.rot.setdefault(name, [])
        sign = -1 if frames and dot(frames[-1][1], value) < 0 else 1
        frames.append((t, tuple(round(x * 32767 * sign) for x in unit(value))))

    def carry(self, side, t, delta):
        shoulder, elbow, wrist = tuple("j_" + s + "_" + side for s in ("shoulder", "elbow", "wrist"))
        x, y, z = (self.r(k, t) for k in (shoulder, elbow, wrist))
        upper, fore = self.p(elbow, t), self.p(wrist, t)
        target = add(add(apply(x, upper), apply(product(x, y), fore)), delta)
        pose = reach((x, y, z), (upper, fore), target, side + " " + str(t))
        for name, value in zip((shoulder, elbow, wrist), pose):
            self.rotate(name, t, value)

    def finish(self):
        def patch(changes, base):
            result = dict(base)
            for name, keys in changes.items():
                if [t for t, v in keys] != list(self.frames):
                    raise ValueError("Incomplete pose on " + name)
                result[self.names[name]] = keys
            return result

        return replace(
            self.source,
            positions=patch(self.pos, self.source.positions),
            rotations=patch(self.rot, self.source.rotations),
        )


def tube_feed(zone, clip, spas, stage):
    """Move the rear loading gate to the right hand, including the wrist return."""
    pose = Motion(zone, clip)
    # Offsets between the supplied and bullpup view-model cartridge origins.
    shift = (10.167, -0.016, 0.248) if spas else (11.02, -0.233, 0.12)
    start, stop = (4, 17) if spas else (2, 14)
    end_start, end_stop = (2, 15) if spas else (0, 7)
    for t in pose.frames:
        if stage == "enter":
            amount = envelope((t - start) / (stop - start))
        elif stage == "exit":
            amount = 1.0 - envelope((t - end_start) / (end_stop - end_start))
        elif stage == "loop":
            amount = 1.0
        else:
            raise ValueError("Unknown segment")
        movement = apply(pose.r("tag_weapon", t), scale(shift, amount))
        pose.translate("tag_weapon", t, movement)
        pose.carry("le", t, movement)
        if stage != "loop":
            # Stay with the firing hand until it leaves the grip.
            weight = 1 - envelope((t - 4) / 8) if stage == "enter" else envelope((t - end_start - 3) / 7)
            if not spas:
                weight = (1 - envelope((t - 2) / 6)) if stage == "enter" else envelope((t - 3) / 6)
            pose.carry("ri", t, scale(movement, weight))
    return pose.finish()


def over_under(zone, clip):
    """The upper shell enters first. Carry the loading wrist with each round."""
    pose = Motion(zone, clip)
    if clip.frames != 76:
        raise ValueError("Check break-action reload")
    # Offsets are relative to the hinge. Two incoming rounds change hands
    # after ejection in the original pose, so neither shell is mirrored.
    paths = (
        ("j_le_bullet", 0.688, 1.549, 2.631, 0.689, 1.526, 31, 36),
        ("j_ri_bullet", -0.688, 1.549, 1.486, -0.642, 1.494, 41, 47),
    )
    for t in pose.frames:
        palm = (0.0, 0.0, 0.0)
        for name, y, z, h, step, depth, start, end in paths:
            hold = 1.0 - envelope((t - 13) / 5)
            seat = envelope((t - start + 4) / (end - start + 1))
            old = (0.0, -y, h - z)
            new = (0.0, step, h - depth)
            # Convert from the original shell pivot to its new bind position.
            delta = add(scale(old, hold), scale(new, seat))
            # Keep each shell seated while the action closes. Both tracks
            # reset to their original side-by-side origin at the final key.
            lock = envelope((t - end + 1) / 2) if t >= end - 1 else 1.0 - envelope((t - 8) / 4)
            shift = add(pose.p(name, t), sub(delta, old))
            pose.translate(name, t, sub(scale(shift, 1.0 - lock), pose.p(name, t)))
            rot = pose.r(name, t)
            upright = (0.0, 0.0, 0.0, 1.0 if rot[3] >= 0 else -1.0)
            pose.rotate(name, t, add(scale(rot, 1.0 - lock), scale(upright, lock)))
            palm = add(palm, scale(new, seat * (1.0 - envelope((t - end) / 5))))
        r = product(pose.r("tag_weapon", t), pose.r("j_reload", t))
        pose.carry("le", t, apply(r, palm))
    return pose.finish()


def tube_cluster(zone, clip):
    """Match the support hand to the spindle, not the foot of a vertical box."""
    pose = Motion(zone, clip)
    for t in pose.frames:
        out = envelope((t - 9) / 5) * envelope((24 - t) / 3)
        incoming = envelope((t - 29) / 6) * envelope((55 - t) / 5)
        offset = add(scale((2.35, 0.1, 2.441), out), scale((2.96, 0.28, 5.12), incoming))
        orientation = product(pose.r("tag_weapon", t), pose.r("tag_clip", t))
        pose.carry("le", t, apply(orientation, offset))
    return pose.finish()


def index_group(zone, clip):
    """Turn the four-fold feed through one station after the shot settles."""
    from math import pi, cos, sin

    if clip.frames != 4:
        raise ValueError("Check automatic shotgun impulse length")
    shaft = zone.slots.index("j_reload_plate")
    if shaft in clip.rotations:
        raise ValueError("The feed shaft is already animated")

    def hold(keys):
        return keys + [(14, keys[-1][1])] if keys and len(keys) > 1 else keys

    rotations = {k: hold(v) for k, v in clip.rotations.items()}
    positions = {k: hold(v) for k, v in clip.positions.items()}
    track = []
    for frame in [0, *range(5, 15)]:
        angle = 0.25 * pi * envelope((frame - 5) / 8)
        track.append((frame, (round(32767 * sin(angle)), 0, 0, round(32767 * cos(angle)))))
    rotations[shaft] = track
    positions[shaft] = None
    if clip.notes != [(zone.slots.index("end"), 1.0)]:
        raise ValueError("Check four-round weapon events")
    key = zone.slots.index("weap_spas12_open_plr")
    return replace(clip, frames=14, rotations=rotations, positions=positions,
                   notes=[(key, 5 / 14), *clip.notes])


ACTIONS = {
    "pump_intro": ("spas12_hb_reload_in", 40, 30),
    "pump_insert": ("spas12_hb_reload_loop", 26, 30),
    "pump_out": ("spas12_hb_reload_out", 30, 30),
    "hs_intro": ("benellim4_reload_intro", 30, 30),
    "hs_insert": ("benellim4_reload_loop", 17, 30),
    "hs_out": ("benellim4_reload_out", 11, 30),
    "stack_reload": ("ranger_reload", 76, 24),
    "cluster_reload": ("aa12_reload", 66, 24),
    "cluster_empty": ("aa12_reload_empty", 86, 24),
    "index_fire": ("aa12_fire", 4, 24),
    "index_ads_fire": ("aa12_fire_ads", 4, 24),
}


def label(key):
    return "viewmodel_bw_" + key


def gun_tracks(zone):
    import struct
    import field_bolt

    for key, (name, count, rate) in ACTIONS.items():
        clip = field_bolt.read(zone, name, prefix="viewmodel_")
        if clip.frames != count or struct.unpack_from("<f", clip.head, 40)[0] != rate:
            raise ValueError("Unexpected action time for " + name)
        if key.startswith("index_"):
            result = index_group(zone, clip)
        elif key.startswith("cluster_"):
            result = tube_cluster(zone, clip)
        elif key == "stack_reload":
            result = over_under(zone, clip)
        else:
            group, segment = key.split("_")
            result = tube_feed(
                zone, clip, group == "pump", {"intro": "enter", "insert": "loop", "out": "exit"}[segment]
            )
        yield field_bolt.pack(result, label(key), rate)


def install(w, info):
    if info.view in {"bw_ksg", "bw_ksg12", "bw_hs10"}:
        group = "hs_" if info.view == "bw_hs10" else "pump_"
        w.update(
            reloadAnim=label(group + "insert"),
            reloadEmptyAnim=label(group + "insert"),
            reloadStartAnim=label(group + "intro"),
            reloadEndAnim=label(group + "out"),
        )
    elif info.view == "bw_olympia":
        w.update(reloadAnim=label("stack_reload"), reloadEmptyAnim=label("stack_reload"))
    elif info.view == "bw_m1216":
        w.update(fireAnim=label("index_fire"), adsFireAnim=label("index_ads_fire"),
                 reloadAnim=label("cluster_reload"), reloadEmptyAnim=label("cluster_empty"))
