"""Compact IW4 view rigs for the full MP5 and the stocked MP9."""

import sys
from pathlib import Path
from math import cos, sin, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arsenal_service_rifles  # noqa: E402,F401
from arsenal_folded import Compact, Folded, CompactGrip, FINISH  # noqa: E402
from arsenal_mounts import full_kit  # noqa: E402

FINISH.update(
    {
        "blueblack": ((0.049, 0.054, 0.062), 0.449, 0.382),
        "phosphor": ((0.033, 0.039, 0.037), 0.317, 0.441),
        "ebonite": ((0.036, 0.039, 0.038), 0.157, 0.62),
        "clearcoat": ((0.082, 0.088, 0.09), 0.494, 0.357),
        "ironoxide": ((0.071, 0.068, 0.063), 0.574, 0.415),
        "butyl": ((0.021, 0.021, 0.022), 0.093, 0.762),
        "khaki": ((0.138, 0.119, 0.086), 0.24, 0.553),
    }
)


def roller_stock(p):
    def section(x, z, low, w):
        return [
            (x, y * w, low + (z - low) * v)
            for y, v in (
                (-0.96, 0.24),
                (-1, 0.52),
                (-0.98, 0.758),
                (-0.81, 0.882),
                (-0.534, 0.964),
                (0, 1.0),
                (0.534, 0.964),
                (0.81, 0.882),
                (0.98, 0.758),
                (1, 0.52),
                (0.96, 0.24),
                (0.89, 0.092),
                (0.718, 0.028),
                (0, 0),
                (-0.718, 0.028),
                (-0.89, 0.092),
            )
        ]

    p.solid(
        [
            section(x, h, t, w)
            for x, h, t, w in (
                (-14.927, 3.126, -2.36, 1.123),
                (-14.539, 3.168, -2.331, 1.107),
                (-10.51, 3.212, 0.166, 1.052),
                (-9.619, 3.257, 0.693, 1.036),
                (-6.144, 3.324, 1.043, 1.048),
                (-5.372, 3.329, 1.012, 1.051),
                (-4.199, 3.143, 0.717, 0.977),
            )
        ],
        "ebonite",
        True,
    )
    p.solid(
        [
            section(-15.27, 3.105, -2.428, 1.088),
            section(-15.18, 3.228, -2.478, 1.148),
            section(-14.978, 3.202, -2.428, 1.173),
            section(-14.861, 3.191, -2.396, 1.124),
        ],
        "butyl",
        True,
    )
    for i in range(13):
        p.box((-15.277, 0, -1.994 + i * 0.371), (0.062, 1.922, 0.119), "groove", 0.029)
    p.box((-4.506, 0, 1.717), (0.732, 2.053, 2.682), "blueblack", 0.172)
    for s in (-1, 1):
        p.disc(-4.112, s * 0.929, 1.009, 0.231, s, "ironoxide")
        p.disc(-4.112, s * 1.017, 1.009, 0.134, s, "deep")
        p.box((-13.176, 1.023 * s, 0.486), (1.428, 0.17, 1.548), "blueblack", 0.101)
        p.box((-13.216, 1.102 * s, 0.486), (0.713, 0.111, 1.23), "groove", 0.049)
        for z in (0.148, 0.826):
            p.disc(-13.163, s * 1.13, z, 0.131, s, "parker")


