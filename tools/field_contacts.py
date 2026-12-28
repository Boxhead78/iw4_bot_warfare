"""Constrain transferred hands against the actual magazine, belt and revolver rig.

The private overlay uses the receiving weapon's mechanical tracks for
actions without a single, self-contained detachable magazine. Their
internal timings and handholds differ from the transferred performance.
"""

from __future__ import annotations

from types import SimpleNamespace

import field_classic_pose as hand
import field_feed as motion
from field_feed import add, apply, inverse, product, sub


def relocate(performance, support, side, t, target_time, amount):
    """Match the contact pose in weapon space, preserving source shoulder and elbow motion."""
    arm = tuple(f"j_{name}_{side}" for name in ("shoulder", "elbow", "wrist"))
    old = hand.wrist(performance, t, side)
    goal = hand.wrist(support, target_time, side)
    desired = hand.blend(old, goal, amount)
    world = performance.r("tag_weapon", t)
    delta = apply(world, sub(desired, old))
    shift, pose = hand.armfit(performance, t, side, delta)
    a, b, _ = pose
    wrist_q = hand.qblend(
        hand.armquat(performance, t, side), hand.armquat(support, target_time, side), amount
    )
    end = product(inverse(product(a, b)), product(world, wrist_q))
    performance.translate(arm[0], t, shift)
    for k, angle in zip(arm, (a, b, end)):
        performance.rotate(k, t, angle)
    for k in performance.names:
        if (
            f"_{side}_" in k and k.startswith(("j_thumb_", "j_index_", "j_mid_", "j_ring_", "j_pinky_"))
        ) or k == f"j_wristtwist_{side}":
            target = support.r(k, target_time)
            performance.rotate(k, t, hand.qblend(performance.r(k, t), target, amount))


def window(t, start, end, fade):
    return motion.envelope((t - start) / fade) * motion.envelope((end - t) / fade)


def match_feed(performance, support, profile, method, seat):
    n = performance.source.frames
    if n != support.source.frames or not 0 < seat < n:
        raise ValueError(f"{profile}: different target duration or invalid transfer event")
    if method == "cylinder":
        sides = ("le",)
        start, end, fade = (6, min(n, seat + 29), 11)
    elif method == "belt":
        sides = ("le", "ri")
        start, end, fade = (1, min(n, seat + 48), 17)
    elif method == "tube":
        sides = ("ri",)
        start, end, fade = (0, n, 4)
    elif method == "target-magazine":
        sides = ("le", "ri") if profile == "an94" else ("le",)
        start, end, fade = (0, min(n, seat + 15), min(8, n - seat - 1))
    else:
        raise ValueError(f"{profile}: unsupported mechanism {method}")

    # The sensor-equipped FAL has one shorter empty reload. Match the
    # already retimed magazine, holding its closure on the accepted count.
    def warp(t):
        return t

    if profile == "falauto" and n == 93:
        if seat != 48:
            raise ValueError("Unexpected FAL heartbeat insert")
        _, warp = hand.rephase(50, n, seat)
    for t in performance.frames:
        amount = window(t, start, end, fade)
        for side in sides:
            relocate(performance, support, side, t, warp(t), amount)
    return performance.finish()


# Offsets measured in gun coordinates, relative to the moving magazine.
# A shorter magazine must still meet the palm before it passes the catch.
PALM = {
    "acr68": ("le", (-0.17, 0.02, 2.08)),
    "svuas": ("ri", (-0.23, 0.56, 1.94)),
    "tavorcqb": ("le", (-0.21, 0, 1.53)),
}

# Keep the receiving action in the lower half of the 16:9 view. The whole
# first-person assembly moves together, without changing its local grips.
CLEARANCE = {
    "mp412": (0.092, 1.0),
    "pkp": (0.105, 0.96),
    "mk46": (0.29, 0.88),
    "lsat": (0.32, 0.70),
    "mk48": (0.31, 0.69),
    "svuas": (0.005, 0.98),
    "msr": (0.135, 0.89),
}


def shoulder_clearance(m, profile):
    ratio, strength = CLEARANCE[profile]
    n = m.source.frames
    offsets = []
    for t in m.frames:
        x, _, z = m.p("tag_weapon", t)
        offsets.append(strength * max(0, -z - ratio * x))
    for t in m.frames:
        rise = sum(offsets[max(0, min(t + j, n))] * (4 - abs(j)) for j in range(-3, 4)) / 16
        width = 17 if profile == "svuas" else 10
        weight = window(t, 0, n, width)
        rise *= weight
        reach = 2.5 * weight if profile == "svuas" else 0.0
        for k in ("j_shoulder_le", "j_shoulder_ri", "tag_weapon"):
            m.translate(k, t, (reach, 0, rise))
    return m.finish()


