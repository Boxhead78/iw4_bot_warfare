"""Short-barrel service rifles and the raised FAMAS sight bridge.

Match the existing IW4 hand tracks, including the moving magazine,
charging handle and the individually selectable sights and sensor.
"""

import sys
from pathlib import Path
from math import cos, sin, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arsenal_service_rifles  # noqa: E402,F401
from arsenal_bullpup_rifles import Service, FINISH  # noqa: E402
from arsenal_mounts import full_kit  # noqa: E402

FINISH.update(
    {
        "tufnol": ((0.039, 0.044, 0.043), 0.177, 0.517),
        "blanch": ((0.074, 0.081, 0.078), 0.328, 0.545),
        "sling": ((0.051, 0.049, 0.043), 0.274, 0.628),
        "bisque": ((0.184, 0.149, 0.09), 0.199, 0.487),
        "lemon": ((0.51, 0.478, 0.211), 0.18, 0.4),
        "moss": ((0.122, 0.13, 0.084), 0.146, 0.626),
        "khaki": ((0.161, 0.145, 0.084), 0.141, 0.674),
        "waffle": ((0.148, 0.104, 0.047), 0.238, 0.289),
        "waffle_edge": ((0.087, 0.058, 0.031), 0.249, 0.381),
    }
)


def wheel(p, x, y, z, s, r=0.173):
    p.tube((x, s * y, z), (x, s * (y + 0.17), z), r, "blacked", 18, bevel=0.021)
    for n in range(10):
        dx = cos(n * tau / 10) * r
        dz = sin(n * tau / 10) * r
        p.tube((x + dx, s * (y + 0.025), z + dz), (x + dx, s * (y + 0.142), z + dz), 0.019, "blanch", 7)
    p.disc(x, s * (y + 0.17), z, r * 0.43, s, "graphite")


def notch(p, x, z, s):
    p.tube((x - 0.066, s * 0.44, z), (x + 0.081, s * 0.44, z), 0.075, "black", 18)
    p.tube((x - 0.072, s * 0.44, z), (x - 0.063, s * 0.44, z), 0.052, "lemon", 18)


def bridge_sights(p):
    # A recessed rear disc between square ears and a taller, open front fork.
    rear, front, z = -1.613, 9.054, 5.7264
    p.bind("tag_sight_on")
    p.box((rear + 0.264, 0, 4.594), (1.691, 1.56, 0.326), "graphite", 0.097)
    p.box((rear - 0.017, 0, 4.83), (0.78, 1.528, 0.299), "blacked", 0.102)
    p.box((rear + 0.076, 0, 5.11), (0.592, 1.292, 0.399), "phosphate", 0.10)
    p.box((rear + 0.018, 0, 5.274), (0.387, 0.764, 0.334), "blacked", 0.068)
    p.ring(rear, z, 0.511, 0.346, 0.134, "graphite", 40)
    p.ring(rear - 0.157, z, 0.492, 0.371, 0.038, "blacked", 40)
    p.ring(rear - 0.198, z, 0.462, 0.421, 0.009, "blanch", 40)
    for s in (-1, 1):
        p.box((rear + 0.14, s * 0.731, 5.337), (1.218, 0.18, 1.149), "phosphate", 0.072)
        p.ribbon((rear - 0.224, 5.832), (rear + 0.524, 6.057), 0.224, 0.179, "graphite", 0.73 * s)
        p.tube((rear - 0.46, s * 0.732, 5.764), (rear - 0.422, s * 0.732, 5.764), 0.054, "mark", 12)
        wheel(p, rear + 0.19, 0.81, 4.913, s, 0.218)
        p.box((rear - 0.135, s * 0.491, 5.158), (0.282, 0.172, 0.31), "phosphate", 0.061)
        notch(p, rear - 0.232, 5.214, s)
    p.box((front, 0, 4.434), (1.401, 1.302, 0.569), "phosphate", 0.084)
    p.box((front, 0, 4.799), (0.896, 0.995, 0.417), "blacked", 0.103)
    for s in (-1, 1):
        p.tube((front, 0.376 * s, 4.761), (front, 0.521 * s, 5.674), 0.123, "graphite", 12, 0.096)
        p.tube((front, 0.52 * s, 5.621), (front, 0.681 * s, 5.996), 0.099, "graphite", 12, 0.08)
        p.disc(front, 0.676 * s, 4.489, 0.174, s, "blanch")
    p.tube((front, 0, 4.861), (front, 0, z), 0.101, "black", 16, 0.059)
    p.tube((front - 0.087, 0, z - 0.071), (front - 0.054, 0, z - 0.071), 0.048, "light", 14)
    p.bind()
    p.reflex(0.11, 4.455, 5.6437)
    full_kit(p, 0.361, 4.452, (6.017, 5.7746, 5.6904), (0.957, 0.743, 1.394))


