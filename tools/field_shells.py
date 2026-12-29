"""Carry a loose round through the receiving weapon's loading motion.

The three stages are a single performance. The entry reaches for the
first round, the loop inserts one round per ammo credit and the closing
hand returns empty. The view rig uses a persistent cartridge bone.
"""

from __future__ import annotations

import field_carry
import field_classic_pose as hand
import field_feed as motion
import field_sleeves as sleeves
from field_contacts import animated
from field_feed import add, apply, envelope, inverse, product, scale, sub

STAGES = {"reloadStartAnim": 40, "reloadAnim": 26, "reloadEndAnim": 30}
FRONT_GATE = (3.189, 0.0, -2.112)
REAR_GATE = (-6.978, 0.016, -2.36)
# Rotation around the fixed gate. Yaw, pitch and roll in degrees,
# [-18, -14, 40] and [-10, -28, 26], converted to XYZW quaternions.
PRESENT = {
    "ksg12": (0.3173764969000721, -0.16621472428015654, -0.10473599585820045, 0.9277258193127434),
    "ksg": (0.19689398870591912, -0.2538478626728639, -0.02818590323104686, 0.9465725406364491),
}
IDENTITY = (0.0, 0.0, 0.0, 1.0)


def gate(uid):
    if uid in PRESENT:
        return REAR_GATE
    if uid == "r870":
        return FRONT_GATE
    raise ValueError(f"{uid}: unsupported shell receiver")


def reach_in(m, intermediate, closing):
    """Keep the original endpoints while removing the duplicate initial insert."""
    result = animated(m, m.source)
    n = m.source.frames
    if n != STAGES["reloadStartAnim"]:
        raise ValueError("Unreviewed loading transition")
    for t in m.frames:
        at = intermediate(t)
        amount = closing(t)
        for key in m.names:
            pos = hand.blend(m.p(key, at), m.p(key, n), amount)
            rot = hand.qblend(m.r(key, at), m.r(key, n), amount)
            result.translate(key, t, sub(pos, m.p(key, t)))
            result.rotate(key, t, rot)
    return result.finish()


def mount_shell(m, reference, uid, stage):
    """Sample the source cartridge relative to the fingers and rebase on the target gate."""
    if stage not in STAGES or m.source.frames != STAGES[stage] or reference.source.frames != m.source.frames:
        raise ValueError(f"{uid}/{stage}: incompatible shell sequence")
    joint = "tag_clip"
    if joint not in reference.names or joint not in m.names:
        raise ValueError(f"{uid}: missing cartridge track")
    target = gate(uid)
    pose = animated(m, m.source)
    for t in m.frames:
        end = m.source.frames - t
        if stage == "reloadEndAnim":
            # The round is already seated. Hide it in the receiver during the return.
            place = (-1.20, -0.016, 2.85) if uid in PRESENT else (0.25, 0.0, 3.0)
            rot = IDENTITY
            power = envelope(min(t / 3, end / 2))
        else:
            q = product(hand.armquat(m, t, "ri"), inverse(hand.armquat(reference, t, "ri")))
            p = sub(add(FRONT_GATE, reference.p(joint, t)), hand.wrist(reference, t, "ri"))
            place = sub(add(hand.wrist(m, t, "ri"), apply(q, p)), target)
            rot = product(q, reference.r(joint, t))
            power = (
                envelope(t / 6) * envelope(end / 4)
                if stage == "reloadStartAnim"
                else envelope(min(t, end) / 4)
            )
        pose.translate(joint, t, scale(sub(place, m.p(joint, t)), power))
        pose.rotate(joint, t, hand.qblend(m.r(joint, t), rot, power))
    if stage == "reloadStartAnim":
        return reach_in(
            animated(m, pose.finish()),
            lambda t: min(24.0, t * 24.0 / 33.0),
            lambda t: envelope((t - 33.0) / 7.0),
        )
    return pose.finish()


def place_arm(out, m, side, t, offset, weapon_rotation=None):
    """Fit the wrist after moving the gun. Keep the local hand angle on the grip."""
    shift, (a, b, c) = hand.armfit(m, t, side, offset)
    if weapon_rotation is not None:
        c = product(inverse(product(a, b)), product(weapon_rotation, hand.armquat(m, t, side)))
    out.translate("j_shoulder_" + side, t, shift)
    for k, ang in zip(("shoulder", "elbow", "wrist"), (a, b, c), strict=True):
        out.rotate(f"j_{k}_{side}", t, ang)


def present(m, uid, stage):
    """Roll the bullpup away from the loading hand while staying over the gate."""
    pose = animated(m, m.source)
    for t in m.frames:
        power = 1.0
        if stage == "reloadStartAnim":
            power = envelope((t - 4.0) / 19.0)
        elif stage == "reloadEndAnim":
            power = envelope((14.0 - t) / 14.0)
        axis = hand.qblend(IDENTITY, PRESENT[uid], power)
        key = "tag_weapon"
        base = m.r(key, t)
        rot = product(axis, base)
        offset = add(scale((0.0, 1.95, 1.48), power), sub(apply(base, REAR_GATE), apply(rot, REAR_GATE)))
        pose.translate(key, t, offset)
        pose.rotate(key, t, rot)
        for side in ("le", "ri"):
            p = hand.wrist(m, t, side)
            delta = add(offset, sub(apply(rot, p), apply(base, p)))
            place_arm(pose, m, side, t, delta, rot)
    return pose.finish()


