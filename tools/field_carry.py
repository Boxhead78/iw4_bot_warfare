"""Fit the locally mounted IW4 hand performances to each remaining weapon.

No arm samples are distributed. The recipe works on the player's checked
common archive and uses the same clip codec as the original hand actions.
"""

import math
import re
from functools import lru_cache
from types import SimpleNamespace

import arsenal_profiles as profiles
import field_bolt as bolt
import field_classic_pose as hand
import field_feed as fd

# Magazine access side, wrist cant (degrees), support clearance and length.
# The same base action can have very different clearance requirements.
FORM = {
    "falauto": (1, 4.0, 0.35, 1.08),
    "scar30": (1, 4.8, 0.37, 1.02),
    "vectorfast": (-1, 6.0, 0.42, 0.62),
    "acr68": (1, 2.8, 0.19, 0.91),
    "m14ebr": (1, 3.6, 0.39, 1.16),
    "scar556": (1, 3.1, 0.20, 0.87),
    "tavorcqb": (-1, 4.4, 0.45, 0.73),
    "mp932": (1, 6, 0.14, 0.51),
    "l118a": (1, 3.4, 0.33, 1.24),
    "r870": (-1, 5, 0.25, 1.12),
    "mp7": (1, 4.1, 0.19, 0.59),
    "pm9": (1, 5.2, 0.22, 0.53),
    "msmc": (1, 3.5, 0.26, 0.79),
    "pp90m1": (1, 5.9, 0.46, 0.71),
    "evo": (1, 4.9, 0.22, 0.77),
    "pdw57": (-1, 3.4, 0.48, 0.68),
    "chicom": (-1, 5.1, 0.32, 0.62),
    "p99": (1, 4.5, 0.10, 0.36),
    "fiveseven": (1, 5.2, 0.14, 0.44),
    "tac45": (1, 6.3, 0.18, 0.42),
    "mp412": (-1, 4.1, 0.38, 0.48),
    "executioner": (-1, 5.7, 0.46, 0.52),
    "b23r": (1, 4.3, 0.12, 0.43),
    "kap40": (1, 5.1, 0.15, 0.41),
    "fmg9": (1, 3.7, 0.32, 0.53),
    "m27": (1, 3.5, 0.28, 1.02),
    "type25": (-1, 5.1, 0.42, 0.81),
    "swat556": (1, 4.1, 0.32, 0.89),
    "fad": (-1, 3.7, 0.39, 0.87),
    "type95": (-1, 4.3, 0.41, 0.94),
    "cm901": (1, 5.0, 0.40, 1.10),
    "smr": (-1, 3.1, 0.51, 0.95),
    "m8a1": (1, 4.6, 0.25, 0.86),
    "an94": (1, 4.3, 0.36, 1.06),
    "ballista": (1, 3.7, 0.26, 1.14),
    "as50": (1, 3.0, 0.48, 1.38),
    "svuas": (-1, 3.7, 0.35, 1.01),
    "msr": (1, 4.3, 0.31, 1.19),
    "rsass": (1, 3.9, 0.34, 1.13),
    "dsr50": (-1, 4.6, 0.44, 1.04),
    "xpr50": (1, 4.1, 0.45, 1.25),
    "mk48": (1, 2.7, 0.38, 1.25),
    "qbb": (-1, 4.5, 0.48, 1.01),
    "mg36": (1, 5.2, 0.51, 1.15),
    "pkp": (1, 2.3, 0.41, 1.31),
    "mk46": (1, 3.2, 0.34, 1.12),
    "lsat": (1, 3.6, 0.29, 1.05),
    "hamr": (1, 5.8, 0.54, 1.04),
    "usas12": (1, 5.1, 0.58, 1.13),
    "ksg12": (-1, 5.2, 0.32, 0.85),
    "s12": (1, 3.2, 0.41, 1.08),
    "ksg": (-1, 4.5, 0.35, 0.81),
    "m1216": (1, 4.2, 0.43, 0.95),
}
BELTS = {"lsat", "mk48", "mk46", "pkp"}
TUBES = {"r870", "ksg", "ksg12"}
CYLINDERS = {"mp412", "executioner"}
LOAD = {"reloadAnim": "reloadTime", "reloadEmptyAnim": "reloadEmptyTime"}
KEEP = {"adsUpAnim", "adsDownAnim", "meleeAnim", "meleeChargeAnim", "idleAnim"}
ARMS = [
    "tag_weapon",
    *("j_" + k + "_" + side for side in ("le", "ri") for k in ("shoulder", "elbow", "wrist")),
]