def famas(out):
    p = Service(15.541, 1.474, carry=True)
    p.stock(-13.912, 2.737, -2.16, 2.203, "tufnol")
    p.side(
        [
            (-13.449, 2.63),
            (-9.207, 2.79),
            (-8.148, 2.46),
            (9.748, 2.327),
            (10.401, 1.956),
            (10.121, 0.436),
            (8.44, -0.056),
            (2.723, -0.16),
            (0.819, 0.291),
            (-0.302, 0.012),
            (-2.516, -0.581),
            (-4.467, -0.474),
            (-8.502, -0.257),
            (-10.002, -0.632),
            (-12.259, -1.877),
            (-13.614, -2.167),
        ],
        2.081,
        "tufnol",
    )
    # Broad cheek rest, squared left cover and the stepped rear of the receiver.
    p.box((-9.323, 0, 2.335), (8.148, 2.317, 1.015), "graphite", 0.318)
    p.box((-10.119, 0, 2.67), (6.861, 2.213, 0.593), "black", 0.228)
    p.box((-11.624, 0, 1.13), (3.86, 2.194, 2.309), "tufnol", 0.218)
    p.breech_cover(1.047, -6.221, "blacked", "brushed", ribs=3, offset=0.415)
    p.rear_well("graphite", "blacked", 4.431, 0.538, 0.143, 3)
    p.handle("tufnol", "graphite", 4.226, 0.203, stops=9)
    p.selector(-1.464, 0.868, 1.071)
    p.box((0.92, 0, 1.493), (9.897, 2.172, 1.819), "blanch", 0.173)
    for s in (-1, 1):
        p.box((-11.836, s * 1.102, 0.841), (1.477, 0.123, 1.013), "sling", 0.059)
        p.vent(-11.89, 0.872, 1.173, 0.787, 0.378, s, "graphite")
        p.disc(-9.249, 1.054 * s, 1.273, 0.193, s, "blacked")
        p.disc(-9.249, 1.128 * s, 1.273, 0.091, s, "black")
        p.ribbon((-11.768, -0.675), (-9.739, 0.15), 0.187, 0.106, "graphite", 1.046 * s)
        p.vent(-2.002, 1.531, 1.089, 2.064, 0.305, s, "oil")
        p.band(0.621, 1.118, 1.11, 4.129, s)
        for i in range(7):
            p.ribbon(
                (-3.355 + 0.437 * i, 0.717), (-3.215 + 0.437 * i, 1.212), 0.147, 0.086, "graphite", 1.096 * s
            )
    p.box((6.277, 0, 0.998), (7.633, 2.315, 2.379), "tufnol", 0.315)
    p.box((6.628, 0, 0.094), (6.713, 2.346, 0.878), "graphite", 0.231)
    for s in (-1, 1):
        for i in range(10):
            x = 3.176 + 0.621 * i
            p.vent(x, 1.587, 1.161, 0.387, 0.292, s, "phosphate")
            p.ribbon((x + 0.187, 0.937), (x - 0.068, -0.088), 0.204, 0.128, "blanch", 1.15 * s)
        p.box((7.795, s * 1.211, 1.004), (4.371, 0.173, 0.677), "blacked", 0.073)
        for i in range(11):
            p.box((5.971 + 0.366 * i, s * 1.322, 1.006), (0.203, 0.16, 0.743), "graphite", 0.036)
        for x in (-3.377, 2.712, 5.594, 9.68):
            p.disc(x, s * (1.171 if x > 2.9 else 1.091), 1.779, 0.12, s, "blacked")
    p.bind("j_bolt")
    p.box((3.246, 0, 2.373), (4.169, 1.062, 0.423), "brushed", 0.109)
    p.ribbon((3.157, 2.491), (2.863, 3.535), 0.363, 0.566, "blacked")
    p.box((3.046, 0, 3.472), (0.824, 0.929, 0.258), "graphite", 0.096)
    p.bind()

    # A long shallow bridge leaves the moving charging lever clear.
    p.side(
        [(-3.588, 2.139), (-2.908, 4.089), (-0.831, 4.089), (-0.172, 2.382), (-0.967, 1.976)], 1.893, "blacked"
    )
    p.side([(6.655, 2.142), (7.41, 4.065), (9.774, 4.066), (10.293, 2.082)], 1.789, "graphite")
    p.box((3.532, 0, 3.951), (12.147, 1.44, 0.303), "blacked", 0.087)
    p.track(-2.899, 9.739, 4.329, 30)
    for s in (-1, 1):
        p.disc(-2.437, 0.951 * s, 3.047, 0.209, s)
        p.disc(8.071, 0.914 * s, 3.148, 0.233, s)
        p.disc(8.071, 0.985 * s, 3.147, 0.117, s, "black")
        p.band(8.513, 2.656, 0.927, 2.336, s)
        for x in (-1.747, 6.328):
            p.disc(x, 0.761 * s, 3.948, 0.098, s)
        p.tube((7.989, 1.056 * s, 3.167), (3.341, 1.185 * s, 2.291), 0.109, "blacked", 14)
        p.tube((3.83, 1.177 * s, 2.371), (2.182, 1.232 * s, 2.087), 0.138, "graphite", 14)
        p.box((2.129, 1.245 * s, 2.11), (0.427, 0.297, 0.391), "carbon", 0.092)
    p.spigot(9.864, p.tip, p.bore)
    for i in range(6):
        x = 10.667 + i * 0.412
        p.shroud(x, x + 0.192, p.bore, 0.543, "blacked", n=23)
    p.shroud(13.461, 13.804, p.bore, 0.627, "brushed")
    bridge_sights(p)
    p.skin(out, "bw_famasauto", 0.93, (-9.953, 0, -1.728), ratio=4)