def roller_drum(p, rear, front):
    # The diopter and its carrier swing out together when an optic is selected.
    p.bind("tag_sight_on")
    eye = 4.835 + rear * 0.00629
    p.box((rear + 0.08, 0, 3.747), (2.037, 1.681, 0.402), "blueblack", 0.121)
    p.box((rear + 0.03, 0, 3.995), (1.284, 1.433, 0.346), "oil", 0.068)
    # Recess the supporting lip below the ray cone, including the back
    # edge of the drum. Cut the side wall short of the sight axis.
    p.tube((rear - 0.118, 0, 3.927), (rear + 0.003, 0, 4.31), 0.702, "blacked", 32, bevel=0.052)
    p.tube((rear - 0.048, 0, 4.127), (rear - 0.031, 0, 4.24), 0.761, "ironoxide", 34, bevel=0.031)
    p.tube((rear, 0, 4.228), (rear + 0.013, 0, 4.321), 0.708, "blueblack", 34)
    for s in (-1, 1):
        p.tube((rear + 0.126, 0.594 * s, 3.989), (rear + 0.126, 0.811 * s, 3.989),
               0.203, "oil", 19, bevel=0.024)
        p.disc(rear + 0.126, 0.807 * s, 3.989, 0.184, s, "parker")
        p.box((rear + 0.126, 0.847 * s, 3.982), (0.062, 0.022, 0.268), "deep", 0.008)
    # Both lips follow the opening towards the front post. Their angular
    # diameters are deliberately different, so only one rim frames the view.
    for i in range(32):
        t = tau * (i + 0.5) / 32
        x, y = rear + 0.628 * cos(t), 0.659 * sin(t)
        if abs(y) < 0.483:
            continue
        p.tube((x - 0.013, y, 4.216), (x + 0.047, y, eye + 0.436), 0.093, "blueblack", 9, bevel=0.023)
    for x in (rear - 0.515, rear + 0.407):
        hole = 0.338 if x < rear else 0.479
        p.ring(x, eye, hole + 0.161, hole, 0.111, "blacked", 48)
        p.ring(x - 0.12, eye, hole + 0.142, hole + 0.041, 0.036, "phosphor", 48)
    p.tube((rear + 0.027, 0, eye + 0.462), (rear + 0.039, 0, eye + 0.536), 0.687, "blacked", 34, bevel=0.024)
    for side in (-1, 1):
        p.box((rear - 0.474, side * 0.511, eye - 0.041), (0.415, 0.132, 0.219), "blueblack", 0.041)
        p.box((rear - 0.684, side * 0.526, eye - 0.041), (0.043, 0.085, 0.141), "mark", 0.016)
    p.closed_post(front, 4.835 + front * 0.00629, 3.312, 0.654)
    p.bind()