def setup(uid, attachments=()):
    info = profiles.PROFILES[uid]
    fields = profiles.definition(info, attachments)
    fd.install(fields, info)
    if info.animation == "cheytac":
        fields["reloadEmptyAnim"] = bolt.LABEL
    return fields


def performances(source):
    table = {}
    for match in re.finditer(rb"viewmodel_[0-9a-z_]{1,93}\x00", source.b):
        table.setdefault(match[0][:-1].decode("ascii"), []).append(match.span())

    def position(key, span):
        if len(table.get(key, ())) != 1 or table[key][0][0] < span:
            raise ValueError(f"Expected a single hand action {key}")
        offset, end = table[key][0]
        return offset - span, end

    z = SimpleNamespace(b=source.b, slots=source.slots, find=position)
    own = {}
    for raw in fd.gun_tracks(z):
        name = raw[88 : raw.index(b"\0", 88)].decode("ascii")
        own[name] = bolt.decode(SimpleNamespace(slots=z.slots, b=raw), raw[:88], 89 + len(name))

    @lru_cache(None)
    def read(key):
        if key == bolt.LABEL:
            return bolt.compose(z, read("viewmodel_cheytac_reload"), read("viewmodel_cheytac_rechamber"))
        if key in own:
            return own[key]
        return bolt.read(z, key, "")

    return read


def contact(zone, gun, clip):
    m = fd.Motion(zone, clip)
    if gun in BELTS:
        tag = "j_main_cover" if gun == "pkp" else "j_ammo_cover"
        # First closed frame after the sustained open interval. The
        # subsequent palm strike confirms the latch and costs no rounds.
        distance = [abs(fd.dot(m.r(tag, t), m.r(tag, clip.frames))) for t in m.frames]
        if min(distance) > 0.9:
            raise ValueError("Feed cover never opened")
        return max(i for i, d in enumerate(distance) if d < 0.9996) + 1
    if gun in TUBES:
        # The previous shell is hidden as it goes through the loading gate.
        jumps = [math.dist(m.p("tag_clip", i), m.p("tag_clip", i - 1)) for i in range(1, clip.frames + 1)]
        if max(jumps) < 3 or clip.frames != 26:
            raise ValueError("No insertion on the pump-action track")
        return jumps.index(max(jumps)) + 1
    if gun in CYLINDERS:
        # The cartridge group moves with the open cylinder after contact.
        if clip.frames != 92 or math.dist(m.p("j_cylinder_ammo", 51), m.p("j_cylinder_ammo", 55)) > 0.01:
            raise ValueError("Changed cylinder action")
        return 51
    mark = hand.pivot(zone, clip)
    if not mark:
        raise ValueError(f"No magazine contact for {gun}")
    return mark


def plan(zone, gun, base, read):
    values = {}
    for action, duration in LOAD.items():
        c = read(base[action])
        values[action] = (contact(zone, gun, c), c.frames, float(base[duration]))
    # One engine value serves both reloads. Preserve duration and magazine
    # clearance, moving only the interior keys to align their contact frames.
    seconds = sum(t * a / n for a, n, t in values.values()) / len(values)
    seconds = min(seconds, min(t * (0.20 + 0.80 * a / n) for a, n, t in values.values()))
    ms = round(1000 * seconds)
    result = {}
    for action, (a, n, t) in values.items():
        b = round(n * ms / (1000 * t))
        if not (0 < b < n and abs(t * b / n - ms / 1000) <= 0.028):
            raise ValueError((gun, action, a, b))
        result[action] = (a, b)
    return ms, result


def tilt(roll, pitch, yaw):
    def single(a, i):
        x = math.radians(a) * 0.5
        return (*(math.sin(x) if j == i else 0.0 for j in range(3)), math.cos(x))

    return fd.product(single(yaw, 2), fd.product(single(pitch, 1), single(roll, 0)))