def pivot_grip(p):
    # Alternative rigid parts share a hinge on the gas block. Match the
    # low or raised support wrist from the two IW4 AUG hand sets.
    x, z = 7.382, 0.596
    p.socket("tag_foregrip", (x, 0, z))
    p.socket("tag_grip_folded", (x, 0, z))
    p.optional = p.optional | {"tag_foregrip", "tag_grip_folded"}
    p.visible = p.visible | {"tag_grip_folded"}
    p.box((x, 0, z + 0.213), (1.371, 1.387, 1.347), "graphite", 0.27)
    for s in (-1, 1):
        p.disc(x, 0.698 * s, z, 0.346, s, "blanch")
        p.disc(x, 0.738 * s, z, 0.208, s, "oil")
    for folded in (False, True):
        p.bind("tag_grip_folded" if folded else "tag_foregrip")

        def handle(t):
            return (x + t, 0, z - 0.056 * t) if folded else (x - 0.113 * t, 0, z - t)

        for t, v, r, w, col in (
            (0.216, 1.013, 0.48, 0.631, "graphite"),
            (0.845, 1.134, 0.693, 0.729, "moss"),
            (1.094, 3.713, 0.717, 0.648, "moss"),
            (3.683, 3.859, 0.648, 0.704, "moss"),
            (3.832, 4.068, 0.703, 0.595, "moss"),
            (4.036, 4.167, 0.554, 0.471, "phosphate"),
        ):
            p.tube(handle(t), handle(v), r, col, 21, w, 0.027)
        for j in range(9):
            at = 1.162 + 0.277 * j
            p.tube(handle(at), handle(at + 0.134), 0.744 - j * 0.007, "moss", 21, bevel=0.034)
        p.bind()