def carried(m, profile, seat):
    side, shift = PALM[profile]
    for t in m.frames:
        amt = window(t, seat - 21, seat + 8, 6)
        delta = apply(m.r("tag_clip", t), tuple(a * amt for a in shift))
        move, angles = hand.armfit(m, t, side, apply(m.r("tag_weapon", t), delta))
        m.translate("j_shoulder_" + side, t, move)
        for part, q in zip(("shoulder", "elbow", "wrist"), angles):
            m.rotate("j_" + part + "_" + side, t, q)
    return m.finish()


def msr(m, seat):
    # The donor changes magazines at the last frame before the latch.
    # A single IW4 mag would jump by five units and roll by 84 degrees.
    # Solve the replacement from the actual receiver pivot and wrist,
    # leaving the spent magazine and the closed bolt untouched.
    tag = "tag_clip"
    pivot = (4.62, 0, -0.58)
    if seat != 49:
        raise ValueError("Unexpected MSR magazine time")
    hold = sub(add(m.p(tag, seat), pivot), hand.wrist(m, seat, "le"))
    base = inverse(hand.armquat(m, seat, "le"))
    for t in m.frames:
        amount = motion.envelope((t - seat + 18) / 6) if t < seat else 0
        turn = product(hand.armquat(m, t, "le"), base)
        tip = add(hand.wrist(m, t, "le"), apply(turn, hold))
        goal = sub(sub(tip, pivot), m.p(tag, t))
        m.translate(tag, t, tuple(v * amount for v in goal))
        m.rotate(tag, t, hand.qblend(m.r(tag, t), product(turn, m.r(tag, seat)), amount))
    return m.finish()


def belt_posture(m, support, seat):
    """Keep the left elbow outside the eye while lifting a heavy feed cover.

    The lid and catch belong to the receiving model. A straight-line arm
    solve at full extension would pull the upper arm in front of the lens.
    Aim the receiver partway back toward its opening pose, use the bend of
    the supporting arm, then solve back from each hand. Both hands remain
    fixed to the transferred grip in receiver space throughout the turn.
    """
    if seat != 215 or m.source.frames != 291:
        raise ValueError("Unexpected belt loader")
    for t in m.frames:
        opening = window(t, 22, 139, 23)
        carry = window(t, 14, 274, 24)
        q = hand.qblend(m.r("tag_weapon", t), support.r("tag_weapon", t), 0.73 * opening)
        p = hand.blend(m.p("tag_weapon", t), support.p("tag_weapon", t), 0.56 * opening)
        m.translate("tag_weapon", t, sub(p, m.p("tag_weapon", t)))
        m.rotate("tag_weapon", t, q)
        for side in ("le", "ri"):
            amount = carry if side == "le" else opening
            sh, el, wr = (f"j_{part}_{side}" for part in ("shoulder", "elbow", "wrist"))
            a = hand.qblend(m.r(sh, t), support.r(sh, t), amount)
            b = hand.qblend(m.r(el, t), support.r(el, t), amount)
            fore = product(a, b)
            target = add(p, apply(q, hand.wrist(m, t, side)))
            elbow = sub(target, apply(fore, m.p(wr, t)))
            shoulder = sub(elbow, apply(a, m.p(el, t)))
            m.translate(sh, t, sub(shoulder, m.p(sh, t)))
            m.rotate(sh, t, a)
            m.rotate(el, t, b)
            m.rotate(wr, t, product(inverse(fore), product(q, hand.armquat(m, t, side))))
        for k in m.names:
            if k in support.names and k.startswith(("j_sleave_", "j_sleeveanim_", "j_wristtwist_")):
                amount = carry if "_le" in k else opening
                m.translate(k, t, motion.scale(sub(support.p(k, t), m.p(k, t)), amount))
                m.rotate(k, t, hand.qblend(m.r(k, t), support.r(k, t), amount))
    return m.finish()


def addresses(uid, method):
    return bool(method) and (method != "source-magazine" or uid in PALM or uid in CLEARANCE)


def fit(performance, support, profile, method, seat):
    source = performance
    clip = performance.source
    if method != "source-magazine":
        clip = match_feed(performance, support, profile, method, seat)
    elif profile == "msr":
        clip = msr(performance, seat)
    elif profile in PALM:
        clip = carried(performance, profile, seat)
    if method == "belt":
        clip = belt_posture(animated(source, clip), support, seat)
    if profile in CLEARANCE:
        clip = shoulder_clearance(animated(source, clip), profile)
    return clip


def animated(base, clip):
    return motion.Motion(SimpleNamespace(slots={i: k for k, i in base.names.items()}), clip)


