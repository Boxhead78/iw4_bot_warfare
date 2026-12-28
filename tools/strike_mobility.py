"""Original scout rotorcraft and mobile weapons platform. Run in Blender."""

import struct
import sys
from math import acos, atan2, cos, hypot, sin, tau
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strike_devices import Parts, save


def hull(p, profiles, key, smooth=True, n=20):
    rows = []
    for x, depth, rise, height in profiles:
        rows.append([(x, depth * cos(i * tau / n), height + rise * sin(i * tau / n)) for i in range(n)])
    p.solid(rows, key, smooth)


def rotor(p, z, sign):
    # Two independent swash plates and opposite, variable-chord blades.
    p.motor((0, 0, z), 2, sign)
    p.tube((0, 0, z - 0.29), (0, 0, z + 0.32), 1.08, "black", 14)
    for k in range(2):
        a = k * tau / 2 + (0.36 if sign < 0 else 0)

        def at(x, y, d, a=a):
            return (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z + d + sign * y * 0.09)

        p.tube(at(0.58, 0, 0), at(3.2, 0, 0), 0.35, "alloy", 10, 0.22)
        p.tube(at(2.45, 0, -0.31), at(2.45, 0, 0.34), 0.22, "silver", 10)
        blade = [
            (2.2, -0.33),
            (4, -0.92),
            (11, -1.05),
            (14, -0.94),
            (16, -0.45),
            (16, 0.61),
            (12, 0.82),
            (5, 0.74),
            (2.2, 0.34),
        ]
        p.plate([at(x, y * sign, -0.075) for x, y in blade], (0, 0, 0.15), "black")
        for start, width, shade in [(13.4, 0.31, "tape"), (14.25, 0.84, "amber")]:
            p.plate(
                [
                    at(x, y * sign, 0.105)
                    for x, y in ((start, -0.78), (start + width, -0.57), (start + width, 0.49), (start, 0.54))
                ],
                (0, 0, 0.035),
                shade,
            )
    p.fixed()


