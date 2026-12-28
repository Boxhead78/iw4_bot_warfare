"""Original compact rigs for the full Uzi and the telescoping Vector K10."""

import sys
from pathlib import Path
from math import cos, sin, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arsenal_service_rifles  # noqa: E402,F401
from arsenal_folded import Compact, CompactGrip, FINISH  # noqa: E402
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


class Sliding(CompactGrip):
    """Match the two supplied hand clips, including bolt and feed travel."""

    def __init__(self):
        Compact.__init__(self)
        self.tip = 14.826
        self.bore = -0.461
        self.hands(
            (self.tip, 0, self.bore),
            (6.416, 0, 0.104),
            (6.9, 0.193, -0.56),
            "j_reload",
            (8.444, 0.423, 0.162),
            (3.314, 0, 1.402),
        )


def offset_stock(p):
    # Twin rails slide into a bridge above the rear of the pistol grip.
    p.box((-4.198, 0, 0.032), (1.428, 2.035, 1.938), "polymer", 0.238)
    p.tube((-4.198, 0, 0.315), (-12.697, 0, 0.315), 0.619, "blueblack", 24, bevel=0.073)
    p.tube((-4.824, 0, 0.315), (-5.628, 0, 0.315), 0.833, "ironoxide", 24, bevel=0.053)
    for k in range(5):
        a = -4.828 - k * 0.124
        p.tube((a, 0, 0.315), (a - 0.056, 0, 0.315), 0.855, "blacked", 26)
    p.tube((-6.96, 0, 0.315), (-12.973, 0, 0.315), 0.82, "polymer", 24, bevel=0.083)
    p.box((-10.602, 0, 0.24), (5.586, 1.642, 1.262), "polymer", 0.211)
    p.box((-10.334, 0, 0.926), (4.886, 1.398, 0.407), "butyl", 0.15)
    p.side(
        [(-13.181, 0.65), (-12.521, 0.794), (-10.973, -0.84), (-12.741, -3.285), (-13.391, -3.14)],
        1.445,
        "phosphor",
    )
    p.ribbon((-13.323, 1.016), (-13.798, -3.343), 0.647, 1.588, "butyl")
    p.ribbon((-12.7, -2.712), (-8.1, -0.331), 0.545, 1.221, "polymer")
    p.box((-8.374, 0, -0.583), (2.934, 1.53, 0.516), "ebonite", 0.136)
    for side in (-1, 1):
        p.box((-8.346, 0.757 * side, -0.211), (7.412, 0.247, 0.397), "ironoxide", 0.067)
        for k in range(5):
            p.box((-5.144 - 0.544 * k, 0.881 * side, -0.234), (0.247, 0.021, 0.141), "blacked", 0.019)
        p.disc(-12.529, 0.727 * side, -1.62, 0.26, side, "parker")
        p.disc(-4.371, 0.971 * side, 0.29, 0.357, side, "parker")
        p.disc(-4.371, 1.01 * side, 0.29, 0.233, side, "oil")
    for k in range(12):
        p.box((-13.588 - k * 0.038, 0, 0.703 - k * 0.32), (0.193, 1.505, 0.139), "frame", 0.033)


def k_feed(p):
    p.bind("tag_clip")
    # Magazine sits forward of the long recoil channel and is pulled free
    # by the left hand. Keep the exposed cartridge visible on the return.
    for side in (-1, 1):
        p.side(
            [(5.984, 0.042), (7.793, 0.042), (7.044, -7.415), (5.344, -7.33)], 0.761, "blueblack", 0.301 * side
        )
        p.ribbon((5.95, -3.2), (5.627, -7.401), 0.123, 0.067, "oil", 0.681 * side)
        for j in range(4):
            p.disc(6.576 - 0.042 * j, 0.655 * side, -5.616 - j * 0.443, 0.078, side, "blacked")
    p.box((6.182, 0, -7.381), (2.05, 1.564, 0.406), "phosphor", 0.081)
    p.box((6.166, 0, -7.61), (2.179, 1.588, 0.171), "butyl", 0.065)
    p.tube((6.099, 0, 0.092), (7.344, 0, 0.092), 0.228, "brass", 16)
    p.tube((7.302, 0, 0.092), (7.741, 0, 0.092), 0.23, "kiln", 16, 0.103, 0.059)
    p.bind("tag_xmags")
    p.side([(5.285, -7.527), (7.038, -7.56), (6.774, -9.87), (5.035, -9.795)], 1.43, "blueblack")
    p.box((5.89, 0, -9.874), (2.028, 1.537, 0.424), "butyl", 0.064)
    for s in (-1, 1):
        for j in range(4):
            p.ribbon((5.32, -8.032 - j * 0.331), (6.694, -8.04 - j * 0.331), 0.074, 0.042, "groove", 0.709 * s)
    p.bind()


