"""Separate the six-barrel weapon's hip carry from its sight line.

Derive the local hand clips from the player's supplied M240 actions.
Both hands, the belt and gun move together. Only the aiming transition
cancels the extra carry offset, so the two sight posts align as before.
"""

import math
import struct
import field_bolt as motion

OFFSET = (-0.70, -2.36, -2.20)
ACTIONS = (
    "fire",
    "ads_fire",
    "idle",
    "pullout",
    "putaway",
    "sprint_in",
    "sprint_loop",
    "sprint_out",
    "ads_up",
    "ads_down",
)
TRANSITIONS = {"ads_up", "ads_down"}


def label(action):
    if action not in ACTIONS:
        raise ValueError("Unknown rotary weapon action")
    return "viewmodel_bw_rotary_" + action


def source(action):
    return ("viewmodel_m240_" if action in TRANSITIONS else "viewmodel_m240_hb_") + action


def install(fields):
    names = {source(key): label(key) for key in ACTIONS}
    if not set(names).issubset(fields.values()):
        raise ValueError("Incomplete belt action set")
    for k, v in fields.items():
        if v in names:
            fields[k] = names[v]


def shift_torso(v, offset):
    if (
        len(offset) != 3
        or math.dist(v, (-4.6318, 0, -1.377)) > 0.0001
        or not all(math.isfinite(x) and abs(x) < 8 for x in offset)
    ):
        raise ValueError("Unexpected torso bind point or carry offset")
    return tuple(a + b for a, b in zip(v, offset))


def aim(positions, offset, raising):
    start, finish = positions[0][1], positions[-1][1]
    home, sight = (start, finish) if raising else (finish, start)
    if math.dist(home, (0, 0, 0)) > 0.0001 or math.dist(sight, (-3.6609, 3.9111, 0.603)) > 0.0001:
        raise ValueError("Changed M240 aim alignment")
    return [(t, tuple(a - b * v[1] / sight[1] for a, b in zip(v, offset))) for t, v in positions]


def actions(zone, offset=OFFSET):
    import field_local

    for key in ACTIONS:
        if key in ("fire", "ads_fire"):
            yield field_local.rotor_fire(zone, key == "ads_fire", offset)
            continue
        clip = motion.read(zone, source(key), prefix="")
        if struct.unpack_from("<f", clip.head, 40) != (30.0,):
            raise ValueError("Changed hand action rate")
        if key in TRANSITIONS:
            tag = zone.slots.index("tag_ads")
            if list(clip.positions) != [tag] or clip.frames != 13:
                raise ValueError("Changed aim action")
            clip.positions[tag] = aim(clip.positions[tag], offset, key == "ads_up")
        else:
            tag = zone.slots.index("tag_torso")
            state = clip.positions[tag]
            if len(state) != 1 or state[0][0] != 0:
                raise ValueError("Unexpected movement of the hand rig")
            clip.positions[tag] = [(0, shift_torso(state[0][1], offset))]
        yield motion.pack(clip, label(key))