def adjustment(gun, field, u):
    sign, cant, reach, length = FORM[gun]
    impulse = profiles.PROFILES[gun].kick
    arc = math.sin(math.pi * u) ** 2
    wave = math.sin(2 * math.pi * u) * arc
    name = field.lower()
    if "fire" in name or "lastshot" in name:
        # Keep the optical axis at rest, and settle the impulse before
        # the next round. The existing camera recoil remains authoritative.
        recoil = math.sin(math.pi * u**0.63) ** 2 * impulse
        scale = 0.31 if name.startswith("ads") else 1.0
        t = recoil * scale
        return tilt(t * sign * 0.26, -0.28 * t, t * 0.075), (-0.115 * t, 0.012 * t * sign, 0.022 * t)
    if "sprint" in name:
        reverse = -1 if "out" in name else 1
        roll = length * (reverse * arc * 1.35 + wave)
        if "loop" in name:
            roll = 0.95 * length * math.sin(2 * math.pi * u) * arc
        return tilt(roll, 0.43 * wave, sign * 0.65 * wave), (-0.08 * arc, 0.11 * roll, -0.16 * arc * length)
    if "drop" in name or "raise" in name:
        depth = (0.64 if "quick" in name else 1.0) * arc
        swing = (1 if "drop" in name else -1) * length * wave
        return (
            tilt(sign * cant * depth, 1.25 * swing, -0.87 * depth * length),
            (-0.28 * depth * length, -0.34 * depth * reach, -0.36 * swing),
        )
    if "rechamber" in name:
        lift = (0.21 if name.startswith("ads") else 1.0) * arc
        return tilt(cant * 0.47 * lift, 0.62 * lift, -0.65 * lift), (-0.21 * lift, -0.12 * lift, 0.15 * lift)
    if not name.startswith("reload"):
        raise ValueError(f"Unknown hand action {field}")
    if gun in BELTS:
        rise = fd.envelope((u - 0.14) / 0.16) * fd.envelope((0.85 - u) / 0.15)
        return tilt(cant * rise, -0.66 * rise, 0.76 * wave), (0.24 * wave, -0.2 * rise, -0.35 * rise)
    if gun in TUBES:
        return tilt(-cant * 0.38 * arc, -0.82 * arc, 0.33 * wave), (-0.14 * arc, -0.13 * arc, -0.17 * wave)
    # Cant the receiver to expose the feed. A rear well comes forward
    # towards the support arm. Larger magazines need additional clearance.
    if gun in {"mp7", "msmc"}:
        # Keep the extended butt pad clear of the support hand until it
        # releases the magazine. Pivot around the grip, including on empty.
        enter, leave = (0.32, 0.67) if "empty" in name else (0.49, 0.86)
        clear = fd.envelope((u - enter) / 0.25) * fd.envelope((1 - u) / (1 - leave))
        angle = 13.0 if gun == "mp7" else 15.0
        return (
            tilt(cant * arc, -0.65 * arc * length, 1.35 * wave + angle * clear),
            (0.42 * clear - reach * arc, -0.39 * clear - 0.25 * arc, 0.37 * reach * arc),
        )
    tilt_side = sign * cant * arc
    return (
        tilt(tilt_side, -0.65 * arc * length, sign * 1.35 * wave),
        (-sign * reach * arc, -0.24 * arc - 0.36 * reach * wave, 0.37 * reach * arc),
    )


def fit(zone, reel, uid, field, c, change, note_keys):
    m = fd.Motion(zone, c)
    if not set(ARMS) <= set(m.names):
        raise ValueError((uid, field, "missing arm chains"))
    warp, previous = hand.rephase(change[0], c.frames, change[1]) if change else (lambda t: t, lambda t: t)
    p, q = {}, {}
    for key in m.names:
        i = reel.slot(key)
        if key in ARMS:
            p[i], q[i] = [], []
            continue
        for rot, data in ((False, p), (True, q)):
            values = hand.motion_raw(m, key, rot)
            data[i] = (
                hand.resample_track(values, c.frames, previous, rot)
                if change and change[0] != change[1]
                else values
            )
    grip = SimpleNamespace(shift=(0.0, 0.0, 0.0))
    for j in m.frames:
        t = previous(j)
        pose = {a: (m.p(a, t), m.r(a, t)) for a in ARMS}
        turn, step = adjustment(uid, field, j / c.frames)
        if j != 0 and j != c.frames:
            hand.restage(pose, m, t, grip, turn, step)
        for a, (pv, qv) in pose.items():
            n = reel.slot(a)
            p[n].append((j, pv))
            hand.rot_frame(q[n], j, qv)
    for a in ARMS:
        n = reel.slot(a)
        p[n], q[n] = hand.compact_track(p[n], False), hand.compact_track(q[n], True)
    events = []
    for sid, t in c.notes:
        key = zone.slots[sid]
        if key.startswith("weap_"):
            continue
        events.append((reel.slot(key), warp(t)))
    if not any(reel.slots[s] == "end" for s, _ in events):
        raise ValueError("Missing clip boundary")
    for key, t in note_keys:
        if not 0 <= t < 1:
            raise ValueError((uid, field, key, t))
        events.append((reel.slot(key), t))
    return bolt.Clip(c.head, c.frames, sorted(events, key=lambda x: x[1]), q, p)
