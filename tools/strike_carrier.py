"""Connect the player motion hierarchy to a locally mounted suit."""

import json
from math import cos, radians, sin
from strike_geometry import geometry, save


def radio(parts, top):
    # A shoulder transceiver and flexible whip follow the upper torso.
    # Sample the existing field equipment finishes, inside their UV islands.
    green, rubber, steel = (143, 175), (148, 359), (374, 239)
    black, webbing, enamel = (181, 400), (218, 350), (252, 266)

    def face(points, color, size=6):
        a, b, c, _ = points
        i, j, k = (v - u for u, v in zip(a, b))
        x, y, z = (v - u for u, v in zip(a, c))
        nx, ny, nz = j * z - k * y, k * x - i * z, i * y - j * x
        length = (nx * nx + ny * ny + nz * nz) ** 0.5
        normal = (nx / length, nz / length, -ny / length)
        uv = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for index in (0, 1, 2, 0, 2, 3):
            x, y, z = points[index]
            a, b = uv[index]
            tex = ((color[0] + size * a) / 512, (color[1] + size * b) / 512)
            parts.append(((x, z, -y), normal, tex, ((top, 1), (0, 0), (0, 0), (0, 0))))

    def box(x, y, z, w, h, d, color, uv=6):
        a, b, c = x - w * 0.5, y - h * 0.5, z - d * 0.5
        p, q, r = x + w * 0.5, y + h * 0.5, z + d * 0.5
        for off in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            vertices = ((a, b, c), (p, b, c), (p, q, c), (a, q, c), (a, b, r), (p, b, r), (p, q, r), (a, q, r))
            face([vertices[j] for j in off], color, uv)

    def collar(base, tip, lower, upper, color, n=10):
        def ring(pos, radius):
            return [
                (
                    pos[0] + radius * cos(radians(i * 360 / n)),
                    pos[1] + radius * sin(radians(i * 360 / n)),
                    pos[2],
                )
                for i in range(n)
            ]

        a, b = ring(base, lower), ring(tip, upper)
        for i in range(n):
            face((a[i - 1], a[i], b[i], b[i - 1]), color, 3)
        face((b[0], b[n // 4], b[n // 2], b[3 * n // 4]), color, 2)

    # Radio body, web straps, hard lid, thumbwheels and heat sink.
    x, y, z = -10.625, 4.4, 52
    box(x + 0.7, y, z, 4.8, 5.75, 11.9, webbing)
    box(x - 0.8, y, z + 0.45, 2.1, 5.1, 10.2, green)
    for dz in (-3.25, 0.25, 4.95):
        box(x - 0.14, y, z + dz, 4.1, 5.83, 0.77, black)
        box(x - 2.27, y, z + dz, 0.26, 1.3, 1.18, steel)
        box(x - 2.41, y, z + dz, 0.15, 0.86, 0.75, rubber)
    for i in range(6):
        box(x - 1.92, y + 0.7, z + 1.23 + i * 0.45, 0.29, 2.85, 0.22, black)
    box(x - 0.4, y, z + 5.88, 3.8, 5.5, 0.87, rubber)
    for dy in (-1.6, -0.27):
        collar((x - 0.6, y + dy, z + 6.32), (x - 0.6, y + dy, z + 7.06), 0.5, 0.47, green)
        box(x - 0.6, y + dy, z + 7.07, 0.6, 0.18, 0.09, enamel)
    a, b = x - 0.52, y + 1.6
    profile = [
        (0, 0, 6.17, 0.54),
        (0, 0, 7.36, 0.51),
        (0, 0, 7.48, 0.35),
        (-0.1, 0.02, 8.52, 0.3),
        (-0.42, 0.09, 10.87, 0.24),
        (-1.07, 0.17, 14.7, 0.175),
        (-2.63, 0.32, 20.33, 0.153),
        (-4.46, 0.57, 25.85, 0.14),
        (-4.52, 0.59, 26.35, 0.2),
    ]
    for i, (p, q) in enumerate(zip(profile, profile[1:])):
        p1, p2, p3, lr = p
        q1, q2, q3, ur = q
        collar((a + p1, b + p2, z + p3), (a + q1, b + q2, z + q3), lr, ur, steel if i == 1 else black)
    for i in range(5):
        h = z + 7.67 + i * 0.45
        collar((a - 0.08 * i, b, h), (a - 0.08 * i, b, h + 0.17), 0.37, 0.37, rubber)


def frame(raw, recon=False):
    # The MP tracks stabilize the pelvis before playing spine motion.
    # The mounted suit handles every joint beyond the torso and hips.
    nodes = []

    def add(name, parent, pos=(0, 0, 0), spin=(0, 0, 0, 1)):
        x, y, z = pos
        if parent is not None:
            nodes[parent].setdefault("children", []).append(len(nodes))
        nodes.append(dict(name=name, translation=[x, z, -y], rotation=list(spin)))
        return len(nodes) - 1

    def yaw(degrees):
        half = radians(degrees) * 0.5
        return (0, 0, sin(half), cos(half))

    root = add("tag_origin", None, spin=(-(2**-0.5), 0, 0, 2**-0.5))
    # Quarter turn into the actor coordinate system with a slight forward lean.
    half = radians(46.1)
    w, y = 2**-0.5 * cos(half), 2**-0.5 * sin(half)
    hip = add("j_mainroot", root, (-3.375, 0, 37.25), (-w, -y, -y, w))
    pivot = add("pelvis", hip)
    torso = add("torso_stabilizer", pivot, spin=(w, y, y, w))
    add("j_hip_le", pivot, (0, 0, 4.875), (-sin(0.03), cos(0.03), 0, 0))
    add("j_hip_ri", pivot, (0, 0, -4.875), (-cos(0.03), -sin(0.03), 0, 0))
    low = add("j_spinelower", torso, (0.125, 0, 5.25), (-w, -y, -y, w))
    support = add("back_low", low)
    mid = add("j_spineupper", support, (5.25, 0.25, 0), yaw(3))
    brace = add("back_mid", mid)
    top = add("j_spine4", brace, (4.125, 0, 0), yaw(1.5))
    neck = add("j_neck", top, (8.75, 0.125, 0), yaw(15))
    add("j_head", neck, (3.125, -0.25, 0), yaw(-6))

    # Weapon slots need to be on the player model itself. The equipment
    # follows the right and left wrist through the complete upper arm chain.
    for sign, side in ((1, "le"), (-1, "ri")):
        cl = add(
            "j_clavicle_" + side,
            top,
            (4.625, -0.2, sign * 1.375),
            (0.73, 0, 0.68, 0.02) if sign > 0 else (0, -0.73, -0.02, 0.68),
        )
        arm = add("j_shoulder_" + side, cl, (6.375 * sign, 0, 0), (-0.01, 0.42, -0.14, 0.90))
        elbow = add("j_elbow_" + side, arm, (11.75 * sign, 0.38 * sign, 0.2 * sign), yaw(-43.5))
        wrist = add("j_wrist_" + side, elbow, (10.19 * sign, 0, -0.19 * sign), (-0.75, -0.01, 0.06, 0.66))
        if sign > 0:
            add("tag_weapon_left", wrist, (-9.5, 40.2, -23.4), (0.89, 0.05, -0.33, 0.32))
        else:
            add("tag_weapon_right", wrist, (-7.6, 5.1, -6.9), (-0.33, -0.30, -0.90, 0.04))
    add("tag_inhand", top, (-12.2, 14.4, -28.5), (0.23, -0.67, 0.23, 0.67))
    add("tag_weapon_chest", top, (-12.2, 14.4, -28.5), (0.51, 0.49, 0.49, 0.51))
    add("tag_shield_back", top, (0, -8.4, 0.8), (-0.52, 0.48, -0.48, 0.52))
    add("tag_stowed_back", top, (0, -6.625, -3.125), (0.02, -0.12, 0.99, 0.01))
    add("tag_stowed_hip_rear", pivot, (-0.1, -6, -2.6), (-0.64, 0, -0.11, 0.76))

    parts = []
    # The small harness insert sits inside the front and back plates.
    for side in (-1, 1):
        for p, q in ((-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)):
            parts.append(
                (
                    (-3 + side * 0.1, 51 + q * 2, -2 * p * side),
                    (side, 0, 0),
                    (0.475 + 0.01 * p, 0.5 + 0.01 * q),
                    ((top, 1), (0, 0), (0, 0), (0, 0)),
                )
            )
    if recon:
        radio(parts, top)
    name = "bw_recon_carrier" if recon else "bw_plate_carrier"
    rel = "model/" + name + ".glb"
    geometry(raw / rel, {"mc/bw_guardian": parts}, nodes)
    desc = dict(
        _type="xmodel",
        _version=2,
        _game="iw4",
        type="animated",
        flags=0,
        rootBoneName="tag_origin",
        collLod=0,
        lods=[dict(file=rel, distance=7400)],
    )
    save(raw / "xmodel" / (name + ".json"), json.dumps(desc, indent=2).encode("ascii"))
    return [n["name"] for n in nodes]


RIGS = ("bw_plate_carrier", "bw_recon_carrier")


def export(raw, zone):
    """Match the MP attachment skeleton before binding the local suit."""
    joints = frame(raw)
    if frame(raw, True) != joints or len(joints) != len(set(joints)):
        raise ValueError("Both carriers require the same unique attachment hierarchy")

    classification = raw / "partclassification.csv"
    labels = classification.read_bytes()
    present = {row.split(b",", 1)[0].decode("ascii") for row in labels.splitlines()}
    locations = {
        "j_head": "head",
        "j_neck": "neck",
        "j_spine4": "torso_upper",
        "j_spineupper": "torso_upper",
        "j_spinelower": "torso_lower",
        "pelvis": "torso_lower",
    }
    with classification.open("ab") as stream:
        for joint in joints:
            if joint not in present:
                label = locations.get(joint, "none")
                stream.write(f"{joint},{label}\n".encode("ascii"))
    zone.extend("xmodel," + name for name in RIGS)