def cycle(m, support, loop, joint, uid, stage):
    """Treat the inner joins as a live reload pose, including at the first shell.

    Original transitions to and from idle remain at the outside ends. During
    the repeat, both endpoints share a pose sampled inside the transferred
    insert. The hand follows the actual shell path of the receiving weapon.
    """
    enter, leave = stage == "reloadStartAnim", stage == "reloadEndAnim"
    n = m.source.frames
    if n < 12 or loop.source.frames < 12:
        raise ValueError(f"{uid}: truncated shell cycle")
    bounds = (5, loop.source.frames - 5)
    keys = [
        k
        for k in m.names
        if k in loop.names
        and (
            k.startswith(
                (
                    "j_shoulder_",
                    "j_wrist",
                    "j_elbow_",
                    "j_thumb_",
                    "j_index_",
                    "j_mid_",
                    "j_ring_",
                    "j_pinky_",
                    "tag_weapon",
                    "j_sleave_",
                    "j_sleeveanim_",
                )
            )
        )
    ]
    for t in m.frames:
        left = not enter and t < 5
        right = not leave and t > n - 5
        for key in keys:
            pos = m.p(key, t)
            rot = m.r(key, t)
            if left or right:
                at = 5 if left else n - 5
                blend = motion.envelope(abs(t - at) / 5)
                anchor = hand.blend(loop.p(key, bounds[0]), loop.p(key, bounds[1]), 0.5)
                direction = hand.qblend(loop.r(key, bounds[0]), loop.r(key, bounds[1]), 0.5)
                pos = hand.blend(m.p(key, at), anchor, blend)
                rot = hand.qblend(m.r(key, at), direction, blend)
            m.translate(key, t, sub(pos, m.p(key, t)))
            m.rotate(key, t, rot)
    aligned = animated(m, m.finish())
    for t in m.frames:
        weight = 1.0
        if enter:
            weight = motion.envelope((t - 0.31 * n) / (0.52 * n))
        if leave:
            weight = motion.envelope(1 - t / (0.48 * n))
        relocate(aligned, support, "ri", t, t, weight)
    ready = animated(m, aligned.finish())
    offset = (4.15, 3.58, -1.48) if uid.startswith("ksg") else (0.0, 0.0, 0.0)
    for t in m.frames:
        weight = (
            motion.envelope(t / (n - 6)) if enter else motion.envelope((n - t) / (n - 6)) if leave else 1.0
        )
        for key in ("tag_weapon", "j_shoulder_le", "j_shoulder_ri"):
            ready.translate(key, t, tuple(v * weight for v in offset))
    fixed = animated(m, ready.finish())
    if not enter and not leave and joint is None:
        return fixed.source
    # Match the hand returning from the pouch and its shell across all three
    # joins. Stock insertion and exit clips differ by a few wrist degrees.
    for t in m.frames:
        amount = 0.0
        if not enter and t < 5:
            amount = motion.envelope((5 - t) / 5)
        if not leave and t > n - 5:
            amount = motion.envelope((5 - n + t) / 5)
        for k in [*keys, "tag_clip"]:
            if k not in joint.names or k not in fixed.names:
                continue
            target = hand.blend(fixed.p(k, t), joint.p(k, 0), amount)
            fixed.translate(k, t, sub(target, fixed.p(k, t)))
            fixed.rotate(k, t, hand.qblend(fixed.r(k, t), joint.r(k, 0), amount))
    return fixed.finish()


def follow_pump(performance):
    """Keep the support hand on a sliding fore-end during a shot cycle."""
    side = "le"
    keys = ("j_shoulder_le", "j_elbow_le", "j_wrist_le")
    if "j_pump" not in performance.names or not set(keys).issubset(performance.names):
        raise ValueError("Missing pump or left arm in the receiving rig")
    grip = sub(hand.wrist(performance, 0, side), performance.p("j_pump", 0))
    rest = hand.armquat(performance, 0, side)
    for t in performance.frames:
        boundary = t == 0 or t == performance.source.frames
        basis = performance.r("tag_weapon", t)
        wrist = hand.wrist(performance, t, side)
        offset = add(grip, performance.p("j_pump", t))
        delta = apply(basis, sub(offset, wrist))
        shift, (a, b, _) = hand.armfit(performance, t, side, delta)
        # Keep a small wrist roll and let the existing elbow guide the bend.
        angle = hand.qblend(hand.armquat(performance, t, side), rest, 0.9)
        end = product(inverse(product(a, b)), product(basis, angle))
        performance.translate(keys[0], t, hand.ZERO if boundary else shift)
        for k, q in zip(keys, (a, b, end), strict=True):
            performance.rotate(k, t, performance.r(k, t) if boundary else q)
        for k in performance.names:
            if "_le_" in k and k.startswith(("j_thumb_", "j_index_", "j_mid_", "j_ring_", "j_pinky_")):
                rotation = performance.r(k, t)
                performance.rotate(
                    k, t, rotation if boundary else hand.qblend(rotation, performance.r(k, 0), 0.91)
                )
    return performance.finish()


def three_part(transferred, support, uid):
    loop = transferred["reloadAnim"]
    contact = cycle(loop, support["reloadAnim"], loop, None, uid, "reloadAnim")
    anchor = animated(loop, contact)
    original = animated(loop, loop.source)
    result = {}
    for stage, source in transferred.items():
        result[stage] = cycle(animated(source, source.source), support[stage], original, anchor, uid, stage)
    return result