def k_receiver(p):
    p.side(
        [
            (-4.431, 0.62),
            (-3.747, 1.063),
            (10.857, 1.062),
            (11.651, 0.544),
            (11.482, -1.546),
            (8.431, -1.644),
            (8.116, -5.684),
            (4.356, -5.771),
            (2.261, -4.289),
            (1.651, -1.131),
            (-3.631, -0.733),
        ],
        1.879,
        "polymer",
    )
    p.side(
        [
            (-3.589, -0.63),
            (-1.128, -0.515),
            (-1.324, -1.604),
            (-2.414, -4.547),
            (-4.286, -4.478),
            (-4.414, -4.135),
            (-3.497, -1.21),
        ],
        1.43,
        "butyl",
    )
    p.box((-3.409, 0, -4.471), (2.066, 1.508, 0.383), "polymer", 0.066)
    p.ribbon((-2.326, -2.323), (2.215, -2.217), 0.223, 0.696, "polymer")
    p.ribbon((-1.533, -0.532), (-1.213, -1.422), 0.316, 0.408, "ironoxide")
    p.ribbon((-0.463, -0.581), (-0.797, -1.661), 0.271, 0.353, "blueblack")
    p.ribbon((-0.829, -1.637), (-0.435, -1.768), 0.193, 0.355, "blueblack")
    p.side(
        [(2.846, -0.943), (6.334, -1.057), (5.642, -5.806), (3.972, -5.554), (2.454, -4.262)], 1.987, "frame"
    )
    p.box((4.713, 0, -5.645), (2.592, 2.079, 0.424), "butyl", 0.078)
    p.box((6.773, 0, -5.631), (2.796, 2.033, 0.456), "ebonite", 0.097)
    p.side(
        [(-3.917, 0.467), (10.813, 0.488), (11.03, -0.179), (9.469, -0.459), (-3.846, -0.381)],
        2.049,
        "phosphor",
    )
    p.box((3.934, 0, 0.83), (14.827, 1.825, 0.492), "ironoxide", 0.067)
    p.rail(-3.614, 11.548, 1.384, "phosphor", 34)
    for s in (-1, 1):
        p.side(
            [(-3.234, -1.498), (-1.776, -1.43), (-2.634, -4.148), (-4.032, -4.16)], 0.117, "ebonite", 0.717 * s
        )
        for k in range(12):
            xx = -2.711 - k * 0.074
            zz = -1.569 - k * 0.221
            p.ribbon((xx - 0.523, zz), (xx + 0.633, zz + 0.081), 0.072, 0.053, "frame", s * 0.779)
        p.side(
            [(2.523, -0.629), (5.688, -0.641), (5.527, -5.29), (4.208, -5.027), (2.621, -3.993)],
            0.131,
            "phosphor",
            0.983 * s,
        )
        p.box((4.507, s * 1.044, -2.379), (1.561, 0.079, 2.19), "oil", 0.039)
        for i in range(3):
            p.ribbon(
                (3.913, -1.471 - i * 0.551), (5.026, -1.819 - i * 0.551), 0.219, 0.059, "parker", 1.096 * s
            )
        for x, z in [
            (-3.65, 0.083),
            (-1.767, 0.126),
            (0.351, -0.089),
            (2.784, -0.024),
            (4.217, -4.613),
            (5.338, -0.06),
            (8.846, -0.011),
        ]:
            p.disc(x, 0.988 * s, z, 0.198, s, "ironoxide")
            p.disc(x, 1.023 * s, z, 0.123, s, "oil")
        p.disc(0.642, 1.001 * s, -0.073, 0.28, s, "ironoxide")
        p.ribbon((0.672, -0.06), (-0.581, 0.043), 0.207, 0.11, "blacked", s * 1.063)
        for i in range(4):
            p.box((-0.36 + i * 0.125, 1.122 * s, 0.006), (0.054, 0.034, 0.182), "parker", 0.01)
        p.disc(0.438, 0.941 * s, -0.483, 0.075, s, "ruby")
        p.box((6.946, 0.91 * s, -3.416), (2.043, 0.136, 3.456), "phosphor", 0.087)
        for i in range(6):
            p.ribbon((6.299, -2.527 - i * 0.486), (7.711, -2.405 - i * 0.486), 0.118, 0.074, "frame", 0.99 * s)
    # Action insert, pivoting selector and ambidextrous magazine catch.
    p.box((6.186, -1.035, -0.086), (2.652, 0.106, 0.783), "blacked", 0.038)
    p.box((6.3, -1.076, -0.073), (2.367, 0.078, 0.561), "parker", 0.031)
    p.box((6.995, -1.108, 0.057), (0.711, 0.066, 0.192), "blacked", 0.021)
    p.box((6.256, 1.027, -0.316), (2.863, 0.113, 0.72), "ebonite", 0.042)
    p.bind("j_reload")
    p.box((7.751, 1.117, 0.012), (1.916, 0.194, 0.489), "oil", 0.073)
    p.tube((7.225, 1.086, 0.072), (7.225, 1.489, 0.072), 0.216, "ironoxide", 16)
    p.ribbon((7.189, -0.011), (8.027, 0.276), 0.527, 0.323, "polymer", 1.446)
    for k in range(5):
        p.box((7.31 + 0.138 * k, 1.611, 0.03 + 0.042 * k), (0.052, 0.073, 0.292), "parker", 0.016)
    p.bind()
    for side in (-1, 1):
        p.disc(8.05, 0.927 * side, -1.512, 0.264, side, "blueblack")
        p.box((10.017, side * 1.07, -0.488), (2.377, 0.497, 0.984), "frame", 0.099)
        for i in range(6):
            p.box((9.103 + i * 0.37, side * 1.317, -0.488), (0.233, 0.265, 1.058), "phosphor", 0.051)
    p.box((9.941, 0, -1.58), (2.813, 1.644, 0.58), "polymer", 0.127)
    for i in range(6):
        p.box((9.113 + i * 0.391, 0, -1.861), (0.274, 1.44, 0.27), "rubber", 0.043)
    p.shroud(11.191, 12.888, p.bore, 0.745, "ebonite", n=23)
    p.shroud(12.137, 13.114, p.bore, 0.619, "parker", n=19)
    p.breech(12.886, p.tip, 0, p.bore, 0.534, 0.223, "blueblack", 20)
    for k in range(4):
        p.shroud(12.118 + 0.137 * k, 12.192 + 0.137 * k, p.bore, 0.686, "blacked", n=21)
        p.breech(13.266 + 0.417 * k, 13.396 + 0.417 * k, 0, p.bore, 0.564, 0.292, "parker", 20)
    p.quiet(p.tip, p.bore)