def translucent_feed(p):
    # Cast ribs span the translucent-looking magazine walls, with two
    # staggered rows visible through narrow amber windows.
    p.box((-7.9, 0, -0.413), (3.611, 1.793, 1.487), "moss", 0.163)
    p.box((-7.868, 0, -1.147), (3.895, 1.824, 0.333), "evergreen", 0.088)
    p.well(-7.878, -1.23, 3.202, "waffle", "waffle_edge", 0.19, 0.402, 4, 4.01)
    p.bind("tag_clip")
    for s in (-1, 1):
        for j in range(6):
            z = -1.482 - j * 0.594
            x = -7.862 + j * 0.084 + max(0, j - 2) * 0.049
            p.ribbon((x - 1.534, z - 0.044), (x + 1.566, z + 0.114), 0.087, 0.059, "waffle_edge", s * 0.614)
            if j < 5:
                for k in range(3):
                    a = x - 0.733 + 0.773 * k
                    p.ribbon(
                        (a - 0.178, z - 0.27), (a + 0.179, z - 0.247), 0.164, 0.036, "amber_glass", s * 0.578
                    )
                    p.ribbon((a - 0.16, z - 0.221), (a + 0.155, z - 0.207), 0.043, 0.056, "bisque", s * 0.586)
    p.bind()
    p.box((-5.926, 0, -0.81), (0.512, 1.287, 0.767), "graphite", 0.088)
    p.ribbon((-5.827, -0.948), (-5.372, -1.526), 0.284, 1.107, "evergreen")


def short_receiver_sights(p):
    # A low rear flip-up and circular front hood on the removable rail.
    x, h = -0.936, 4.504
    p.bind("tag_sight_on")
    p.box((x + 0.36, 0, 3.873), (1.817, 1.322, 0.386), "blacked", 0.123)
    p.box((x + 0.177, 0, 4.045), (0.603, 0.955, 0.371), "mica", 0.117)
    p.ring(x, h, 0.423, 0.298, 0.137, "graphite", 40)
    p.ring(x - 0.169, h, 0.403, 0.311, 0.043, "blacked", 40)
    for s in (-1, 1):
        p.box((x + 0.16, 0.56 * s, 4.147), (0.87, 0.211, 0.657), "blacked", 0.088)
        p.box((x - 0.093, 0.554 * s, 4.382), (0.445, 0.182, 0.641), "tufnol", 0.082)
        wheel(p, x + 0.198, 0.677, 3.986, s)
        p.tube((x - 0.319, 0.544 * s, 4.511), (x - 0.291, 0.544 * s, 4.511), 0.066, "light", 15)
    p.closed_post(7.461, h, 3.576, 0.523)
    p.bind()
    p.reflex(0.176, 3.702, 4.9895, tube=True)
    full_kit(p, 0.453, 3.711, (5.3395, 5.1083, 5.0666), (-0.591, 1.083, 1.296))


