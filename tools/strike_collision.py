"""Model-local bullet collision for field objects. Distances are IW4 inches."""

import json
from itertools import product


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def face(a, b, c):
    """Plane equation and the two dual vectors of a triangular face."""
    u, v = sub(b, a), sub(c, a)
    n = cross(u, v)
    size = dot(n, n)
    if size < 1e-12:
        raise ValueError("Degenerate collision face")
    plane = tuple(x / size**0.5 for x in n)
    s = tuple(x / size for x in cross(v, n))
    t = tuple(x / size for x in cross(n, u))
    return [*plane, dot(plane, a), *s, dot(s, a), *t, dot(t, a)]


def box(center, radius):
    if len(center) != 3 or len(radius) != 3 or min(radius) <= 0:
        raise ValueError("Invalid bounds")
    faces = []
    for axis, side in product(range(3), (-1, 1)):
        ring = []
        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            corners = [0, 0, 0]
            corners[axis] = side
            corners[(axis+1) % 3] = u * side
            corners[(axis+2) % 3] = v
            ring.append(tuple(x + r * k for x, r, k in zip(center, radius, corners)))
        a, b, c, d = ring
        faces.extend([face(a, b, c), face(a, c, d)])
    return dict(center=center, radius=radius, faces=faces)


HULLS = {
    "bw_guardian": [
        ((0, 0, 32), (3.3, 10.5, 6.8)), ((0, 0, 25.5), (3.0, 12, 1.5)),
        ((-2, 0, 17), (4.4, 4.7, 5)), ((0, 0, 12), (1.7, 1.7, 5)),
    ],
    "bw_hunter": [((0, 0, 0), (13.5, 1.7, 1.7)), ((0.25, 0, 1.5), (1.8, 11.6, 0.55))],
    "bw_rcxd": [
        ((0, 0, 4.65), (8.5, 3.4, 2.45)), ((0, 0, 7.55), (3.85, 3.3, 0.6)),
        *(((x, y, 3), (2.68, 1.27, 2.68)) for y in (-5.28, 5.28) for x in (-6.04, 6.04)),
    ],
    "bw_dragon": [
        ((0.15, 0, 0.2), (8.79, 4.03, 2.42)), ((1, 0, -3.76), (5.8, 1.67, 1.52)),
        *(((x, y, 1.2), (1.72, 1.72, 2.42)) for x in (-11.45, 11.45) for y in (-12.35, 12.35)),
    ],
    "bw_hound": [
        ((-2.0, 0, 17.4), (13.5, 4.55, 5.85)), ((8.3, 0, 23.6), (4.8, 3.8, 4.3)),
        ((14.5, 0, 28.7), (4.8, 3.7, 3.8)), ((20.5, 0, 27.3), (2.9, 2.1, 2.0)),
        *(((x, y, 9.9), (2.1, 1.55, 5.1)) for y in (-2.85, 2.85) for x in (-11.6, 7.6)),
    ],
}


def attach(raw, name):
    path = raw / "xmodel" / (name + ".json")
    header = json.loads(path.read_bytes())
    header["fieldCollision"] = [box(*bounds) for bounds in HULLS[name]]
    path.write_text(json.dumps(header, separators=(",", ":")), encoding="ascii")
