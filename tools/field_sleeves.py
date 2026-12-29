"""Fit sleeves to a first-person view without moving the fingers on the weapon."""

from __future__ import annotations

from dataclasses import replace
from math import dist, hypot, sqrt
from types import SimpleNamespace

import field_classic_pose as hand
import field_magazines
from field_contacts import animated
from field_feed import (
    add,
    apply,
    dot,
    envelope,
    inverse,
    product,
    scale,
    sub,
    turn,
    unit,
)


def retract(arm, segments, advance):
    """Move the shoulder back by the available reach while retaining the elbow plane.

    The wrist stays fixed. Transport the bend direction with the wrist axis
    so an almost straight arm cannot flip the elbow between adjacent poses.
    """
    shoulder, elbow, wrist = arm
    forearm = product(shoulder, elbow)
    upper = apply(shoulder, segments[0])
    lower = apply(forearm, segments[1])
    source = add(upper, lower)
    target = add(source, advance)
    a, b = hypot(*upper), hypot(*lower)
    start, wanted = hypot(*source), hypot(*target)
    if min(start, wanted) < 1e-6:
        return (0.0, 0.0, 0.0), arm
    bend = sub(upper, scale(unit(source), dot(upper, unit(source))))
    if (
        hypot(*advance) < 1e-8
        or hypot(*bend) < 1e-6
        or wanted <= abs(a - b) + 1e-6
        or dot(unit(target), unit(source)) < -0.99999
    ):
        return (0.0, 0.0, 0.0), arm
    # Approach full extension smoothly. A hard clamp makes the elbow
    # snap when the gun moves forward during a reload.
    spare = a + b - start
    if wanted > start:
        extra = wanted - start
        reach = spare * extra / sqrt(spare * spare + extra * extra)
        target = scale(unit(target), start + reach)
    axis = unit(target)
    guide = apply(turn(source, target), unit(bend))
    length = hypot(*target)
    along = (length * length + a * a - b * b) / (2 * length)
    pivot = add(scale(axis, along), scale(guide, sqrt(max(0.0, a * a - along * along))))
    first = product(turn(upper, pivot), shoulder)
    second = product(turn(lower, sub(target, pivot)), forearm)
    return sub(source, target), (
        first,
        product(inverse(first), second),
        product(inverse(second), product(forearm, wrist)),
    )


def clearance(uid, side, position, t, n):
    """Offsets in torso space for the exposed edge of the view hands."""
    x, _, z = position
    step = min(3.9 + max(x - 2.0, 0.0) * 0.16, max(0.0, x * 0.63 + 2.10))
    if side == "ri":
        down = min(6.6, max(z + 4.0, 0.0) * 0.91)
        return (-0.10 * down, 0.18 * down, down)
    if uid in {"ksg", "ksg12"}:
        weight = envelope((t - 2) / 6.0) * envelope((n - t - 1) / 5.0)
        return scale((0.34 * step, 1.8, 3.8), weight)
    if uid in {"olympia", "stakeout", "hk21"}:
        factor = envelope((x + 1.0) / 3.0)
        return (0.53 * step, 1.31 * factor, 4.0 * factor)
    return (step, 0.0, 0.16 * step)


def fit(pose, uid, stage):
    """Adjust both sleeves of the Olympia and the support sleeve of long guns."""
    if uid in {"ksg", "ksg12"}:
        if stage != "reloadEndAnim":
            return pose.source
    elif uid not in {"olympia", "stakeout", "hk21", "pm63", "g11"}:
        return pose.source
    sides = ("le", "ri") if uid == "olympia" else ("le",)
    result = animated(pose, pose.source)
    for side in sides:
        names = tuple("j_" + k + "_" + side for k in ("shoulder", "elbow", "wrist"))
        if not {"tag_torso", *names} <= pose.names.keys():
            raise ValueError(f"{uid}: incomplete sleeve rig")
        for t in pose.frames:
            torso = pose.r("tag_torso", t)
            position = add(pose.p("tag_torso", t), apply(torso, pose.p(names[0], t)))
            shift = clearance(uid, side, position, t, pose.source.frames)
            offset, angles = retract(
                tuple(pose.r(k, t) for k in names),
                tuple(pose.p(k, t) for k in names[1:]),
                apply(inverse(torso), shift),
            )
            result.translate(names[0], t, offset)
            for k, angle in zip(names, angles, strict=True):
                result.rotate(k, t, angle)
    return result.finish()


def fit_webbing(pose, reference):
    """Fit the skin between thumb and index finger to the receiving glove."""
    key = "j_webbing_ri"
    if key not in pose.names or key not in reference.names:
        raise ValueError("Missing webbing bind in hand rig")
    source = pose.p(key, 0)
    target = reference.p(key, 0)
    if any(dist(pose.p(key, t), source) > 0.002 for t in pose.frames):
        raise ValueError("The webbing attachment changes position during this action")
    if any(dist(reference.p(key, t), target) > 0.002 for t in reference.frames):
        raise ValueError("Expected a fixed glove attachment")
    if dist(source, target) < 0.002:
        return pose.source
    if source[0] <= 0.0 or target[0] >= 0.0:
        raise ValueError("Unreviewed webbing bind")
    positions = dict(pose.source.positions)
    positions[pose.names[key]] = [(0, target)]
    return replace(pose.source, positions=positions)


def native_glove(zone, uid):
    # The R700 carries its IW3 idle. Use a receiving IW4 view hand for its bind.
    profile = "stakeout" if uid == "r700" else uid
    key = hand.ap.definition(hand.ap.PROFILES[profile], ())["idleAnim"]
    return hand.fd.Motion(zone, hand.read(zone, key, ""))


def adjust_import(pose, reference, uid, stage):
    fitted = fit(pose, uid, stage)
    gloved = fit_webbing(animated(pose, fitted), reference)
    return field_magazines.carry(animated(pose, gloved), uid, stage)


def update_actions(reel, entries, change):
    """Update an imported set atomically. Keep slot IDs, timestamps and durations."""
    replacement = hand.Reel()
    replacement.slots, replacement.lookup = reel.slots.copy(), reel.lookup.copy()
    for key, (uid, stage) in entries.items():
        data = reel.actions[key]
        source = SimpleNamespace(b=data, slots=reel.slots)
        clip = hand.decode(source, data[:88], 89 + len(key))
        updated = change(hand.fd.Motion(source, clip), uid, stage)
        if (clip.head, clip.frames, clip.notes) != (updated.head, updated.frames, updated.notes):
            raise ValueError(f"{uid}/{stage}: changed timing during hand fit")
        if updated is not clip:
            replacement.store(key, updated)
    reel.actions.update(replacement.actions)
    return len(replacement.actions)


def classic(reel, profiles, zone):
    """Apply after the IW3 and T5 imports, before any optional optics tracks."""
    gloves = {}
    entries = {}
    for uid, card in profiles.items():
        gloves[uid] = native_glove(zone, uid)
        for stage, key in card["main"].items():
            if not stage.endswith("Anim") or not key.startswith("viewmodel_bw_h_"):
                continue
            if not key.startswith("viewmodel_bw_h_" + uid + "_") or key not in reel.actions:
                raise ValueError(f"{uid}/{stage}: mismatched hand action")
            entries.setdefault(key, (uid, stage))
    if entries.keys() != reel.actions.keys():
        raise ValueError("Unassigned classic hand action")
    return update_actions(
        reel, entries, lambda pose, uid, stage: adjust_import(pose, gloves[uid], uid, stage)
    )