def scout(p):
    # The sensor cluster is slung below a light coaxial rotorcraft.
    body = [
        (-10, 0.68, 0.75, 1),
        (-7, 1.56, 1.49, 0.6),
        (-4.5, 2.77, 2.12, 0.1),
        (-0.6, 3.54, 2.69, 0.06),
        (3.4, 3.38, 2.71, -0.08),
        (6.1, 2.83, 2.24, -0.34),
        (7.7, 1.92, 1.6, -0.62),
        (8.2, 0.86, 0.93, -0.62),
    ]
    hull(p, body, "panel")
    for start, end, paint in ((1, 4, "olive"), (3, 6, "sand"), (5, 7, "black")):
        panels = []
        for i in range(start, end):
            x, w, h, z = body[i]
            rows = [
                (x, (w + 0.09) * cos(k * tau / 20), z + (h + 0.09) * sin(k * tau / 20)) for k in range(1, 10)
            ]
            panels.append(rows)
        first = len(p.vertices)
        for row in panels:
            p.vertices.extend(row)
        for i in range(len(panels) - 1):
            for j in range(8):
                idx = first + i * 9 + j
                p.face((idx, idx + 1, idx + 10, idx + 9), paint, True)
    p.tube((7.74, 0, -0.64), (8.32, 0, -0.64), 1.33, "black", 16, 1.14, 0.11)
    for sign in (-1, 1):
        p.box((4.8, sign * 3.085, -0.33), (1.6, 0.18, 0.18), "amber", 0.03, -0.21 * sign)
        for t in (0, 1, 2):
            p.box((3.45 + 0.32 * t, sign * (3.28 - 0.03 * t), 0.78), (0.13, 0.21, 0.6), "black", 0.034)
        p.box((-0.6, sign * 2.15, 2.11), (1.7, 0.32, 0.19), "alloy", 0.06)
    p.tube((-8.8, 0, 1.05), (-20.1, 0, 2.73), 0.72, "alloy", 14, 0.32)
    p.tube((-12.4, 0, 1.58), (-13.1, 0, 1.7), 0.68, "amber", 14, 0.63)
    p.plate(
        [
            (-17.7, -0.14, 2.4),
            (-20.75, -0.14, 6.42),
            (-21.8, -0.14, 6.42),
            (-20.7, -0.14, 0.6),
            (-20, -0.14, 0.42),
        ],
        (0, 0.28, 0),
        "olive",
    )
    p.plate(
        [(-20.1, -0.16, 5.75), (-20.75, -0.16, 6.43), (-21.8, -0.16, 6.43), (-21.67, -0.16, 5.75)],
        (0, 0.32, 0),
        "amber",
    )
    p.box((-18.9, 0, 2.55), (2.8, 8.35, 0.22), "panel", 0.1)
    p.tube((0, 0, 2.7), (0, 0, 4.2), 1.45, "alloy", 16, 0.96)
    p.tube((0, 0, 3.4), (0, 0, 7.63), 0.43, "silver", 14)
    for z in (4.38, 5.83, 7.2):
        p.tube((0, 0, z), (0, 0, z + 0.19), 0.73, "black", 16)
    p.tube((3.72, 0, -2.36), (3.72, 0, -3.3), 1.82, "alloy", 14, 1.53)
    hull(
        p,
        [
            (1.47, 0.84, 0.83, -4.58),
            (2.25, 1.98, 1.68, -4.58),
            (3.75, 2.08, 1.97, -4.58),
            (5.22, 1.86, 1.7, -4.58),
            (5.64, 1.21, 1.34, -4.58),
        ],
        "black",
    )
    p.optic(5.47, 0, -4.62, 1.43)
    p.optic(8.27, 0, -0.64, 1.08)
    p.antenna(-5.3, 0, 2.05, 2.26, 0.59)
    for s in (-1, 1):
        p.box((4.12, s * 2.15, -3.39), (1, 0.46, 2.78), "alloy", 0.15)
        p.tube((4.14, s * 2.07, -4.63), (4.14, s * 2.52, -4.63), 0.62, "panel", 12, 0.51)
        p.box((-0.2, s * 3.23, 0.16), (5.8, 0.47, 1.3), "black", 0.13)
        for k in range(8):
            p.box((-2.4 + k * 0.63, s * 3.54, 0.18), (0.22, 0.14, 1.13), "alloy", 0.05)
        p.box((3.74, s * 3.17, 0.23), (1.2, 0.43, 0.64), "red" if s < 0 else "light", 0.1)
        p.tube((-2.6, s * 1.26, 2), (-5.67, s * 1.33, 2), 0.55, "alloy", 12, 0.42)
        p.tube((-5.7, s * 1.33, 2), (-5.87, s * 1.33, 2), 0.4, "dark", 12)
        p.tube((-3.12, s * 1.1, 3.1), (-3.12, s * 1.1, 3.44), 0.22, "silver", 8)
        for x in (-3.81, 3.12):
            p.tube((x, s * 2.44, -1), (x, s * 5.44, -6.63), 0.22, "black", 10, 0.15)
            p.tube((x, s * 5.37, -6.36), (x, s * 5.52, -6.9), 0.43, "alloy", 10)
        p.tube((-7.33, s * 5.49, -6.87), (6.62, s * 5.49, -6.87), 0.21, "rubber", 10)
        p.tube((6.62, s * 5.49, -6.87), (7.83, s * 5.49, -6.2), 0.21, "rubber", 10)
        p.tube((0, s * 0.7, 4.36), (1.3, s * 0.73, 5.21), 0.09, "silver", 7)
    rotor(p, 5.16, 1)
    rotor(p, 6.94, -1)


RADIUS = 4.25
HALF = RADIUS * tau * 0.5
LENGTH = 3 * tau * RADIUS
PADS = 36
AXLE = 4.78