def full_size(out):
    p = Folded(17.62, 2.386, 4.091)
    roller_stock(p)
    p.controls(6.042, -3.55, 0.816, 1.201, "ebonite", 0.773, 0.944, True, 0.191)
    p.box((-1.16, 0, 1.32), (5.493, 1.602, 1.952), "ebonite", 0.269)
    p.box((1.118, 0, 2.051), (10.699, 1.878, 1.415), "blueblack", 0.233)
    p.shroud(-4.497, 6.759, 2.918, 0.839, "blueblack", n=28)
    p.shroud(6.032, 14.986, 3.051, 0.486, "phosphor", n=23)
    p.shroud(6.341, 16.51, p.bore, 0.609, "ironoxide", n=24)
    p.shroud(6.481, 6.841, 2.449, 0.833, "oil")
    for s in (-1, 1):
        p.box((0.364, 0.921 * s, 1.86), (8.319, 0.113, 0.556), "phosphor", 0.049)
        p.box((0.361, 0.969 * s, 1.855), (7.996, 0.054, 0.221), "black", 0.026)
        p.box((6.928, 0.971 * s, 2.205), (1.197, 0.088, 0.596), "blueblack", 0.054)
        p.ribbon((5.211, 3.641), (9.533, 3.548), 0.147, 0.087, "parker", 0.321 * s)
        p.disc(3.039, 0.935 * s, 1.465, 0.139, s, "ironoxide")
        p.disc(-3.203, 0.955 * s, 1.736, 0.214, s, "parker")
        p.disc(-3.203, 1.02 * s, 1.736, 0.113, s, "black")
    p.action(3.126, 5.17, 0.791, 9.246, True)
    p.box((9.397, 0.419, 3.216), (4.817, 0.131, 0.242), "groove", 0.049)
    p.side(
        [
            (6.369, 2.759),
            (7.13, 2.886),
            (14.567, 2.731),
            (14.714, 2.049),
            (14.102, 1.213),
            (7.308, 0.79),
            (6.449, 1.022),
        ],
        2.183,
        "ebonite",
    )
    for s in (-1, 1):
        p.ribbon((6.99, 1.216), (14.103, 1.617), 0.11, 0.095, "slab", 1.073 * s)
        p.ribbon((7.22, 2.57), (14.027, 2.441), 0.071, 0.063, "tire", 1.089 * s)
        p.disc(14.011, 1.109 * s, 1.979, 0.193, s, "blacked")
        p.disc(14.011, 1.184 * s, 1.979, 0.114, s, "parker")
        for i in range(3):
            p.box((6.897 + i * 0.263, 1.101 * s, 1.996), (0.136, 0.063, 0.723), "slab", 0.026)
    p.box((9.926, 0, 0.814), (2.357, 1.982, 0.48), "blacked", 0.133)
    p.forward(9.926, 0.923, "ebonite", "tire", -0.111, 3.027)
    p.well(4.702, 0.203, 1.743, "blueblack", "phosphor", 0.061, 0.798, 2, 5.589)
    p.box((15.029, 0, 2.919), (1.003, 1.55, 1.355), "blueblack", 0.163)
    p.shroud(14.931, 15.562, p.bore, 0.794, "phosphor")
    p.shroud(15.427, 16.908, p.bore, 0.459, "parker")
    p.shroud(16.146, 16.454, p.bore, 0.555, "oil")
    p.breech(16.871, p.tip, 0, p.bore, 0.425, 0.204, "blueblack", 22)
    p.rail(-1.322, 4.939, 3.779, "blacked", 13)
    roller_drum(p, -2.685, 15.014)
    p.reflex(1.663, 3.977, 5.436)
    full_kit(p, 1.627, 3.978, (5.801, 5.573, 5.481))
    p.quiet(p.tip, p.bore)
    # The world SMG pose has a narrower span than the MP5K view hands.
    # Fit the foregrip between the fingers without changing the sight line.
    p.skin(out, "bw_mp5compact", 0.77, (-10.97, 0, -2.309), ratio=4)


def compact_stock(p, hinge):
    for n in range(3):
        base = -0.356 + n * 0.724
        p.tube(
            (hinge, -0.474, base),
            (hinge, -0.474, base + 0.673),
            0.462,
            "ironoxide" if n == 1 else "ebonite",
            22,
            bevel=0.061,
        )
    p.tube((hinge, -0.474, -0.456), (hinge, -0.474, 1.779), 0.211, "oil", 16, bevel=0.038)
    p.box((hinge - 0.41, -0.119, 0.621), (1.105, 1.552, 1.658), "ebonite", 0.183)
    p.side(
        [
            (-14.994, 1.038),
            (-14.311, 1.401),
            (hinge - 0.68, 1.287),
            (hinge - 0.883, 0.422),
            (-14.298, 0.469),
            (-14.843, 0.174),
        ],
        1.121,
        "ebonite",
    )
    p.side(
        [
            (-14.929, -2.36),
            (-14.232, -2.356),
            (hinge - 0.694, 0.051),
            (hinge - 0.788, 0.742),
            (-14.403, -1.547),
        ],
        0.807,
        "ebonite",
    )
    p.side(
        [
            (-15.114, 1.254),
            (-14.65, 1.215),
            (-14.133, 0.433),
            (-14.262, -1.878),
            (-14.81, -2.577),
            (-15.342, -2.52),
        ],
        1.358,
        "ebonite",
    )
    for s in (-1, 1):
        p.ribbon((-14.43, 1.018), (hinge - 0.917, 0.979), 0.143, 0.084, "slab", 0.579 * s)
        p.ribbon((-14.529, -2.091), (hinge - 1.071, 0.254), 0.096, 0.106, "slab", 0.428 * s)
        p.disc(hinge - 0.77, 0.637 * s, 0.817, 0.155, s, "parker")
        p.disc(-14.576, 0.691 * s, 0.593, 0.135, s, "clearcoat")
    p.ribbon((-15.19, 1.08), (-15.41, -2.467), 0.222, 1.401, "butyl")
    for j in range(9):
        p.box((-15.491 + 0.021 * j, 0, -2.266 + 0.387 * j), (0.127, 1.344, 0.167), "groove", 0.046)