def aug(out):
    p = Service(16.682, 1.939)
    p.slots.update(
        tag_clip=(-7.901, 0, 0.176),
        tag_brass=(-7, 0, 1.878),
        j_reload=(4.846, 0, 1.943),
        tag_xmags=(-7.901, 0, -4.824),
        tag_sight_on=(-0.936, 0, 3.879),
        tag_red_dot=(0.18, 0, 3.779),
    )
    p.stock(-14.869, 2.832, -2.116, 2.146, "moss")
    p.side(
        [
            (-14.369, 2.789),
            (-10.835, 2.944),
            (-4.493, 2.786),
            (-3.478, 2.471),
            (3.287, 2.374),
            (4.586, 1.874),
            (5.791, 1.117),
            (6.094, 0.471),
            (5.109, -0.21),
            (3.258, -0.404),
            (0.368, 0.144),
            (-2.362, -0.047),
            (-3.578, 0.21),
            (-4.362, -0.271),
            (-5.613, -1.121),
            (-9.453, -0.996),
            (-11.417, -1.226),
            (-12.994, -2.034),
            (-14.333, -2.197),
        ],
        2.081,
        "moss",
    )
    p.box((-9.323, 0, 2.258), (10.642, 2.195, 1.518), "moss", 0.635)
    p.box((-9.814, 0, 1.038), (9.934, 2.151, 2.816), "moss", 0.389)
    p.breech_cover(1.054, -7.579, "evergreen", "blacked", offset=0.506, ribs=2)
    for s in (-1, 1):
        p.box((-13.437, 1.074 * s, 0.983), (1.14, 0.161, 0.622), "evergreen", 0.066)
        p.tube((-13.449, 1.116 * s, 0.968), (-13.449, 1.348 * s, 0.968), 0.229, "mica", 20)
        p.disc(-10.952, 1.076 * s, 0.155, 0.251, s, "evergreen")
        p.disc(-10.952, 1.108 * s, 0.155, 0.141, s, "graphite")
        p.disc(-4.646, 1.073 * s, 0.888, 0.282, s, "evergreen")
        p.disc(-4.646, 1.112 * s, 0.889, 0.163, s, "black")
        p.ribbon((-12.936, -1.028), (-10.117, -0.537), 0.146, 0.083, "moss", 1.046 * s)
        p.ribbon((-4.443, 1.727), (-2.629, 0.061), 0.233, 0.111, "evergreen", 1.031 * s)
    p.vent(-7.192, 2.023, 1.073, 3.011, 0.693, 1, "evergreen")
    p.box((-7.146, 1.164, 2.032), (2.81, 0.086, 0.588), "moss", 0.041)
    translucent_feed(p)
    p.handle("moss", "evergreen", 4.279, 0.174, bridge=True, stops=4)
    for s in (-1, 1):
        p.ribbon((1.315, -3.104), (2.789, -1.047), 0.316, 0.171, "evergreen", s * 0.479)
        p.ribbon((1.447, -2.971), (2.667, -1.259), 0.152, 0.18, "moss", s * 0.498)
        p.disc(-0.926, 1.044 * s, 0.518, 0.219, s, "evergreen")
        p.disc(-0.926, 1.088 * s, 0.518, 0.104, s, "black")
    p.ribbon((-2.384, -0.063), (-1.861, -0.523), 0.478, 1.515, "moss")
    p.box((3.541, 0, 0.679), (5.391, 1.908, 1.467), "evergreen", 0.417)
    p.box((2.385, 0, 2.111), (11.342, 1.927, 1.611), "blacked", 0.334)
    p.shroud(-1.175, 8.739, p.bore, 0.669, "graphite")
    p.side([(-2.993, 2.138), (-1.886, 3.559), (6.861, 3.537), (7.884, 2.382)], 1.443, "graphite")
    p.track(-1.943, 7.991, 3.607, 24)
    p.side_catch(4.846, 1.943)
    for s in (-1, 1):
        p.band(2.612, 2.617, 0.937, 8.094, s)
        for x in (-2.378, 5.677, 7.284):
            p.disc(x, s * 0.95, 2.177, 0.139, s, "mica")
    p.box((7.626, 0, 1.895), (2.017, 1.278, 1.358), "blacked", 0.176)
    pivot_grip(p)
    p.spigot(8.239, p.tip, p.bore)
    for x, w, r, finish in [
        (8.318, 0.683, 0.66, "graphite"),
        (8.863, 0.236, 0.713, "brushed"),
        (9.166, 0.297, 0.62, "graphite"),
        (14.527, 0.541, 0.568, "blacked"),
    ]:
        p.shroud(x, x + w, p.bore, r, finish)
    p.tube((7.344, -0.784, 1.52), (9.551, -0.784, 1.52), 0.364, "oil", 19)
    p.tube((9.433, -0.784, 1.52), (9.75, -0.784, 1.52), 0.382, "brushed", 19)
    p.disc(8.107, -1.071, 1.522, 0.154, -1, "mica")
    short_receiver_sights(p)
    p.skin(out, "bw_augrifle", 0.951, (-9.5, 0, -2.138), ratio=4)


