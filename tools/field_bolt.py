"""Build a private empty-magazine reload from two supplied IW4 hand actions.

IW4 commits ammunition at one time for both reloads. On these rifles the
original empty sequence is still removing the old magazine at that time.
Change the detachable magazine first, then work the bolt. Preserve the full
empty-reload time, clip contact, audio notes and weapon-ready delay.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import struct

LABEL = "viewmodel_bw_bolt_reload_empty"


@dataclass
class Clip:
    head: bytes
    frames: int
    notes: list
    rotations: dict
    positions: dict


def read(zone, action, prefix="viewmodel_cheytac_"):
    from field_local import Block, take_ref, width

    at, pos = zone.find(prefix + action, 132)
    raw = zone.b[at : at + 132]
    head = width(raw[:48] + b"".join(take_ref(raw, p) for p in range(52, 132, 8)), 88)
    b, s, i, rb, ri, frames = struct.unpack_from("<6H", head, 4)
    rs, ix = struct.unpack_from("<II", head, 32)
    no_rot, half, full, half_fixed, fixed, small, large, constant, zero, bones = head[17:27]
    if (
        frames >= 256
        or ix
        or ri
        or half
        or half_fixed
        or any(head[-4:])
        or no_rot + full + fixed != bones
        or small + large + constant + zero != bones
    ):
        raise ValueError("Unexpected hand action layout")
    src = Block(zone.b, pos)
    ids = struct.unpack(f"<{bones}H", src.take(2 * bones))
    if len(set(ids)) != bones or max(ids) >= len(zone.slots):
        raise ValueError("Unexpected hand rig")
    notes = list(struct.iter_unpack("<Hxxf", src.take(8 * head[27])))
    keys = Block(src.take(b), 0)
    lengths = Block(src.take(s * 2), 0)
    values = Block(src.take(i * 4), 0)
    shorts = Block(src.take(rs * 2), 0)
    packed = Block(src.take(rb), 0)

    def stamps():
        n = 1 + int.from_bytes(lengths.take(2), "little")
        times = keys.take(n)
        if not (1 < n <= frames + 1 and times[-1] <= frames and list(times) == sorted(set(times))):
            raise ValueError("Invalid hand keyframes")
        return times

    rotations = {}
    for index, name in enumerate(ids):
        if index < no_rot:
            rotations[name] = None
        elif index < no_rot + full:
            ts = stamps()
            rotations[name] = list(zip(ts, struct.iter_unpack("<4h", shorts.take(8 * len(ts)))))
        else:
            rotations[name] = [(0, struct.unpack("<4h", lengths.take(8)))]

    positions = {}
    for j in range(bones):
        name = ids[keys.take(1)[0]]
        if name in positions:
            raise ValueError("Repeated hand translation")
        if j < small + large:
            ts = stamps()
            origin = struct.unpack("<3f", values.take(12))
            step = struct.unpack("<3f", values.take(12))
            if j < small:
                offsets = struct.iter_unpack("<3B", packed.take(len(ts) * 3))
            else:
                offsets = struct.iter_unpack("<3H", shorts.take(len(ts) * 6))
            positions[name] = [
                (t, tuple(a + b * c for a, b, c in zip(origin, step, p))) for t, p in zip(ts, offsets)
            ]
        elif j < small + large + constant:
            positions[name] = [(0, struct.unpack("<3f", values.take(12)))]
        else:
            positions[name] = None

    if any(buf.pos != len(buf.body) for buf in (keys, lengths, values, shorts, packed)):
        raise ValueError("Unused hand animation data")
    return Clip(head, frames, notes, rotations, positions)


def compose(zone, mag, bolt):
    if (mag.frames, bolt.frames) != (68, 28):
        raise ValueError("Check the two bolt reload timings")
    if set(mag.rotations) != set(bolt.rotations):
        raise ValueError("Different bolt actions")
    frames = 116

    # Return the left hand to the fore-end. Give the right hand ten frames
    # to leave the grip and meet the bolt before starting its full stroke.
    def stamp(t):
        return 78 + round(t * 38 / bolt.frames)

    def combine(name, a, b):
        if not a and not b:
            return None
        # The unused equipment anchor is parked outside the rig during a
        # normal shot. Keep its reload pose throughout the longer motion.
        if zone.slots[name] == "tag_gasmask2":
            return a
        if not a:
            a = [(0, b[-1][1])]
        if not b:
            b = [(0, a[-1][1])]
        track = dict(a)
        track[mag.frames] = a[-1][1]
        track.update({stamp(t): v for t, v in b})
        track[frames] = b[-1][1]
        values = sorted(track.items())
        if len(values[0][1]) == 4:
            # Quaternion signs must stay continuous at the joint between actions.
            for j in range(1, len(values)):
                t, q = values[j]
                if sum(x * y for x, y in zip(values[j - 1][1], q)) < 0:
                    values[j] = (t, tuple(-v for v in q))
        if all(v == values[0][1] for _, v in values):
            values = values[:1]
        return values

    rotations = {i: combine(i, a, bolt.rotations[i]) for i, a in mag.rotations.items()}
    positions = {i: combine(i, a, bolt.positions[i]) for i, a in mag.positions.items()}
    notes = [(i, round(time * mag.frames) / frames) for i, time in mag.notes if zone.slots[i] != "end"]
    notes.extend((i, stamp(round(time * bolt.frames)) / frames) for i, time in bolt.notes)
    return Clip(mag.head, frames, notes, rotations, positions)


def pack(clip, label=LABEL, fps=30):
    if not 0 < clip.frames < 256 or not 1 <= fps <= 120 or len(clip.rotations) > 255:
        raise ValueError("Invalid hand action duration or joint count")
    if set(clip.rotations) != set(clip.positions) or not label.startswith("viewmodel_") or "\0" in label:
        raise ValueError("Invalid hand action name or rig")
    head = bytearray(clip.head)
    keys = bytearray()
    lengths = bytearray()
    values = bytearray()
    shorts = bytearray()
    packed = bytearray()

    def indices(track):
        times = [t for t, v in track]
        if len(times) < 2 or sorted(set(times)) != times or times[0] or times[-1] > clip.frames:
            raise ValueError("Invalid hand keyframe span")
        lengths.extend(struct.pack("<H", len(times) - 1))
        keys.extend(times)

    def category(track):
        return 0 if not track else 2 if len(track) == 1 else 1

    order = sorted(clip.rotations, key=lambda j: category(clip.rotations[j]))
    types = [0] * 9
    for name in order:
        track = clip.rotations[name]
        types[2 * category(track)] += 1
        if not track:
            continue
        if len(track) > 1:
            indices(track)
        buf = lengths if len(track) == 1 else shorts
        for t, q in track:
            buf.extend(struct.pack("<4h", *q))

    def mode(name):
        points = clip.positions[name]
        if not points:
            return 8
        if len(points) == 1:
            return 7
        axes = zip(*(v for t, v in points))
        return 5 if max(max(axis) - min(axis) for axis in axes) < 2 else 6

    for name in sorted(order, key=mode):
        track = clip.positions[name]
        keys.append(order.index(name))
        k = mode(name)
        types[k] += 1
        if k == 8:
            continue
        if k == 7:
            values.extend(struct.pack("<3f", *track[0][1]))
            continue
        indices(track)
        points = [v for t, v in track]
        lo = tuple(map(min, zip(*points)))
        maximum = 255 if k == 5 else 65535
        scale = tuple((max(axis) - m) / maximum for axis, m in zip(zip(*points), lo))
        values.extend(struct.pack("<6f", *lo, *scale))
        for point in points:
            col = [round((v - m) / s) if s else 0 for v, m, s in zip(point, lo, scale)]
            if k == 5:
                packed.extend(col)
            else:
                shorts.extend(struct.pack("<3H", *col))
    if not all((keys, lengths, values, shorts)):
        raise ValueError("Missing compressed animation tracks")
    # Some idle and aiming clips have no byte-compressed translations.
    head[68:72] = b"\xff" * 4 if packed else bytes(4)
    head[17:26] = bytes(types)
    head[26] = len(order)
    head[27] = len(clip.notes)
    struct.pack_into(
        "<6H", head, 4, len(keys), len(lengths) // 2, len(values) // 4, len(packed), 0, clip.frames
    )
    struct.pack_into("<I", head, 32, len(shorts) // 2)
    struct.pack_into("<ff", head, 40, fps, fps / clip.frames)
    bones = struct.pack(f"<{len(order)}H", *order)
    cues = b"".join(struct.pack("<Hxxf", i, t) for i, t in clip.notes)
    return bytes(head) + label.encode() + b"\0" + bones + cues + keys + lengths + values + shorts + packed


def empty(zone):
    return pack(compose(zone, read(zone, "reload"), read(zone, "rechamber")))