def track(distance):
    # Tangent and centre along a closed run. One circuit makes exactly
    # three turns of the matching sprockets, including the return run.
    pos = (distance % LENGTH) / RADIUS
    if pos < tau:
        return (RADIUS * pos - HALF, AXLE + RADIUS, 0)
    if pos < 1.5 * tau:
        a = pos - tau
        return (HALF + RADIUS * sin(a), AXLE + RADIUS * cos(a), a)
    if pos < 2.5 * tau:
        return (HALF - (pos - 1.5 * tau) * RADIUS, AXLE - RADIUS, 0.5 * tau)
    a = pos - 2 * tau
    return (-HALF + RADIUS * sin(a), AXLE + RADIUS * cos(a), a)


# IW4 script models keep child translations at their bind pose. Two
# virtual links position each shoe by rotation alone. The terminal joint
# independently follows the tangent. Every pose closes on the sprockets.
LINK = 10.1


def angles(at):
    x, z, tangent = track(at)
    gap = acos(hypot(x, z - AXLE) / (2 * LINK))
    first = atan2(AXLE - z, x) - gap
    return first, 2 * gap, tangent - first - 2 * gap


def links(at):
    first, bend, _ = angles(at)
    return (
        (0, 0, AXLE),
        (LINK * cos(first), 0, -LINK * sin(first)),
        (LINK * cos(first + bend), 0, -LINK * sin(first + bend)),
    )