def mini_sights(p):
    # Recessed flip sights rise out of the flat top when no glass is fitted.
    x, z = -3.456, 3.8759
    p.bind("tag_sight_on")
    p.box((x + 0.183, 0, 3.052), (1.49, 1.293, 0.367), "graphite", 0.084)
    p.ribbon((x + 0.337, 3.12), (x + 0.012, 3.566), 0.361, 0.893, "blacked")
    p.ring(x, z, 0.467, 0.326, 0.122, "graphite", 40)
    p.ring(x - 0.127, z, 0.432, 0.361, 0.031, "mica", 40)
    for s in (-1, 1):
        p.box((x + 0.149, s * 0.641, 3.319), (0.966, 0.118, 0.709), "phosphate", 0.052)
        p.ribbon((x + 0.097, 3.39), (x - 0.087, 3.966), 0.411, 0.145, "blacked", s * 0.641)
        p.tube((x - 0.269, s * 0.638, 3.874), (x - 0.216, s * 0.638, 3.874), 0.07, "lemon", 14)
        wheel(p, x + 0.366, 0.704, 3.16, s)
    front = 8.24
    p.box((front, 0, 3.061), (1.314, 1.378, 0.338), "carbon", 0.09)
    p.tube((front, 0, 3.074), (front, 0, z), 0.113, "blacked", 14, 0.059)
    p.tube((front - 0.087, 0, z - 0.071), (front - 0.047, 0, z - 0.071), 0.046, "light", 14)
    for s in (-1, 1):
        p.ribbon((front + 0.129, 3.174), (front, 4.173), 0.283, 0.174, "blacked", s * 0.569)
        p.disc(front, 0.701 * s, 3.089, 0.168, s, "brushed")
        p.box((front + 0.039, 0.513 * s, 4.11), (0.318, 0.291, 0.171), "graphite", 0.054)
    p.bind()
    p.reflex(-1.673, 2.978, 4.8213)
    full_kit(p, -1.3, 2.967, (4.5522, 4.2685, 4.2506), (-2.619, 0.882, 1.679))