def compact_mag(p):
    p.bind("tag_clip")
    a, b = -2.307, -3.094
    for z1, z2, c, key, span in ((0.167, -6.361, a, "phosphor", 1.451), (-6.07, -6.533, b, "ebonite", 1.613)):
        mid = c - 0.86 if c == a else c
        p.side(
            [(c - span * 0.5, z1), (c + span * 0.5, z1), (mid + span * 0.5, z2), (mid - span * 0.5, z2)],
            0.98 if c == a else 1.163,
            key,
        )
    for s in (-1, 1):
        for j in range(4):
            p.disc(-2.569 - j * 0.031, 0.488 * s, -4.862 - j * 0.307, 0.063, s, "deep")
        p.ribbon((-3.44, -4.226), (-3.676, -6.222), 0.079, 0.066, "blueblack", 0.477 * s)
    p.bind("tag_xmags")
    p.side([(-3.978, -6.213), (-2.272, -6.213), (-2.515, -7.95), (-4.121, -7.951)], 1.091, "phosphor")
    for n in range(3):
        p.box((-3.202 - n * 0.041, 0, -6.75 - n * 0.379), (1.693, 1.139, 0.109), "oil", 0.033)
    p.box((-3.32, 0, -7.914), (1.782, 1.221, 0.362), "ebonite", 0.09)
    p.bind()


class Stocked(CompactGrip):
    def __init__(self):
        Compact.__init__(self)
        self.bore = 0.903
        self.tip = 6.426
        self.hands(
            (self.tip, 0, self.bore),
            (-2.312, -0.655, 0.998),
            (-2.293, 0, 0.463),
            "j_reload",
            (-5.752, 0, 2.111),
            (-1.046, 0, 2.254),
        )