def k_sights(p):
    p.bind("tag_sight_on")
    # Wide, squared folding rear aperture with a low hinged sight block.
    x, z = -0.507, 2.8531
    p.box((x + 0.036, 0, 1.547), (1.765, 1.644, 0.428), "phosphor", 0.072)
    p.box((x - 0.071, 0, 1.873), (0.949, 1.423, 0.461), "polymer", 0.071)
    p.box((x + 0.02, 0, 2.169), (0.793, 0.839, 0.384), "blueblack", 0.081)
    p.ring(x, z, 0.617, 0.402, 0.182, "ebonite", 36)
    p.ring(x - 0.172, z, 0.571, 0.403, 0.053, "ironoxide", 42)
    p.ring(x - 0.228, z, 0.526, 0.42, 0.046, "blacked", 40)
    for s in (-1, 1):
        p.ribbon((x + 0.183, 1.687), (x + 0.213, 2.999), 0.732, 0.296, "polymer", s * 0.677)
        p.ribbon((x + 0.022, 2.672), (x + 0.313, 3.257), 0.358, 0.237, "ebonite", s * 0.673)
        p.disc(x, 0.772 * s, 1.652, 0.23, s, "parker")
        p.tube(
            (x + 0.201, 0.713 * s, 2.714), (x + 0.201, 1.045 * s, 2.714), 0.306, "blueblack", 19, bevel=0.049
        )
        p.disc(x + 0.2, 1.027 * s, 2.715, 0.196, s, "oil")
        p.box((x - 0.196, s * 0.673, 2.758), (0.044, 0.109, 0.089), "mark", 0.02)
    p.box((10.46, 0, 1.612), (1.704, 1.62, 0.559), "phosphor", 0.117)
    p.box((10.466, 0, 2.069), (0.616, 0.701, 0.497), "ironoxide", 0.067)
    p.tube((10.418, 0, 2.249), (10.418, 0, z), 0.114, "oil", 14, 0.052)
    p.box((10.354, 0, z - 0.129), (0.051, 0.105, 0.15), "mark", 0.023)
    for side in (-1, 1):
        p.ribbon((10.446, 1.851), (10.413, 2.547), 0.534, 0.219, "polymer", side * 0.41)
        p.ribbon((10.423, 2.498), (10.762, 3.341), 0.387, 0.19, "blueblack", side * 0.436)
        p.disc(10.251, 0.781 * side, 1.647, 0.163, side, "parker")
    p.bind()
    p.reflex(3.21, 1.396, 2.54)
    full_kit(p, 3.396, 1.382, (2.9447, 2.6871, 2.6196))


