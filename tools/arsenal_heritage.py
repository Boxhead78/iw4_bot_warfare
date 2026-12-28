"""Original service rifles with a common action and three different sight lines."""

import sys
from math import cos, sin, tau
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_actions import Action
from arsenal_marksmanship import Marksman
from arsenal_mounts import full_kit
from arsenal_service_rifles import FINISH

FINISH.update(
    {
        # The bullpup and sniper builders define different graphite finishes.
        # Pin the cold blued finish here regardless of module import order.
        "graphite": ((0.029, 0.032, 0.036), 0.314, 0.492),
        "linseed": ((0.124, 0.051, 0.022), 0.13, 0.57),
        "heartwood": ((0.081, 0.027, 0.012), 0.131, 0.61),
        "early": ((0.09, 0.052, 0.035), 0.172, 0.598),
        "drab": ((0.111, 0.123, 0.077), 0.236, 0.58),
        "chalk": ((0.253, 0.226, 0.156), 0.137, 0.65),
        "aged": ((0.063, 0.064, 0.059), 0.472, 0.473),
        "smith": ((0.039, 0.04, 0.036), 0.316, 0.483),
    }
)


class ServiceAction(Marksman):
    """The stock and forearm meet below the moving bolt and operating rod."""

    def __init__(self, kind):
        self.kind = kind
        if kind == "m14classic":
            # Use the long magazine and the two-magazine exchange.
            Action.__init__(self)
            self.axis, self.aim, self.feed = 1.144, 2.81193, 6.485
            self.shell, self.inset, self.tip = "linseed", "aged", 32.117
            self.hands(
                (self.tip, 0, self.axis),
                (6.561, -0.49, 1.389),
                (self.feed, 0, -0.11),
                "j_bolt",
                (9.322, 0, 1.152),
                (4.641, 0, 2.185),
            )
        else:
            super().__init__("m14ebr", 37.209 if kind == "m21classic" else 34.416, "linseed", "aged")
        self.feed_track = "j_bolt" if kind == "m14classic" else "j_reload"

    def walnut(self):
        x, h = self.feed, self.axis
        # Thin wrist, high comb and the characteristic concave heel.
        self.stock(
            [
                (x + i, w, h + u, h + d)
                for i, w, u, d in (
                    (-19.089, 0.789, -0.631, -5.593),
                    (-18.637, 0.879, -0.548, -5.659),
                    (-15.251, 0.852, -0.52, -4.819),
                    (-12.436, 0.786, -0.446, -3.93),
                    (-10.243, 0.728, -0.398, -3.617),
                    (-9.633, 0.661, -0.487, -3.541),
                    (-9.115, 0.621, -0.878, -3.41),
                    (-8.668, 0.595, -1.212, -3.117),
                    (-8.164, 0.588, -1.354, -2.671),
                    (-7.396, 0.587, -1.223, -2.236),
                    (-6.77, 0.632, -1.009, -1.965),
                    (-5.912, 0.756, -0.576, -1.805),
                    (-5.237, 0.858, -0.224, -1.734),
                    (-4.83, 0.87, -0.08, -1.694),
                    (-3.421, 0.943, -0.021, -1.827),
                    (-1.54, 0.927, 0.037, -1.957),
                    (1.817, 0.969, 0.066, -1.948),
                    (3.80, 0.979, 0.081, -1.709),
                    (7.313, 0.971, 0.037, -1.467),
                    (12.611, 0.917, 0.029, -1.384),
                    (15.338, 0.856, 0.023, -1.304),
                    (15.618, 0.771, -0.013, -1.217),
                )
            ],
            "linseed",
        )
        self.box((x - 19.147, 0, h - 3.142), (0.518, 1.722, 5.069), "smith", 0.198)
        self.box((x - 19.416, 0, h - 3.163), (0.237, 1.759, 5.072), "aged", 0.109)
        for i in range(13):
            self.box((x - 19.537, 0, h - 1.024 - 0.353 * i), (0.106, 1.527, 0.113), "smith", 0.042)
        self.swivel(x - 17.333, h - 5.184)
        for s in (-1, 1):
            # Flush butt trap and a smooth curved join at the sling lug.
            self.disc(x - 18.752, s * 0.881, h - 1.194, 0.126, s, "aged")
            self.disc(x - 18.721, s * 0.869, h - 5.157, 0.112, s, "aged")
            self.ribbon((x - 6.57, h - 1.183), (x - 4.348, h - 0.115), 0.274, 0.093, "heartwood", s * 0.682)
            self.disc(x + 0.891, s * 0.962, h - 1.438, 0.161, s, "brunette")
            self.disc(x + 0.891, s * 0.977, h - 1.438, 0.088, s, "blasted")
            for j in range(2):
                self.disc(x + 3.683 + j * 0.468, s * 0.961, h - 0.873, 0.082, s, "smith")
        # A separate heat shield, not part of the receiver casting.
        self.shroud(x + 3.522, x + 15.791, h + 0.071, 0.911, "early", 0.779, 32)
        self.shroud(x + 3.468, x + 4.141, h + 0.059, 0.926, "smith", 0.931)
        self.shroud(x + 15.316, x + 15.898, h, 0.826, "aged", 0.831)
        self.box((x + 15.546, 0, h - 0.713), (0.622, 1.773, 1.297), "aged", 0.151)
        self.swivel(x + 14.768, h - 1.184)
        for s in (-1, 1):
            for i in range(9):
                k = x + 4.617 + 0.893 * i
                self.box((k, s * (0.785 - 0.011 * i), h + 0.395), (0.589, 0.079, 0.218), "deep", 0.035)
                self.box((k, s * (0.769 - 0.011 * i), h + 0.508), (0.562, 0.071, 0.047), "aged", 0.02)
            self.disc(x + 15.585, 0.891 * s, h - 0.715, 0.142, s)
        if self.kind == "m21classic":
            self.stock(
                [
                    (x - 18.852, 0.923, h - 0.167, h - 3.596),
                    (x - 18.265, 0.977, h + 0.357, h - 3.39),
                    (x - 12.941, 0.941, h + 0.414, h - 2.807),
                    (x - 11.553, 0.874, h + 0.211, h - 2.443),
                    (x - 11.216, 0.779, h - 0.268, h - 2.141),
                ],
                "brunette",
            )
            for d in (-17.716, -12.82):
                self.box((x + d, 0, h - 1.427), (0.69, 2.022, 3.8), "early", 0.123)
                self.disc(x + d, 1.024, h - 2.333, 0.145, 1, "blued")
                self.disc(x + d, -1.024, h - 2.333, 0.145, -1, "blued")

    def receiver(self):
        x, h = self.feed, self.axis
        self.box((x - 0.622, 0, h - 0.136), (9.842, 1.596, 1.156), "aged", 0.249)
        self.shroud(x - 5.138, x - 2.214, h + 0.193, 0.713, "aged", 0.796, 28)
        self.shroud(x + 1.754, x + 4.189, h + 0.153, 0.748, "aged", 0.819, 28)
        self.box((x - 0.203, 0, h + 0.421), (4.746, 1.223, 0.313), "black", 0.084)
        self.box((x - 0.662, 0.761, h + 0.489), (6.699, 0.213, 0.477), "smith", 0.088)
        self.box((x - 0.34, -0.846, h + 0.133), (7.473, 0.282, 0.346), "black", 0.061)
        # Pad, guide rib, movable roller cover and the side-mounted handle.
        self.bind(self.feed_track)
        self.shroud(x - 2.402, x + 1.633, h + 0.411, 0.474, "machined", 0.679, 24)
        self.box((x - 0.349, 0, h + 0.818), (3.833, 0.856, 0.274), "aged", 0.088)
        self.box((x - 0.337, -0.882, h + 0.29), (4.287, 0.278, 0.449), "blued", 0.055)
        self.box((x + 3.478, -0.927, h + 0.231), (6.199, 0.204, 0.407), "smith", 0.052)
        self.tube(
            (x - 1.959, -0.651, h + 0.289), (x - 2.127, -1.521, h + 0.272), 0.252, "aged", 14, 0.209, 0.041
        )
        self.box((x - 2.106, -1.646, h + 0.291), (0.439, 0.724, 0.511), "smith", 0.16)
        self.box((x - 2.111, -1.997, h + 0.29), (0.401, 0.111, 0.463), "aged", 0.043)
        self.bind()
        self.tube((x - 2.371, 0.89, h + 0.29), (x - 2.338, 1.084, h + 0.643), 0.096, "smith", 15)
        self.box((x - 2.237, 1.089, h + 0.724), (0.999, 0.206, 0.349), "aged", 0.089)
        for i in range(6):
            self.box((x - 2.589 + 0.138 * i, 1.179, h + 0.733), (0.039, 0.039, 0.249), "graphite", 0.018)
        self.tube((x - 4.802, -0.879, h + 0.16), (x - 4.802, 0.899, h + 0.16), 0.171, "alloy", 18)
        # Stamped lower frame, short paddle safety and the magazine catch.
        self.box((x - 2.616, 0, h - 1.871), (4.386, 1.302, 0.342), "smith", 0.081)
        if self.kind == "m14ebr":
            # The pistol grip includes the guard, trigger and safety.
            self.box((x - 4.126, 0, h - 2.085), (2.84, 1.103, 0.507), "smith", 0.087)
        else:
            self.bow(x - 4.336, h - 1.942, 2.079, 0.669)
            self.ribbon((x - 2.476, h - 1.981), (x - 2.813, h - 2.573), 0.221, 0.372, "aged")
        self.ribbon((x - 1.887, h - 1.882), (x - 1.915, h - 2.427), 0.287, 0.739, "smith")
        self.box((x + 0.036, 0, h - 1.793), (3.694, 1.496, 0.359), "blasted", 0.102)
        compact = self.kind == "m21classic"
        self.well(x, h - 1.909, 3.407, "graphite", "aged", 0.05, 0.184, 2, 1.751 if compact else 3.883)

    def sights(self):
        x, h = self.feed, self.axis
        if self.kind == "m14classic":
            self.bind("tag_sight_on")
        a = x - 3.56
        c = self.tip - 4.415
        rear, front = h + 1.654, h + 1.927
        if self.kind == "m14classic":
            rear = self.aim + 0.01471 * a
            front = self.aim + 0.01471 * c
        # The rear aperture is held above the two windage drums.
        self.box((a + 0.159, 0, h + 0.769), (1.916, 1.473, 0.363), "smith", 0.108)
        self.box((a + 0.019, 0, rear - 0.53), (0.447, 0.599, 0.726), "aged", 0.095)
        self.ring(a, rear, 0.442, 0.316, 0.172, "aged", 48)
        self.ring(a - 0.109, rear, 0.424, 0.347, 0.062, "graphite", 48)
        self.tube((a + 0.252, -0.905, h + 0.938), (a + 0.252, 0.905, h + 0.938), 0.227, "smith", 16)
        for s in (-1, 1):
            self.box((a + 0.268, s * 0.702, h + 0.829), (1.386, 0.211, 1.051), "aged", 0.099)
            self.tube(
                (a + 0.252, 0.786 * s, h + 0.926),
                (a + 0.252, 1.144 * s, h + 0.926),
                0.457,
                "smith",
                27,
                bevel=0.043,
            )
            self.disc(a + 0.252, 1.153 * s, h + 0.926, 0.244, s, "aged")
            for j in range(15):
                f = tau * j / 15
                u, v = a + 0.252 + 0.447 * cos(f), h + 0.926 + 0.447 * sin(f)
                self.tube((u, 0.867 * s, v), (u, 1.084 * s, v), 0.048, "aged", 7)
                if j % 3 == 0:
                    self.tube((u, 1.085 * s, v), (u, 1.11 * s, v), 0.023, "chalk", 6)
        self.shroud(c - 0.466, c + 0.473, h, 0.674, "aged")
        self.box((c, 0, h + 0.737), (1.057, 1.044, 0.513), "aged", 0.085)
        self.box((c, 0, 0.5 * (front + h + 0.913)), (0.229, 0.139, front - h - 0.898), "smith", 0.024)
        self.box((c - 0.117, 0, front - 0.085), (0.023, 0.12, 0.143), "chalk", 0.01)
        for s in (-1, 1):
            self.side(
                [
                    (c - 0.401, h + 0.839),
                    (c + 0.439, h + 0.839),
                    (c + 0.296, front + 0.23),
                    (c - 0.271, front + 0.223),
                ],
                0.171,
                "aged",
                s * 0.513,
            )
            self.disc(c - 0.062, s * 0.601, h + 0.848, 0.147, s, "smith")
        self.bind()

    def barrel(self):
        t, h = self.tip, self.axis
        self.shroud(self.feed + 14.076, t - 3.115, h, 0.541, "aged", 0.417)
        self.shroud(self.feed + 14.495, t - 4.227, h - 0.837, 0.267, "blued")
        self.shroud(t - 9.953, t - 4.227, h - 0.837, 0.333, "blasted", 0.314)
        for x in (t - 9.132, t - 6.186, t - 5.077):
            self.box((x, 0, h - 0.592), (0.316, 0.791, 1.396), "aged", 0.148)
        self.shroud(t - 5.004, t - 4.603, h, 0.699, "graphite")
        self.shroud(t - 4.054, t - 3.611, h, 0.578, "aged")
        self.shroud(t - 3.677, t - 3.052, h, 0.523, "smith")
        self.breech(t - 3.179, t, 0, h, 0.478, 0.203, "aged", 32)
        for i in range(6):
            y, z = 0.481 * cos(tau * i / 6), 0.481 * sin(tau * i / 6)
            self.tube((t - 2.832, y, h + z), (t - 0.292, y, h + z), 0.073, "black", 9)
        self.ring(t - 0.046, h, 0.484, 0.212, 0.118, "blued", 36)
        self.quiet(t, h)

    def chassis(self):
        h = self.axis
        # Sliding steel butt on twin guide rails, with a clamped riser.
        self.stock(
            [
                (-4.633, 0.883, 2.284, 0.209),
                (-2.968, 0.975, 2.474, -0.433),
                (-0.871, 0.929, 2.594, -0.283),
                (1.286, 0.913, 2.427, 0.189),
                (4.043, 0.934, 2.491, 0.265),
            ],
            "aged",
        )
        self.pad(-13.268, 0.658, 5.123, 1.851)
        for s in (-1, 1):
            for a, b, r, key in [(-12.993, -2.047, 0.203, "ash"), (-6.977, -2.917, 0.313, "graphite")]:
                self.tube((a, s * 0.839, 1.426), (b, s * 0.839, 1.426), r, key, 18)
            self.side(
                [(-12.988, 2.688), (-11.341, 2.571), (-11.268, 1.238), (-12.281, -0.906), (-13.211, -1.198)],
                0.186,
                "graphite",
                s * 0.872,
            )
            for u, z in ((-12.431, 2.247), (-12.532, 1.238), (-12.49, 0.357), (-4.114, 1.671)):
                self.disc(u, s * 0.977, z, 0.163, s, "alloy")
            self.disc(-5.016, s * 1.156, 1.436, 0.31, s, "aged")
            self.disc(-5.016, s * 1.196, 1.436, 0.147, s, "charcoal")
        for a in (-11.961, -8.25):
            self.tube((a, 0, 1.384), (a, 0, 2.921), 0.192, "machined", 16)
        self.stock(
            [
                (-12.77, 0.714, 3.126, 2.667),
                (-12.311, 1.036, 3.471, 2.312),
                (-8.511, 1.017, 3.528, 2.391),
                (-7.116, 0.937, 3.431, 2.677),
                (-6.931, 0.877, 3.251, 2.791),
            ],
            "rubber",
        )
        self.wrap_grip(-0.455, 0.542, "graphite")
        self.stock(
            [
                (1.341, 0.922, 2.382, 0.118),
                (2.116, 1.027, 2.741, 0.177),
                (5.162, 1.068, 2.632, 0.249),
                (9.986, 1.083, 2.641, 0.253),
                (10.531, 1.194, 2.632, 0.317),
                (21.422, 1.119, 2.781, 0.528),
                (22.539, 0.921, 2.717, 0.644),
            ],
            "drab",
        )
        self.shroud(11.781, 23.777, h, 0.831, "aged", 0.716)
        self.shroud(22.18, 23.391, h, 0.827, "graphite", 0.908)
        for s in (-1, 1):
            self.box((17.082, s * 1.083, 1.379), (11.01, 0.313, 0.849), "aged", 0.09)
            for j in range(22):
                self.box((12.078 + 0.468 * j, s * 1.266, 1.38), (0.291, 0.241, 0.947), "smith", 0.049)
            for j in range(10):
                self.box((12.165 + 1.031 * j, s * 1.115, 2.249), (0.722, 0.143, 0.303), "black", 0.062)
            self.box((14.871, s * 0.991, 0.672), (6.843, 0.244, 0.248), "graphite", 0.073)
            for i in range(4):
                self.disc(3.127 + 2.277 * i, s * 1.076, 1.062, 0.172, s)
            self.box((5.821, s * 1.057, 1.644), (4.573, 0.107, 0.253), "aged", 0.032)
        self.swivel(22.131, 0.666)
        self.box((11.866, 0, 3.476), (20.923, 1.106, 0.379), "aged", 0.064)
        for i in range(38):
            self.box((1.774 + i * 0.541, 0, 3.703), (0.336, 1.269, 0.259), "graphite", 0.046)
        self.box((16.963, 0, 0.341), (9.834, 1.294, 0.346), "aged", 0.058)
        for i in range(14):
            self.box((13.014 + i * 0.569, 0, 0.109), (0.321, 1.313, 0.215), "graphite", 0.044)
        # Keep the commissioned class optic on the portrait and the model.
        full_kit(self, 8.35, 3.79, (None, 5.248, 5.128), (8.38, 1.125, 1.455))
        self.visible = {"tag_acog_2"}

    def complete(self, out):
        self.receiver()
        self.barrel()
        if self.kind == "m14ebr":
            self.chassis()
            self.box((2.976, 0, 3.925), (1.718, 1.469, 0.413), "smith", 0.135)
            self.box((self.tip - 4.537, 0, 3.238), (1.655, 1.118, 0.567), "smith", 0.115)
        else:
            self.walnut()
            self.sights()
            if self.kind == "m21classic":
                # A slim variable-power tube on a side saddle, with a low comb.
                self.box((7.833, 0.999, 2.909), (8.771, 0.413, 1.637), "smith", 0.113)
                for a in (4.433, 6.859, 11.311):
                    self.disc(a, 1.215, 2.624, 0.169, 1, "aged")
                self.box((8.112, 0.117, 3.686), (9.931, 1.733, 0.298), "aged", 0.079)
                self.scope(0.211, 15.146, 3.827, 0.901, mount="smith")
            else:
                self.bind("tag_red_dot")
                self.box((5.121, 0.893, 1.563), (5.864, 0.316, 1.292), "aged", 0.057)
                self.box((5.217, 0, 2.182), (5.327, 1.639, 0.277), "aged", 0.043)
                self.reflex(5.091, 2.263, 3.711)
        name = "bw_" + self.kind
        if self.kind == "m14classic":
            self.skin(out, name, 0.916, (-9.376, 0, -1.158), ratio=4)
        else:
            self.skin(out, name, 0.899, (-10.414, 0, -2.126), ratio=4)


def rifles(out):
    for kind in ("m14classic", "m21classic", "m14ebr"):
        ServiceAction(kind).complete(out)


if __name__ == "__main__":
    rifles(Path(sys.argv[sys.argv.index("--") + 1]))