class Tracks(Parts):
    def rig(self, out, name):
        # Matched left and right pads share a drive. The script starts or
        # arrests the track only after resolving terrain and obstacles.
        nodes = [
            {
                "name": "tag_origin",
                "translation": [0, 0, 0],
                "rotation": [-(2**-0.5), 0, 0, 2**-0.5],
                "children": [],
            }
        ]
        bones = [0] * len(self.vertices)
        jobs = []

        def joint(parent, pos, label, at, part):
            n = len(nodes)
            nodes[parent].setdefault("children", []).append(n)
            x, y, z = pos
            nodes.append({"name": label, "translation": [x, z, -y]})
            jobs.append((at, part))
            return n

        motor = 0
        for i, (start, pos, status, distance) in enumerate(self.bodies):
            if pos is None:
                continue
            end = self.bodies[i + 1][0] if i + 1 < len(self.bodies) else len(self.vertices)
            motor += 1
            if status == "pad":
                first, second, foot = links(distance)
                a = joint(0, first, f"tag_link_a_{motor}", distance, 0)
                b = joint(a, second, f"tag_link_b_{motor}", distance, 1)
                slot = joint(b, foot, f"tag_motor_{motor}", distance, 2)
            else:
                slot = joint(0, pos, f"tag_motor_{motor}", 0, None)
            bones[start:end] = [slot] * (end - start)
        for mode, count, rate, sign in (("drive", 54, 114, 1), ("reverse", 54, 114, -1), ("stop", 2, 20, 0)):
            buf = bytearray(struct.pack("<HHHBBH", 18, count, len(nodes), 1, 0, rate))
            buf.extend(bytes(2 * ((len(nodes) + 7) // 8)))
            for node in nodes:
                buf.extend(node["name"].encode("ascii") + b"\0")
            for i, node in enumerate(nodes):
                x, z, my = node["translation"]
                if not i or not sign:
                    buf.extend(struct.pack("<HH3f", 0, 1, x, -my, z))
                    continue
                at, part = jobs[i - 1]
                buf.extend(struct.pack("<H", count + 1))
                for frame in range(count + 1):
                    travelled = sign * LENGTH * (frame % count) / count
                    if part is None:
                        theta = travelled / RADIUS
                    else:
                        theta = angles(at + travelled)[part] - angles(at)[part]
                    q = round(32767 * sin(theta / 2)) * (-1 if cos(theta / 2) < 0 else 1)
                    buf.extend(struct.pack("<hhh", 0, q, 0))
                buf.extend(struct.pack("<H3f", 1, x, -my, z))
            buf.extend(b"\0")
            save(out / "raw" / "xanim" / f"{name}_{mode}", buf)
        return nodes, bones


def running_gear(p):
    for x in (-HALF, -HALF / 3, HALF / 3, HALF):
        p.motor((x, 0, AXLE), "idler")
        for s in (-1, 1):

            def ring(a, b, r, key, n=20, x=x, s=s):
                p.tube((x, a * s, AXLE), (x, b * s, AXLE), r, key, n)

            ring(9.26, 14.18, 3.98, "rubber")
            ring(13.92, 14.3, 3.39, "alloy")
            ring(14.24, 14.47, 2.95, "panel")
            ring(14.45, 14.78, 1.28, "black")
            ring(14.77, 14.95, 0.76, "silver", 10)
            for i in range(8):
                a = tau * i / 8
                hx = x + cos(a) * 2.21
                hz = AXLE + sin(a) * 2.21
                p.tube((hx, s * 14.43, hz), (hx, s * 14.53, hz), 0.53, "dark", 8)
                if i % 2 == 0:
                    p.tube(
                        (x + 1.6 * cos(a), s * 14.41, AXLE + 1.6 * sin(a)),
                        (x + 1.6 * cos(a), s * 14.69, AXLE + 1.6 * sin(a)),
                        0.18,
                        "alloy",
                        6,
                    )
        p.fixed()
    for i in range(PADS):
        at = i * LENGTH / PADS
        x, z, a = track(at)
        p.motor((x, 0, z), "pad", at)
        for s in (-1, 1):
            begin = len(p.vertices)
            p.box((0, s * 11.83, 0), (2.09, 5.69, 0.55), "black")
            p.box((0, s * 11.83, 0.38), (0.64, 5.21, 0.26), "rubber")
            p.tube((-0.76, s * 14.62, 0), (-0.76, s * 14.96, 0), 0.195, "alloy", 6)
            for j in range(begin, len(p.vertices)):
                u, y, v = p.vertices[j]
                p.vertices[j] = (x + u * cos(a) + v * sin(a), y, z + v * cos(a) - u * sin(a))
        p.fixed()


def rover(p):
    # Protected belly, chamfered glacis, side skirts and a separate engine deck.
    p.box((0, 0, 6.42), (32.4, 17.92, 7.36), "black", 1.17)
    p.plate(
        [
            (x, -9.16, z)
            for x, z in [
                (-16.5, 6.6),
                (-16.5, 11.3),
                (-13.4, 13.7),
                (9, 13.7),
                (17.65, 10.48),
                (17.65, 7.91),
                (13.8, 5.9),
            ]
        ],
        (0, 18.32, 0),
        "olive",
    )
    p.box((-1.4, 0, 13.72), (19.64, 17, 0.62), "panel", 0.25)
    p.box((17.48, 0, 9.12), (1.2, 17.5, 2.4), "alloy", 0.32)
    p.box((18.11, 0, 9.12), (0.42, 12.76, 1.58), "black", 0.13)
    for i in range(-5, 6):
        p.box((18.32, i * 1.03, 9.08), (0.17, 0.18, 1.44), "panel")
    p.box((12.6, 0, 13.14), (5.5, 8.48, 2.97), "sand", 0.48)
    p.box((15.3, 0, 13.18), (0.74, 7.58, 2.35), "black", 0.18)
    p.optic(15.56, 0, 13.08, 1.02)
    for s in (-1, 1):
        p.box((15.72, s * 2.35, 13.25), (0.28, 1.62, 0.75), "light")
        p.box((15.72, s * 2.35, 12.57), (0.28, 1.62, 0.28), "amber")
        p.box((-0.36, 11.83 * s, 10.17), (30.62, 6.71, 1.05), "panel", 0.33)
        p.box((-1.23, 11.71 * s, 11.23), (27.5, 5.91, 1.17), "olive", 0.33)
        p.box((-6.88, 11.72 * s, 12.01), (12.47, 5.18, 0.92), "sand", 0.21)
        p.box((-6.88, 11.72 * s, 12.51), (10.58, 4.24, 0.21), "black")
        for i in range(10):
            p.box((-11.64 + i * 1.05, 11.72 * s, 12.68), (0.42, 4.16, 0.22), "panel")
        for x in (2.43, 7.43, 9.43):
            p.box((x, s * 11.74, 11.83), (1.18, 5.05, 0.14), "tape", angle=0.16 * s)
        for x in (-12.87, -4.18, 4.18, 12.87):
            p.tube((x, 8.29 * s, AXLE), (x, 10.32 * s, AXLE), 1.42, "black", 10)
            p.tube((x, s * 15.09, 10.21), (x, s * 15.32, 10.21), 0.34, "alloy", 6)
        for x in (-14.13, 13.24):
            p.tube((x, s * 9.31, 10.24), (x, s * 9.31, 12.46), 0.22, "black", 7)
            p.tube((x, s * 9.31, 12.43), (x, s * 14.14, 12.43), 0.22, "black", 7)
            p.tube((x, s * 14.14, 12.43), (x, s * 14.14, 10.24), 0.22, "black", 7)
        p.box((-16.6, s * 6.66, 9.32), (1.14, 3.8, 2.17), "black", 0.25)
        p.box((-17.21, s * 6.66, 9.65), (0.31, 2.93, 0.79), "red", 0.12)
        p.tube((-10, s * 6.3, 13.5), (-10, s * 6.3, 15.92), 0.7, "alloy", 10, 0.48)
        p.antenna(-10, s * 6.3, 15.87, 18.4 if s == 1 else 13.41, 0.2)

    # Offset feed chest on the left and a dual-field sight on the right.
    for a, b, r, key in [
        (13.91, 14.87, 7.23, "rubber"),
        (14.86, 16.18, 6.85, "sand"),
        (16.15, 16.9, 6.12, "alloy"),
        (16.87, 18.06, 5.72, "black"),
    ]:
        p.tube((0, 0, a), (0, 0, b), r, key, 24, bevel=0.15)
    p.box((0, 0, 18.26), (8.64, 14.2, 1.62), "olive", 0.32)
    for s in (-1, 1):
        p.plate(
            [
                (x, s * 4.12 - 0.72, z)
                for x, z in [(-4.27, 18), (-3.23, 23.57), (-1.84, 25.39), (2.97, 25.39), (4.28, 18)]
            ],
            (0, 1.44, 0),
            "sand",
        )
        p.tube((0, 0, 22.58), (0, s * 5.87, 22.58), 2.29, "black", 18, 1.91)
        p.tube((0, s * 5.66, 22.58), (0, s * 6.11, 22.58), 1.52, "alloy", 14)
        p.tube((0, s * 6.02, 22.58), (0, s * 6.23, 22.58), 0.68, "silver", 6)
        p.tube((-10, s * 1.24, 21.08), (-4.31, s * 3.94, 18.26), 0.36, "black", 10)
    p.box((-1.36, 8.08, 22.37), (9.71, 4.03, 6.75), "olive", 0.43)
    p.box((-1.36, 8.08, 25.74), (10.06, 4.47, 0.74), "sand", 0.24)
    p.box((-1.58, 10.17, 22.43), (6.27, 0.31, 4.46), "panel", 0.16)
    for x in (-4.2, 1.2):
        p.box((x, 10.32, 22.6), (0.6, 0.44, 5.63), "black", 0.14)
    # Curved steel guide carries the linked belt from the chest into the feed.
    p.box((-2.66, 7.23, 26.13), (4.5, 2.38, 0.29), "rubber", 0.08)
    p.box((-2.34, 2.67, 25.09), (4.74, 2.57, 1.05), "black", 0.26)
    for i in range(9):
        a, b = i / 9, (i + 1) / 9
        y1, z1 = 7.49 - a * 5.7, 25.95 + 1.64 * sin(a * tau * 0.5) - 1.72 * a
        y2, z2 = 7.49 - b * 5.7, 25.95 + 1.64 * sin(b * tau * 0.5) - 1.72 * b
        p.plate(
            [(-4.37, y1, z1 - 0.34), (-1.41, y1, z1 - 0.34), (-1.41, y2, z2 - 0.34), (-4.37, y2, z2 - 0.34)],
            (0, 0, -0.17),
            "panel",
        )
        p.tube((-3.44, y1, z1), (-3.44, y2, z2), 0.23, "alloy", 7)
    p.box((-10.43, 0, 22.64), (0.55, 4.76, 3.94), "panel", 0.22)
    p.box((-10.78, 0, 22.65), (0.49, 3.83, 1.36), "rubber", 0.16)
    for s in (-1, 1):
        p.box((-16.66, s * 2.52, 10.36), (0.44, 2.21, 2.18), "panel", 0.11)
        p.tube((-16.76, s * 2.52, 10.36), (-17.72, s * 2.52, 10.36), 0.94, "black", 12, 0.82)
        p.tube((-17.43, s * 2.52, 10.36), (-17.84, s * 2.52, 10.36), 0.63, "dark", 12)
        p.box((4.87, 8.14 * s, 13.55), (3.61, 0.62, 1.47), "alloy", 0.12)
        p.box((4.87, 8.14 * s, 14.33), (1.2, 0.71, 0.22), "black")
        p.box((8.13, 8.14 * s, 13.48), (1.55, 1.49, 0.81), "panel", 0.13)
        p.tube((8.13, 8.14 * s, 13.68), (8.13, 8.14 * s, 14.13), 0.44, "alloy", 6)
    for i in range(8):
        a = i / 7
        y = 7.49 - a * 5.7
        z = 25.95 + 1.64 * sin(a * tau * 0.5) - 1.72 * a
        p.tube((-4.34, y, z), (-1.26, y, z), 0.38, "brass", 8, 0.285)
        p.tube((-3.75, y, z), (-3.15, y, z), 0.46, "black", 8)
        p.tube((-1.32, y, z), (-0.39, y, z), 0.29, "alloy", 8, 0.08)
    p.box((2.61, -6.85, 24.07), (7.63, 5.07, 6.41), "panel", 0.58)
    p.box((6.22, -6.85, 24.07), (1.28, 4.67, 5.89), "black", 0.22)
    p.optic(6.7, -6.84, 24.97, 1.78)
    p.optic(6.8, -7.8, 22.44, 0.68)
    p.box((6.91, -6.17, 22.38), (0.39, 1.36, 0.74), "glass", 0.12)
    p.box((3.42, -6.84, 27.46), (8.84, 5.46, 0.51), "sand", 0.19)
    for i in range(5):
        p.box((i * 0.99, -9.4, 24.15), (0.38, 0.22, 4.02), "alloy")
    # Receiver, upper rail, perforated barrel sleeve and recessed muzzle.
    p.box((-1.28, 0, 22.68), (18.47, 5.56, 4.88), "black", 0.52)
    p.box((-1.48, 0, 25.02), (16.42, 4.76, 0.92), "olive", 0.27)
    for i in range(12):
        p.box((-7.55 + i * 1.11, 0, 25.64), (0.65, 2.56, 0.36), "alloy")
    p.box((6.56, 0, 22.63), (3.43, 6.09, 5.07), "sand", 0.51)
    for a, b, r, end, key in [
        (7.6, 9.56, 2, 1.75, "alloy"),
        (9.54, 16.62, 1.62, 1.56, "black"),
        (16.5, 17.63, 1.66, 1.66, "alloy"),
        (17.6, 23.6, 0.89, 0.78, "black"),
        (23.19, 24.41, 1.06, 1.06, "alloy"),
        (24.4, 27.21, 1.22, 1.09, "black"),
        (27.17, 27.28, 0.78, 0.78, "dark"),
    ]:
        p.tube((a, 0, 22.63), (b, 0, 22.63), r, key, 14, end, 0.1)
    for i in range(6):
        a = i * tau / 6
        for j in range(5):
            x = 10.62 + j * 1.18
            p.tube(
                (x, cos(a) * 1.46, 22.63 + sin(a) * 1.46),
                (x, cos(a) * 1.65, 22.63 + sin(a) * 1.65),
                0.37,
                "dark",
                8,
            )
    running_gear(p)


def vehicles(dest):
    p = Parts()
    scout(p)
    p.export(dest, "bw_scout", 512)
    p = Tracks()
    rover(p)
    p.export(dest, "bw_rover", 1024)


if __name__ == "__main__":
    vehicles(Path(sys.argv[sys.argv.index("--") + 1]))