def mtar(out):
    p = Service(11.925, 0.859)
    p.slots.update(tag_clip=(-9.754, 0, -0.04), tag_brass=(-10.248, 0, 1.015), j_reload=(5.916, 0.702, 1.762))
    p.stock(-15.084, 2.537, -2.262, 2.166, "graphite")
    p.side(
        [
            (-14.67, 2.447),
            (-8.881, 2.446),
            (-6.62, 2.254),
            (7.673, 2.337),
            (8.738, 1.97),
            (9.345, 1.089),
            (9.056, -0.389),
            (6.742, -1.038),
            (4.062, -0.881),
            (1.318, -0.019),
            (-0.437, 0.121),
            (-2.441, -0.376),
            (-4.366, -0.092),
            (-6.705, -0.821),
            (-8.107, -1.339),
            (-11.49, -1.284),
            (-13.406, -1.74),
            (-14.491, -2.108),
        ],
        2.096,
        "khaki",
    )
    p.box((-10.047, 0, 1.952), (9.427, 2.244, 1.507), "keel", 0.414)
    p.box((-7.403, 0, 2.222), (6.315, 2.18, 0.816), "graphite", 0.259)
    p.box((-11.221, 0, 0.443), (6.827, 2.145, 2.62), "khaki", 0.297)
    p.breech_cover(1.054, -10.193, "keel", "brushed", offset=-0.142, ribs=3)
    p.rear_well("khaki", "keel", 4.351, 0.649, 0.244, 3)
    p.handle("keel", "graphite", 4.23, 0.149, bridge=True, stops=7)
    p.selector(-1.773, 0.743, 1.039)
    # The cutout below the receiver is open between the guard and feed.
    for s in (-1, 1):
        p.vent(-13.392, 0.118, 1.077, 0.759, 0.446, s, "keel")
        p.disc(-12.768, s * 1.092, 1.416, 0.188, s, "blacked")
        p.vent(-5.6, 1.224, 1.051, 2.676, 0.808, s, "graphite")
        p.box((-5.488, 1.153 * s, 1.221), (2.107, 0.11, 0.448), "keel", 0.05)
        p.box((-6.499, 1.203 * s, 1.218), (0.441, 0.137, 0.663), "tufnol", 0.056)
        p.ribbon((-7.746, -0.421), (-3.157, 0.316), 0.206, 0.134, "keel", s * 1.057)
        for t in range(5):
            p.ribbon(
                (-8.201 + t * 0.409, 1.412), (-7.899 + t * 0.409, 2.145), 0.141, 0.088, "blanch", s * 1.089
            )
        for x, z in ((-7.686, 0.68), (-4.469, 0.379), (-2.872, 1.759), (-1.191, 1.721), (1.673, 0.668)):
            p.disc(x, s * 1.064, z, 0.124, s, "graphite")
        p.band(-0.647, 1.376, 1.051, 2.788, s)
        p.vent(0.854, 0.531, 1.058, 0.726, 0.376, s, "keel")
        p.box((0.839, 1.153 * s, 0.538), (0.382, 0.073, 0.262), "blacked", 0.032)
    p.track(-4.079, 8.902, 2.867, 30)
    p.box((2.32, 0, 2.33), (13.422, 1.587, 0.474), "keel", 0.127)
    p.box((5.64, 0, 0.469), (6.935, 2.298, 2.554), "graphite", 0.333)
    p.box((6.206, 0, 1.59), (5.986, 1.976, 1.236), "khaki", 0.229)
    p.side_catch(5.916, 1.762)
    for s in (-1, 1):
        p.box((6.041, s * 1.179, 0.629), (5.966, 0.323, 1.028), "keel", 0.142)
        for i in range(14):
            x = 3.482 + 0.389 * i
            p.box((x, 1.362 * s, 0.651), (0.191, 0.17, 1.11), "phosphate", 0.052)
        for i in range(5):
            p.vent(5.744 + 0.637 * i, -0.302, 1.136, 0.393, 0.181, s, "keel")
        p.disc(8.574, s * 0.98, 1.721, 0.201, s, "blacked")
    p.box((6.135, 0, -0.746), (6.161, 1.416, 0.49), "carbon", 0.136)
    for i in range(14):
        p.box((3.487 + 0.406 * i, 0, -1.029), (0.241, 1.61, 0.269), "blacked", 0.034)
    # Short support grip tracks the forward support hand.
    p.box((4.083, 0, -1.224), (2.13, 1.76, 0.574), "graphite", 0.159)
    p.tube((4.246, 0, -1.281), (4.057, 0, -3.729), 0.746, "tufnol", 23, 0.577)
    p.tube((4.063, 0, -3.691), (4.017, 0, -3.985), 0.676, "graphite", 23, 0.624, 0.056)
    for j in range(7):
        a, b = 1.617 + 0.292 * j, 1.718 + 0.292 * j
        p.tube(
            (4.221 - 0.021 * j, 0, -a),
            (4.213 - 0.021 * j, 0, -b),
            0.761 - 0.019 * j,
            "graphite",
            24,
            bevel=0.021,
        )
    p.spigot(8.912, p.tip, p.bore)
    p.shroud(9.196, 9.662, p.bore, 0.704, "blacked")
    p.shroud(9.802, 10.209, p.bore, 0.607, "brushed")
    mini_sights(p)
    p.skin(out, "bw_tavorcqb", 0.97, (-7.448, 0, -1.913), ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--") + 1])
    famas(target)
    aug(target)
    mtar(target)