def compact_nine(out):
    p = Stocked()
    compact_stock(p, -5.785)
    p.side(
        [
            (-5.914, 1.59),
            (-5.539, 1.981),
            (4.483, 1.973),
            (4.79, 1.543),
            (4.729, 0.017),
            (3.927, -0.237),
            (-4.933, -0.284),
            (-5.728, 0.073),
        ],
        1.827,
        "phosphor",
    )
    p.side(
        [
            (-5.632, 1.304),
            (4.641, 1.396),
            (4.824, 0.649),
            (4.674, -0.124),
            (3.844, -0.373),
            (1.923, -0.458),
            (-0.243, -0.389),
            (-4.875, -0.539),
            (-5.83, -0.239),
        ],
        1.716,
        "ebonite",
    )
    p.box((-0.353, 0, 1.572), (9.801, 1.891, 0.646), "blueblack", 0.143)
    # The rear charging ears stay below the two, separate sight lines.
    p.bind("j_reload")
    p.box((-5.921, 0, 1.767), (1.331, 1.339, 0.556), "ebonite", 0.107)
    p.box((-6.569, 0, 1.746), (0.076, 0.912, 0.238), "phosphor", 0.032)
    for i in range(-2, 3):
        p.box((-6.594, 0.161 * i, 1.746), (0.064, 0.051, 0.207), "oil", 0.014)
    for s in (-1, 1):
        p.box((-6.207, 0.837 * s, 1.697), (0.191, 0.591, 0.381), "ebonite", 0.059)
        for i in range(3):
            p.box((-6.289, 0.843 * s, 1.568 + i * 0.121), (0.064, 0.442, 0.049), "oil", 0.019)
    for s in (-1, 1):
        p.ribbon((-6.113, 1.719), (-5.78, 1.597), 0.421, 0.793, "ebonite", s * 0.824)
        for i in range(4):
            p.box((-6.073 + 0.121 * i, 1.218 * s, 1.676), (0.057, 0.048, 0.3), "slab", 0.011)
    p.bind()
    p.side(
        [
            (-3.651, 0.034),
            (-1.068, 0.064),
            (-1.17, -0.894),
            (-1.927, -4.549),
            (-4.084, -4.678),
            (-3.978, -3.791),
            (-3.242, -1.074),
            (-3.426, -0.513),
        ],
        1.531,
        "ebonite",
    )
    p.box((-3.03, 0, -4.438), (2.249, 1.706, 0.419), "phosphor", 0.074)
    compact_mag(p)
    for s in (-1, 1):
        p.side(
            [(-3.168, -1.18), (-1.476, -1.302), (-2.127, -4.125), (-3.867, -4.151)], 0.091, "butyl", 0.751 * s
        )
        for j in range(12):
            z = -1.569 - j * 0.207
            p.ribbon((-3.183 - 0.05 * j, z), (-1.811 - 0.041 * j, z + 0.051), 0.081, 0.058, "slab", 0.809 * s)
        for j in range(7):
            p.box((1.699 + j * 0.406, s * 0.943, 0.886), (0.207, 0.274, 0.945), "blueblack", 0.052)
        for x, z in ((-4.452, 0.57), (-3.625, 0.641), (-0.643, 0.488), (1.54, 0.473), (4.152, 0.375)):
            p.disc(x, 0.879 * s, z, 0.119, s, "oil")
        p.disc(-1.298, 0.946 * s, 0.282, 0.244, s, "parker")
        p.disc(-1.294, 1.021 * s, 0.294, 0.108, s, "groove")
        p.box((-1.081, 1.039 * s, 0.108), (0.439, 0.09, 0.16), "blacked", 0.033)
        p.disc(-1.534, 0.91 * s, 0.238, 0.052, s, "ruby")
    p.box((-2.487, -0.961, 1.041), (2.301, 0.081, 0.678), "black", 0.079)
    p.box((-2.51, -1.018, 1.062), (1.996, 0.034, 0.507), "ironoxide", 0.067)
    p.box((-2.677, -1.038, 1.153), (0.944, 0.024, 0.094), "oil", 0.014)
    p.rail(-4.113, 3.376, 2.126, "blueblack", 17)
    p.ribbon((-1.159, -1.977), (2.986, -1.589), 0.242, 0.761, "ebonite")
    p.ribbon((1.489, -0.113), (2.138, -1.622), 0.241, 0.62, "ebonite")
    p.ribbon((-0.492, -0.219), (-0.963, -0.904), 0.284, 0.344, "oil")
    p.ribbon((-0.956, -0.883), (-0.467, -1.42), 0.223, 0.313, "oil")
    p.forward(3.233, -0.077, "ebonite", "slab", -0.314, 3.416)
    p.box((4.184, 0, -0.213), (0.799, 1.449, 0.553), "ebonite", 0.117)
    p.shroud(4.566, 5.327, p.bore, 0.721, "blueblack", n=23)
    p.shroud(5.091, 5.462, p.bore, 0.576, "ironoxide", n=22)
    p.breech(5.323, p.tip, 0, p.bore, 0.433, 0.209, "blacked", 21)
    for i in range(2):
        p.shroud(5.412 + i * 0.513, 5.573 + i * 0.513, p.bore, 0.512, "oil", n=24)
    p.bind("tag_sight_on")
    p.notch(-4.697, 1.996, 2.669, 0.253)
    p.cap(3.903, 1.899, 2.561, 0.372)
    p.bind()
    p.quiet(p.tip, p.bore)
    p.reflex(-1.046, 2.129, 3.405)
    full_kit(p, -0.965, 2.122, (3.735, None, None))
    # The TMP view pose groups the hands closely. Use a longer span on
    # the carried weapon, so its support hand stays behind the muzzle.
    p.skin(out, "bw_mp932", 1.188, (-8.67, 0, -1.433), ratio=2)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--") + 1])
    full_size(target)
    compact_nine(target)