def vector(out):
    p = Sliding()
    offset_stock(p)
    k_feed(p)
    k_receiver(p)
    k_sights(p)
    p.skin(out, "bw_vectorfast", 0.924, (-9.312, 0, -1.64), ratio=4)


def underfold(p):
    # The full-size stock unfolds from the buttplate in two long pressed
    # steel sections. Show both hinges and the open triangular braces.
    for s in (-1, 1):
        p.side(
            [
                (-7.197, 0.48),
                (-7.839, 0.609),
                (-11.907, -0.348),
                (-12.133, -0.686),
                (-11.92, -0.944),
                (-7.511, -0.347),
            ],
            0.151,
            "stamped",
            s * 0.594,
        )
        p.ribbon((-7.642, 0.176), (-11.617, -0.521), 0.196, 0.061, "oil", 0.685 * s)
        p.ribbon((-11.841, -0.629), (-15.437, 0.963), 0.663, 0.209, "phosphor", 0.427 * s)
        p.ribbon((-11.832, -0.629), (-15.783, -2.047), 0.338, 0.186, "phosphor", 0.418 * s)
        p.ribbon((-15.494, 1.124), (-15.802, -2.496), 0.228, 0.255, "blueblack", 0.412 * s)
        p.disc(-7.491, 0.634 * s, 0.177, 0.418, s, "ironoxide")
        p.disc(-7.491, 0.668 * s, 0.177, 0.265, s, "oil")
        p.disc(-11.824, 0.587 * s, -0.62, 0.378, s, "parker")
        p.disc(-11.824, 0.625 * s, -0.62, 0.217, s, "ebonite")
    p.tube((-7.491, -0.732, 0.177), (-7.491, 0.732, 0.177), 0.165, "parker", 17, bevel=0.043)
    p.tube((-11.855, -0.673, -0.62), (-11.855, 0.673, -0.62), 0.207, "blueblack", 18, bevel=0.053)
    p.ribbon((-15.648, 1.338), (-16.12, -2.878), 0.343, 1.392, "stamped")
    p.ribbon((-15.793, 1.436), (-16.266, -3.009), 0.187, 1.48, "butyl")
    for k in range(13):
        p.box((-15.881 - k * 0.036, 0, 1.164 - k * 0.325), (0.11, 1.405, 0.077), "phosphor", 0.017)
    p.box((-7.134, 0, 0.369), (1.296, 1.405, 1.42), "blueblack", 0.151)


