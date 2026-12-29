"""Carry the Commando magazine from pickup to seating on the receiving rig.

The source has one moving magazine slot. Its return between the ejection
and insertion passes below the original camera. A different viewing angle
can expose that part while the support hand is still empty.
"""

from __future__ import annotations

from math import cos, dist, sin
from types import SimpleNamespace

import field_classic_pose as hand
from field_contacts import animated
from field_feed import add, apply, envelope, inverse, product, scale, sub

MAG = "tag_clip"
GUN = "tag_weapon"
# Receiver socket in weapon space, shared by the normal and extended boxes.
PIVOT = (4.294, -0.008, 1.285)
# Last frame, last visible release pose, closed grip and seating frame.
# Times refer to the imported action after aligning it to the HUD transfer.
CYCLES = {"reloadAnim": (80, 14, 48, 58), "reloadEmptyAnim": (105, 16, 53, 64)}
ARMS = tuple("j_" + bone + "_" + side for bone in ("shoulder", "elbow", "wrist") for side in ("le", "ri"))
DIGITS = tuple(f"j_{name}_le_{i}" for name in ("index", "mid", "thumb", "ring", "pinky") for i in range(3))


def presentation(m, t):
    """Frame the well by pivoting the entire action at the firing wrist."""
    lift = envelope(t / (m.source.frames * 0.235)) * envelope(
        (m.source.frames - t) / (m.source.frames * 0.265)
    )
    roll, pitch, yaw = 0.18 * lift, -0.048 * lift, 0.279 * lift
    q = product(
        (0.0, 0.0, sin(yaw), cos(yaw)),
        product((0.0, sin(pitch), 0.0, cos(pitch)), (sin(roll), 0.0, 0.0, cos(roll))),
    )
    return q, scale((2.72, -1.47, 3.10), lift)


def arm_poses(m, grip):
    # The original receiver and the previously fitted one use different
    # camera angles. Never apply the extra presentation turn twice.
    yaw = abs(m.r(GUN, grip)[2])
    if not (yaw < 0.16 or 0.18 < yaw < 0.38):
        raise ValueError("Unrecognized receiver angle")
    poses = []
    for t in m.frames:
        chain = {k: (m.p(k, t), m.r(k, t)) for k in (GUN, *ARMS)}
        if yaw < 0.16:
            q, move = presentation(m, t)
            chain = hand.restage(chain, m, t, SimpleNamespace(shift=(0.0, 0.0, 0.0)), q, move)
        poses.append(chain)
    return poses


def seat_hand(m, t, chain, wanted, angle, weight):
    """Preserve the insertion trajectory by articulating the wrist and elbow."""
    sh, el, wr = "j_shoulder_le", "j_elbow_le", "j_wrist_le"
    rotation = chain[GUN][1]
    correction = apply(rotation, scale(sub(wanted, hand.wrist(m, t, "le")), weight))
    upper, fore = chain[el][0], chain[wr][0]

    def reach(a, b):
        return add(apply(a, upper), apply(product(a, b), fore))

    target = add(reach(chain[sh][1], chain[el][1]), correction)
    delta = sub(target, reach(m.r(sh, t), m.r(el, t)))
    extra, (x, y, _) = hand.armfit(m, t, "le", delta)
    wrist = hand.qblend(hand.armquat(m, t, "le"), angle, weight)
    chain[sh] = (add(chain[sh][0], extra), x)
    chain[el] = (upper, y)
    chain[wr] = (fore, product(inverse(product(x, y)), product(rotation, wrist)))


def carry(m, uid, stage):
    if uid != "m4commando" or stage not in CYCLES:
        return m.source
    n, drop, grip, seat = CYCLES[stage]
    if m.source.frames != n:
        raise ValueError("Unknown Commando action length")
    if not {MAG, GUN, *ARMS, *DIGITS} <= m.names.keys():
        raise ValueError("Incomplete Commando reload")
    if (
        dist(m.p(MAG, 0), m.p(MAG, n)) > 0.01
        or m.p(MAG, grip)[2] > -5
        or m.p(MAG, drop + 2)[2] > -8
        or m.p(MAG, drop + 6)[2] < -14
    ):
        raise ValueError("Unrecognized or already fitted magazine path")
    output = animated(m, m.source)
    # Derive the carry transform at the last closed grip before insertion.
    inv = inverse(hand.armquat(m, grip, "le"))
    span = apply(inv, sub(add(PIVOT, m.p(MAG, grip)), hand.wrist(m, grip, "le")))
    local = product(inv, m.r(MAG, grip))
    poses = arm_poses(m, grip)

    def absolute(t):
        center, rot = poses[t][GUN]
        return add(center, apply(rot, add(PIVOT, m.p(MAG, t))))

    origin = absolute(drop)
    velocity = sub(origin, absolute(drop - 1))
    for t, chain in enumerate(poses):
        pos, rotation = chain[GUN]
        loc = m.p(MAG, t)
        ori = m.r(MAG, t)
        weight = envelope((t - drop - 5) / 6) * envelope((seat + 2 - t) / 5)
        if drop < t < grip:
            # Follow the outgoing box in camera space. The single mesh changes
            # hands below the frame while the fingers close on the new box.
            dt = min(t - drop, 8)
            old = add(add(origin, scale(velocity, dt)), (0.0, 0.0, -0.14 * dt * dt))
            falling = sub(apply(inverse(rotation), sub(old, pos)), PIVOT)
            arm = hand.armquat(m, t, "le")
            held = sub(add(hand.wrist(m, t, "le"), apply(arm, span)), PIVOT)
            loc = hand.blend(falling, held, weight)
            ori = hand.qblend(m.r(MAG, drop), product(arm, local), weight)
        elif grip <= t < seat + 2:
            wrist = product(ori, inverse(local))
            pt = sub(add(PIVOT, loc), apply(wrist, span))
            seat_hand(m, t, chain, pt, wrist, weight)
        for k, (p, r) in chain.items():
            if k in (GUN, "j_shoulder_le", "j_shoulder_ri"):
                output.translate(k, t, sub(p, m.p(k, t)))
            output.rotate(k, t, r)
        for k in DIGITS:
            output.rotate(k, t, hand.qblend(m.r(k, t), m.r(k, grip), weight))
        output.translate(MAG, t, sub(loc, m.p(MAG, t)))
        output.rotate(MAG, t, ori)
    return output.finish()
