"""Opt-in sight alignment for the privately fitted T5 rails.

The reticle shader responds to pitch. Raising the mounting point by
itself can centre the physical housing while the dot still misses the
point of aim. Adjust the view-model shoulder motion in both directions
without changing world models, ballistics, recoil or the camera.
"""

from __future__ import annotations

from dataclasses import replace
from math import cos, radians, sin

from field_feed import Motion, envelope, product


# Shoulder height in IW4 units and local pitch in degrees. These values
# apply to the existing private rail animations only. Other sight types
# and the unmodified stock guns retain their original animations.
UZI = (-0.483, -1.449)
REFLEX = {
    "fulluzi": UZI,
    "g11": (0.125, 0.805),
    "galil": (0.085, 0.282),
    "hk21": (0.169, 1.092),
    "hs10": (-0.017, -0.139),
    "m16classic": (0.180, 0.851),
    "m4commando": (0.071, 0.320),
    "m60": (0.045, 0.244),
    "mac11": UZI,
    "mpl": (0.021, 0.084),
    "pm63": UZI,
    "rpk": (0.063, 0.285),
    "spectre": (0.024, 0.107),
    "stoner63": (0.042, 0.277),
}

# The Commando's holographic housing has its own rail pair. Its optical
# centre differs from the same rifle fitted with a reflex sight.
EOTECH = {"m4commando": (0.068, 0.315)}

DIRECTIONS = {"adsUpAnim": "up", "adsDownAnim": "down"}


def reviewed(sight):
    if sight == "reflex":
        return REFLEX
    if sight == "eotech":
        return EOTECH
    raise ValueError(f"Unreviewed sight {sight}")


def targets(*, sight="reflex"):
    import arsenal_profiles as profiles

    return {
        "weapons/mp/" + profiles.weapon_name(uid, parts): uid
        for uid in reviewed(sight)
        for parts in profiles.variants(profiles.PROFILES[uid])
        if sight in parts
    }


def name(uid, direction, *, fitted=False, sight="reflex"):
    if uid not in reviewed(sight) or direction not in DIRECTIONS.values():
        raise ValueError("Unreviewed sight pose")
    family = "sight83" if fitted else "rail"
    return f"viewmodel_bw_h_{family}_{uid}_{sight}_{direction}"


def update(uid, data, *, sight="reflex"):
    """Retarget an entire ADS pair. Reject stock, mixed and stale input."""
    values = data.decode("ascii").split("\\")
    if values[0] != "WEAPONFILE" or len(values) != 1 + 2 * len(set(values[1::2])):
        raise ValueError("Malformed weapon definition")
    fields = dict(zip(values[1::2], values[2::2], strict=True))
    before = {k: name(uid, d, sight=sight) for k, d in DIRECTIONS.items()}
    after = {k: name(uid, d, fitted=True, sight=sight) for k, d in DIRECTIONS.items()}
    pair = {k: fields.get(k) for k in DIRECTIONS}
    if pair == after:
        return data
    if pair != before:
        raise ValueError(f"Unexpected {sight} bindings for {uid}")
    fields.update(after)
    values[2::2] = fields.values()
    return "\\".join(values).encode("ascii")


def fit(zone, clip, uid, direction, *, sight="reflex"):
    """Apply a smooth local correction from zero at hip to full in ADS."""
    name(uid, direction, sight=sight)
    motion = Motion(zone, clip)
    if (set(motion.names) != {"tag_ads"} or len(clip.rotations) != 1
            or clip.positions.keys() != clip.rotations.keys()):
        raise ValueError("The optical correction requires a single ADS joint")
    if clip.frames != (12 if uid in {"hs10", "hk21"} else 13):
        raise ValueError(f"Unexpected rail timing for {uid}")
    height, pitch = reviewed(sight)[uid]
    for frame in motion.frames:
        frac = frame / clip.frames
        weight = envelope(frac if direction == "up" else 1 - frac)
        angle = radians(pitch) * 0.5 * weight
        correction = (0, sin(angle), 0, cos(angle))
        motion.rotate("tag_ads", frame, product(correction, motion.r("tag_ads", frame)))
        motion.translate("tag_ads", frame, (0, 0, height * weight))
    return motion.finish()


def assemble(zone, clips, reel, *, sight="reflex"):
    """Write all pairs to a separate private animation fixture."""
    profiles = reviewed(sight)
    expected = {name(uid, d, sight=sight) for uid in profiles for d in DIRECTIONS.values()}
    if not expected.issubset(clips):
        raise ValueError("Incomplete fitted rail inventory")
    ads = reel.slot("tag_ads")
    for uid in sorted(profiles):
        for direction in DIRECTIONS.values():
            source = name(uid, direction, sight=sight)
            clip = fit(zone, clips[source], uid, direction, sight=sight)
            key = next(iter(clip.rotations))
            relabeled = replace(
                clip,
                notes=[(reel.slot(zone.slots[k]), t) for k, t in clip.notes],
                rotations={ads: clip.rotations[key]},
                positions={ads: clip.positions[key]},
            )
            reel.store(name(uid, direction, fitted=True, sight=sight), relabeled)