def open_bolt(out):
    p = CompactGrip(10.084, 1.224, -1.453, 0.405)
    p.slots.update(tag_brass=(-1.453, -0.765, 1.789), tag_clip=(-1.564, 0.015, 1.055), j_bolt=(0.405, 0, 2.548))
    underfold(p)
    p.box((-1.179, 0, 1.084), (12.439, 1.929, 2.167), "stamped", 0.111)
    p.box((-1.125, 0, 2.209), (12.166, 1.978, 0.271), "phosphor", 0.074)
    p.box((-1.411, 0, 2.326), (9.831, 1.727, 0.168), "blueblack", 0.056)
    p.box((-6.96, 0, 1.264), (0.785, 2.072, 2.404), "phosphor", 0.114)
    p.box((-7.331, 0, 1.343), (0.286, 1.857, 1.793), "oxide", 0.067)
    p.box((-7.463, 0, 1.275), (0.085, 1.307, 0.935), "blueblack", 0.032)
    for k in range(4):
        p.box((-7.519, 0, 1.067 + k * 0.142), (0.068, 0.764, 0.074), "oil", 0.017)
    for s in (-1, 1):
        p.back_pin(-7.485, 0.554 * s, 1.311, 0.121)
        p.box((-1.508, 0.983 * s, 2.024), (10.711, 0.118, 0.15), "blueblack", 0.034)
        p.ribbon((-6.541, 1.162), (-2.282, 1.148), 0.322, 0.091, "oil", 0.942 * s)
        p.ribbon((-6.548, 1.153), (-2.294, 1.144), 0.181, 0.097, "parker", 0.967 * s)
        p.ribbon((-2.546, 0.355), (1.013, 0.355), 0.194, 0.093, "parker", 0.953 * s)
        for x, z in [(-6.977, 0.69), (-5.84, 1.796), (-3.286, 0.429), (0.619, 0.71), (3.916, 1.597)]:
            p.disc(x, 0.943 * s, z, 0.165, s, "oxide")
        p.box((-2.146, 0.619 * s, 2.374), (6.298, 0.122, 0.119), "stamped", 0.031)
    p.box((-1.742, 0, 2.417), (5.449, 0.583, 0.11), "blacked", 0.047)
    p.bind("j_bolt")
    p.box((0.383, 0, 2.564), (1.083, 0.69, 0.349), "blueblack", 0.057)
    p.tube((0.402, -0.891, 2.673), (0.402, 0.891, 2.673), 0.231, "ebonite", 22, bevel=0.066)
    for s in (-1, 1):
        p.tube((0.402, 0.705 * s, 2.673), (0.402, 0.957 * s, 2.673), 0.344, "phosphor", 19, bevel=0.051)
        for j in range(3):
            p.box((0.161, 0.812 * s, 2.553 + j * 0.119), (0.147, 0.227, 0.052), "stamped", 0.016)
    p.box((-0.06, -0.973, 1.568), (2.575, 0.136, 0.735), "oil", 0.052)
    p.box((-0.037, -1.037, 1.652), (2.373, 0.088, 0.495), "parker", 0.037)
    p.bind()
    # Fore-end with two bakelite halves, barrel nut and rectangular
    # wrap-around trigger guard. The selector rides over the grip root.
    p.box((3.162, 0, 0.574), (4.598, 2.411, 1.591), "ebonite", 0.204)
    p.box((3.145, 0, -0.224), (4.417, 1.712, 0.361), "butyl", 0.095)
    for s in (-1, 1):
        p.box((3.144, 1.181 * s, 0.577), (4.186, 0.127, 1.36), "butyl", 0.064)
        for k in range(9):
            p.ribbon((1.614 + k * 0.384, 0.107), (1.593 + k * 0.384, 1.065), 0.155, 0.109, "frame", 1.269 * s)
        for x in (1.328, 4.963):
            p.disc(x, 1.224 * s, 0.533, 0.137, s, "ironoxide")
    p.hold(-0.088, "ebonite", "butyl", "groove", 4.58)
    p.magazine(6.43, -0.088, "stamped", "phosphor", 2.581, 2)
    for s in (-1, 1):
        p.box((-1.056, 0.745 * s, -0.418), (1.284, 0.125, 0.297), "blueblack", 0.039)
        p.box((-1.214, 0.817 * s, -0.447), (0.553, 0.128, 0.362), "parker", 0.047)
        for k in range(4):
            p.box((-1.41 + 0.124 * k, 0.879 * s, -0.446), (0.046, 0.037, 0.293), "oil", 0.016)
    p.shroud(4.858, 6.543, p.bore, 0.837, "blueblack", n=23)
    p.shroud(5.137, 6.073, p.bore, 0.931, "ironoxide", n=26)
    for k in range(24):
        t = tau * k / 24
        p.tube(
            (5.189, 0.928 * cos(t), 1.224 + 0.928 * sin(t)),
            (6.042, 0.928 * cos(t), 1.224 + 0.928 * sin(t)),
            0.089,
            "blueblack",
            9,
            bevel=0.02,
        )
    p.breech(6.337, p.tip, 0, p.bore, 0.437, 0.187, "ironoxide", 21)
    p.breech(9.808, p.tip + 0.036, 0, p.bore, 0.467, 0.218, "blueblack", 21)
    p.sights(-5.951, 4.232, 2.398, 2.232, 0.101, "sheet")
    p.skin(out, "bw_fulluzi", 1.017, (-10.854, 0, -2.046), ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--") + 1])
    vector(target)
    open_bolt(target)