def stakeout(m, stage):
    """Correct a short loss of contact on the original forward-feed pump."""
    if stage == "reloadEndAnim":
        return m.source
    if stage not in ("reloadStartAnim", "reloadAnim"):
        raise ValueError(f"Unknown pump sequence {stage}")
    probe = animated(m, m.source)
    for t in m.frames:
        wrist = hand.wrist(m, t, "ri")
        angle = hand.armquat(m, t, "ri")
        aim = sub(add(wrist, apply(angle, (-4.80, -1.27, -1.66))), (-0.238, 0.075, -2.833))
        if stage == "reloadStartAnim":
            strength = envelope((t - 4) / 4) * envelope((18 - t) / 5)
        else:
            strength = envelope(t / 2) * envelope((6 - t) / 3)
        probe.translate("tag_clip", t, scale(sub(aim, m.p("tag_clip", t)), strength))
    return probe.finish()


def weights(stage, t):
    """Return reach toward the belt and how firmly the shell follows the palm."""
    if stage == "reloadStartAnim":
        return envelope((t - 15) / 15), envelope((t - 18.0) / 6.0)
    if stage == "reloadEndAnim":
        return envelope(1 - t / 10), envelope(1 - t / 4.0)
    return (
        envelope(1 - t / 11.0) if t <= 13 else envelope((t - 14) / 9.0),
        envelope((13 - t) / 5.0) + envelope((t - 19.0) / 5.0),
    )


def draw_from_belt(m, uid, stage):
    if stage == "reloadStartAnim":
        entry = reach_in(m, lambda t: min(t * 0.86, 23.0), lambda t: envelope((t - 26.0) / 14.0))
        m = animated(m, entry)
    if uid in PRESENT:
        m = animated(m, present(m, uid, stage))
    q = animated(m, m.source)
    for t in m.frames:
        weight, carry = weights(stage, t)
        delta = scale((0.0, -0.25, -4.0 if uid == "r870" else -5.15), weight)
        gun = m.r("tag_weapon", t)
        place_arm(q, m, "ri", t, delta, gun)
        relative = apply(inverse(gun), delta)
        base = m.p("tag_clip", t)
        pose = add(base, relative)
        wrist = add(hand.wrist(m, t, "ri"), relative)
        finger = apply(hand.armquat(m, t, "ri"), (-4.18, -0.83, -2.90))
        held = sub(add(wrist, finger), gate(uid))
        if stage == "reloadEndAnim":
            pose = hand.blend(pose, base, envelope(t / 4.0))
        q.translate("tag_clip", t, sub(hand.blend(pose, held, carry), base))
    return q.finish()


def stow_shell(m, stage):
    """Clear the lower edge when the hand comes back without another shell."""
    q = animated(m, m.source)
    n = m.source.frames

    def mount(t):
        return add(m.p("tag_weapon", t), apply(m.r("tag_weapon", t), add(REAR_GATE, m.p("tag_clip", t))))

    for t in m.frames:
        if stage == "reloadStartAnim":
            weight = envelope((t - 31) / 8.0)
        elif stage == "reloadEndAnim":
            weight = envelope(1 - t / 7.0)
        else:
            weight = envelope(1 - min(t, n - t) / 7.0)
        offset = (0.0, 0.0, -2.67 * weight)
        place_arm(q, m, "ri", t, offset)
        if stage == "reloadEndAnim":
            rest = hand.blend(mount(0), (8.0, -6.0, -14.0), envelope(t / 7.0))
            p = hand.blend(add(rest, offset), mount(n), envelope((t - n + 9.0) / 9.0))
            delta = sub(p, mount(t))
        else:
            delta = offset
        local = apply(inverse(m.r("tag_weapon", t)), delta)
        q.translate("tag_clip", t, local)
    return q.finish()


def fit(m, reference, uid, stage):
    mounted = mount_shell(m, reference, uid, stage)
    ready = draw_from_belt(animated(m, mounted), uid, stage)
    if uid in PRESENT:
        ready = stow_shell(animated(m, ready), stage)
        ready = sleeves.fit(animated(m, ready), uid, stage)
    return ready


def update(reel, profiles, zone):
    entries = {}
    for uid in ("r870", "ksg12", "ksg"):
        base = field_carry.setup(uid)
        for stage in STAGES:
            key = profiles[uid]["clips"][base[stage]]
            if key in entries or not key.startswith("viewmodel_bw_h_" + uid + "_"):
                raise ValueError(f"{uid}: ambiguous shell sequence")
            entries[key] = (uid, stage)

    def adapt(pose, uid, stage):
        key = hand.ap.definition(hand.ap.PROFILES[uid], ())[stage]
        reference = motion.Motion(zone, hand.read(zone, key, ""))
        return fit(pose, reference, uid, stage)

    return sleeves.update_actions(reel, entries, adapt)
