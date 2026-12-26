"""Two original belt-fed game meshes in the measured IW4 animation spaces.

Use Blender in background mode. The feed covers, exposed links and fabric
pouches have separate joints. The animated cartridges are part of the view
model, so the feed follows the left hand during a reload.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_longarms import Rifle, FINISH  # noqa: E402

FINISH.update({
    "anodized": ((0.036, 0.041, 0.042), 0.44, 0.49),
    "phosphate": ((0.059, 0.061, 0.055), 0.33, 0.56),
    "canvas": ((0.084, 0.071, 0.043), 0.09, 0.82),
    "webbing": ((0.051, 0.052, 0.032), 0.08, 0.75),
    "copper": ((0.274, 0.111, 0.043), 0.5, 0.32),
})


class Belt(Rifle):
    def solid(self, rows, key, smooth=False, close=True):
        first = len(self.vertices)
        super().solid(rows, key, smooth, close)
        if all(v[0] < -4 for v in rows[0]) and any(v[0] > -8 for v in rows[0]):
            for i in range(first, len(self.vertices)):
                self.density[i] *= 3.2

    def feed(self, saw):
        # Keep each link pivot aligned with its stock hand animation.
        x, y, z, step, radius = (8.733, 0.691, 2.658, 0.4161, 0.186) if saw else (
            6.409, 0.133, 1.846, 0.281, 0.131)
        self.rest_pose = {}
        # The inventory world model has no XAnim. Lay its links over
        # the edge of the pouch and down into the opening.
        points = ([(0.691, 2.658), (1.107, 2.658), (1.523, 2.658), (1.939, 2.658),
                   (2.315, 2.55), (2.604, 2.26), (2.721, 1.86), (2.715, 1.447),
                   (2.677, 1.034), (2.612, 0.631), (2.514, 0.232), (2.402, -0.162),
                   (2.245, -0.55), (2.219, -0.961)] if saw else
                  [(0.133, 1.846), (0.414, 1.846), (0.696, 1.846), (0.978, 1.846),
                   (1.251, 1.815), (1.496, 1.689), (1.699, 1.497), (1.821, 1.244),
                   (1.86, 0.97), (1.886, 0.691), (1.906, 0.411), (1.922, 0.131),
                   (1.947, -0.15), (1.965, -0.431)])
        for i, (side, height) in enumerate(points):
            label = ("j_ammo_0" if saw else "j_bullet") + str(i+1)
            cy = y + step*i
            self.socket(label, (x, cy, z))
            if i:
                self.parents[label] = previous
            elif not saw:
                self.cross_feeds = {label}
            self.rest_pose[label] = (x, side, height)
            previous = label
            self.bind(label)

            def piece(start, end, size, key, tip=None):
                self.tube((x+start, cy, z), (x+end, cy, z), radius*size, key, 10,
                          None if tip is None else radius*tip)
            piece(-1.095, 0.416, 1, "brass", 0.94)
            piece(-1.177, -1.088, 1.04, "brass")
            piece(-1.194, -1.16, 0.417, "copper")
            piece(0.403, 0.579, 0.961, "brass", 0.662)
            piece(0.561, 0.7, 0.677, "brass")
            piece(0.693, 1.109, 0.61, "copper", 0.216)
            piece(-0.75, -0.5, 1.141, "blued")
            piece(-0.025, 0.231, 1.101, "panel")
            if i < 13:
                self.box((x-0.263, cy+step/2, z), (0.505, step*0.49, radius*0.845), "alloy", 0.036)
        self.bind()

    def case(self, x, y, top, depth, width, fabric):
        self.bind("tag_clip")
        w, low = width/2, top-depth
        main = "canvas" if fabric else "olive"
        trim = "webbing" if fabric else "forest"
        self.box((x, y, top-0.5*depth), (4.144, width, depth), main, 0.34 if fabric else 0.159)
        for z, h in ((top-0.29, 0.48), (low+0.251, 0.327)):
            self.box((x, y, z), (4.235, width+0.105, h), trim, 0.109)
        self.box((x, y, top+0.027), (4.177, width+0.114, 0.217), "slate", 0.063)
        for s in (-1, 1):
            side = y + s*w
            for sign in (-1, 1):
                xx = x+sign*1.351
                self.box((xx, side, top-depth*0.5), (0.537, 0.154, depth-0.452), trim, 0.044)
                self.box((xx, side+s*0.107, top-0.737), (0.521, 0.186, 0.676), "anodized", 0.062)
                self.disc(xx, side+s*0.195, top-0.625, 0.113, s, "alloy")
                for k in range(2):
                    self.box((xx-0.182+0.364*k, side+s*0.08, low+depth*0.418),
                             (0.019, 0.014, depth-1.621), "sand")
            for k, length in enumerate((1.49, 1.385, 0.88)):
                self.box((x+0.81-0.5*length, side+s*0.009, top-1.469-k*0.239),
                         (length, 0.026, 0.111), "tape", 0.012)
        port = 2.533 if fabric else 3.285
        self.box((x-0.28, port-0.236, top-0.057), (3.003, 1.018, 0.512), "anodized", 0.103)
        for side in (-1, 1):
            self.box((x-0.28, port-0.236+side*0.461, top+0.239), (2.853, 0.121, 0.226),
                     "alloy", 0.053)
        self.box((x-0.28, port-0.236, top+0.205), (2.634, 0.712, 0.065), "dark", 0.027)
        self.bind("tag_xmags")
        self.box((x, y, low-0.615), (4.11, width-0.078, 1.426), main, 0.251)
        self.box((x, y, low-1.101), (4.179, width, 0.267), trim, 0.093)
        self.bind()

    def underside(self, last, height, extent):
        # The underside of the raised cover fills the centre of the frame.
        for s in (-1, 1):
            self.box((last-extent/2, s*0.83, height), (extent, 0.142, 0.18), "alloy", 0.036)
            for i in range(3):
                x = last-0.49-i*(extent-1)/2
                self.tube((x, s*0.58, height), (x, s*0.58, height-0.144),
                          0.104, "machined", 10, bevel=0.024)
        self.box((last-1.621, 0, height-0.038), (2.69, 0.541, 0.283), "slate", 0.063)
        for i in range(4):
            self.box((last-2.938-i*0.439, 0, height-0.076), (0.237, 1.245, 0.128), "phosphate", 0.036)

    def sight_pair(self, rear, front, line, slope, bottom, tower, radius):
        self.bind("tag_sight_on")
        h = line + rear*slope
        self.box((rear+0.38, 0, bottom+0.128), (2.12, 1.662, 0.287), "anodized", 0.074)
        self.ring(rear, h, radius, radius-0.123, 0.147, "blued", 38)
        self.ribbon((rear+0.85, bottom+0.132), (rear, h-radius+0.116), 0.322, 0.522, "alloy")
        for s in (-1, 1):
            self.ribbon((rear-0.334, bottom+0.116), (rear+0.146, h+0.205),
                        0.419, 0.165, "panel", s*(radius+0.208))
            self.box((rear+0.143, s*(radius+0.197), h+0.208), (0.418, 0.162, 0.114), "alloy", 0.044)
            self.tube((rear, s*(radius+0.201), h-0.141), (rear, s*(radius+0.45), h-0.141),
                      0.227, "phosphate", 16, bevel=0.052)
            self.disc(rear, s*(radius+0.434), h-0.141, 0.162, s, "alloy")
        h = line+front*slope
        self.ribbon((front+0.398, tower+0.291), (front, h-0.501), 0.691, 0.541, "panel")
        self.ribbon((front-0.693, tower), (front, h-0.516), 0.294, 0.553, "anodized")
        self.box((front, 0, h-0.594), (0.792, 1.034, 0.212), "phosphate", 0.035)
        for s in (-1, 1):
            self.tube((front, s*0.387, h-0.596), (front, s*0.567, h+0.304),
                      0.12, "panel", 10, 0.067)
        self.tube((front, 0, h-0.567), (front, 0, h), 0.099, "shadow", 12, 0.049)
        self.tube((front-0.061, 0, h-0.061), (front-0.097, 0, h-0.061), 0.046, "light", 12)
        self.bind()

    def folded(self, pivot, z, length, y):
        # Folded support with two nested legs.
        for s in (-1, 1):
            start = (pivot, s*y, z)
            end = (pivot-length, s*(y+0.111), z-1.144)
            self.tube((pivot, s*0.29, z+0.39), start, 0.26, "phosphate", 12)
            self.tube(start, end, 0.191, "alloy", 14)
            self.ribbon((pivot, z), (pivot-0.705*length, z-0.83), 0.459, 0.484, "anodized", s*y)
            self.disc(pivot, s*(y+0.257), z, 0.169, s)
            for i in range(6):
                self.box((pivot-0.369-i*0.357, s*(y+0.222), z-0.038-i*0.039),
                         (0.156, 0.085, 0.267), "phosphate", 0.013)
            self.box(end, (0.358, 0.753, 0.892), "panel", 0.092)

    def keeper(self, x, z, y, direction):
        s = direction
        for sign in (-1, 1):
            self.tube((x+0.537*sign, s*y, z), (x+0.537*sign, s*(y+0.35), z+0.155),
                      0.088, "machined", 10)
        self.tube((x-0.556, s*(y+0.35), z+0.155), (x+0.556, s*(y+0.35), z+0.155),
                  0.085, "alloy", 12)


def compact(out):
    p = Belt()
    p.hands((30.645, 0, 1.296), (6.54, -0.437, 1.846), (6.706, 0.896, -3.277),
            "j_bolt", (4.65, -0.551, 1.001), (3.667, 0, 2.134))
    p.socket("j_main_cover", (7.995, 0, 2.027))
    p.socket("j_bullet_cover", (6.614, 2.664, -1.009))
    p.socket("j_lock", (5.475, 0.385, -0.44))
    # Broad fixed shoulder, rolled cheek rest and two-piece black pad.
    p.box((-5.453, 0, 0.636), (9.411, 2.379, 2.474), "phosphate", 0.251)
    p.side([(-11.82, 1.916), (-8.559, 1.82), (-6.046, -0.455),
            (-9.352, -0.994), (-10.562, -2.189), (-11.81, -2.179)], 2.377, "shadow")
    p.box((-10.16, 0, 1.621), (3.691, 2.535, 1.008), "shadow", 0.29)
    p.box((-12.01, 0, -0.126), (0.672, 2.614, 4.586), "rubber", 0.167)
    for i in range(10):
        p.box((-12.336, 0, 1.777-i*0.422), (0.129, 2.416, 0.163), "black", 0.053)
    p.box((-5.191, 0, 1.724), (7.414, 2.434, 0.425), "panel", 0.153)
    p.keeper(-9.584, 0.722, 1.175, 1)
    for s in (-1, 1):
        p.box((-5.29, s*1.194, 1.163), (5.953, 0.042, 0.232), "blued", 0.011)
        for i in range(6):
            p.ribbon((-3.409-i*0.594, 0.737), (-3.627-i*0.594, -0.317),
                     0.106, 0.107, "anodized", s*1.197)
    p.box((-5.363, 0, 1.913), (4.412, 1.701, 0.107), "shadow", 0.043)
    p.box((-1.737, 0, 0.585), (0.827, 2.526, 2.586), "alloy", 0.167)
    p.box((4.064, 0, 0.526), (11.211, 2.259, 1.923), "anodized", 0.101)
    p.box((4.649, 0, 1.478), (10.202, 2.363, 0.216), "alloy", 0.071)
    p.box((2.114, 0, 1.766), (5.281, 2.222, 0.543), "slate", 0.074)
    p.box((6.452, 0, 1.524), (2.861, 2.972, 0.261), "phosphate", 0.076)
    p.grip(-1.046, -0.27)
    p.selector(1.686, 0.154, 1.126)
    for s in (-1, 1):
        p.box((1.772, s*1.099, 0.94), (5.824, 0.177, 0.659), "phosphate", 0.08)
        p.box((1.788, s*1.182, 0.958), (5.17, 0.027, 0.364), "dark", 0.012)
        for x in (-7.92, -4.95, -2.11, 0.326, 2.689, 4.868, 8.216, 9.237):
            p.disc(x, s*(1.189 if x < -1 else 1.118), 0.245, 0.138, s)
        for j in range(4):
            p.box((7.324+0.523*j, s*1.121, 0.631), (0.239, 0.087, 1.018),
                  "panel", 0.038)
        p.band(-4.474, 0.528, 1.199, 2.361, s)
    p.bind("j_bolt")
    p.box((3.766, -1.229, 1.008), (2.454, 0.186, 0.322), "alloy", 0.069)
    p.tube((4.521, -1.26, 1.003), (4.751, -2.191, 1.286), 0.143, "blued", 16, 0.271)
    p.bind("j_lock")
    p.box((5.121, 0.902, -0.429), (0.807, 0.885, 0.53), "machined", 0.123)
    p.bind("j_bullet_cover")
    p.box((6.624, 2.437, -0.879), (2.899, 0.546, 0.312), "anodized", 0.07)
    p.bind("j_main_cover")
    p.underside(7.735, 2.021, 6.398)
    p.box((4.34, 0, 2.193), (7.482, 2.322, 0.317), "phosphate", 0.079)
    p.box((4.322, 0, 2.306), (6.635, 1.748, 0.223), "slate", 0.049)
    for s in (-1, 1):
        p.box((4.568, s*0.981, 2.257), (5.354, 0.182, 0.254), "panel", 0.057)
        p.tube((7.987, s*0.686, 2.026), (7.987, s*1.302, 2.026), 0.274, "blued", 18, bevel=0.031)
        p.disc(7.987, s*1.294, 2.026, 0.158, s)
    for i in range(12):
        p.box((2.12+i*0.398, 0, 2.421), (0.243, 1.102, 0.125), "panel", 0.03)
    p.bind()
    p.case(6.89, 0.72, -0.501, 4.732, 3.606, True)
    p.feed(False)
    # Ribbed fore-end, folded carrying handle and vertical forward grip.
    p.shroud(8.831, 27.927, 1.296, 0.511, "anodized", 0.376)
    p.shroud(10.318, 24.038, 0.173, 0.406, "blued", 0.298)
    p.box((14.172, 0, 0.557), (9.19, 2.069, 2.203), "shadow", 0.298)
    for side in (-1, 1):
        for i in range(9):
            x = 10.221 + i*0.983
            p.box((x, side*0.957, 0.46), (0.555, 0.247, 1.631), "panel", 0.091)
            p.box((x, side*1.077, 0.936), (0.375, 0.07, 0.461), "dark", 0.025)
    p.box((11.334, 0, 1.748), (2.365, 1.751, 0.349), "phosphate", 0.124)
    p.tube((13.305, 0, -0.491), (13.471, 0, -3.596), 0.594, "shadow", 16, 0.539, 0.11)
    for i in range(7):
        z = -0.936-i*0.327
        p.tube((13.35-0.049*z, 0, z), (13.35-0.049*z, 0, z-0.135), 0.617, "rubber", 14)
    p.tube((13.554, 0, -3.47), (13.554, 0, -3.87), 0.673, "black", 14, bevel=0.094)
    p.cable([(12.273, -0.679, 1.283), (12.615, -1.419, 2.359), (17.981, -1.419, 2.359),
             (18.183, -0.624, 1.17)], 0.148, "alloy")
    p.tube((13.081, -1.42, 2.362), (17.343, -1.42, 2.362), 0.339, "shadow", 16, bevel=0.067)
    p.folded(24.146, 0.319, 8.222, 1.376)
    p.shroud(22.498, 24.365, 1.296, 0.677, "phosphate")
    p.shroud(26.971, 27.471, 1.296, 0.562, "alloy")
    p.breech(27.475, 30.645, 0, 1.296, 0.513, 0.283, "blued")
    for s in (-1, 1):
        p.box((29.468, s*0.504, 1.296), (1.519, 0.051, 0.137), "dark", 0.022)
    p.quiet(30.645, 1.296)
    p.sight_pair(0.254, 23.897, 3.3152, -0.01208, 1.923, 1.584, 0.504)
    p.reflex(4.128, 2.452, 3.5562)
    p.skin(out, "bw_m60e4", 0.911, (-11.073, 0, -1.182), ratio=4)


def squad(out):
    p = Belt()
    p.hands((36.165, 0, 2.235), (8.509, 0, 2.757), (8.681, 0, -0.341),
            "j_reload", (3.803, 0, 1.01), (6.337, 0, 3.858))
    p.socket("j_handle", (13.514, 0, 2.333))
    p.socket("j_ammo_cover", (10.883, 0, 3.662))
    # Moulded butt with hollow shoulder strap, folds and a hinged back plate.
    p.box((-5.687, 0, 1.561), (7.718, 2.193, 2.202), "forest", 0.376)
    p.side([(-3.21, 2.38), (-1.953, 1.527), (-2.718, 0.418),
            (-8.74, -1.525), (-10.476, -1.632), (-10.311, 2.367)], 2.058, "forest")
    p.box((-10.514, 0, 0.395), (1.202, 2.454, 4.453), "shadow", 0.206)
    p.box((-11.221, 0, 0.344), (0.445, 2.476, 4.641), "rubber", 0.157)
    p.box((-7.173, 0, 2.163), (6.012, 2.335, 1.076), "forest", 0.263)
    p.box((-3.741, 0, 1.456), (0.504, 2.375, 2.41), "panel", 0.171)
    p.box((-2.604, 0, 1.495), (1.692, 2.637, 2.812), "phosphate", 0.156)
    for s in (-1, 1):
        p.ribbon((-9.386, -0.772), (-4.037, 0.919), 0.368, 0.144, "webbing", s*1.019)
        p.disc(-10.488, s*1.23, -0.631, 0.16, s, "alloy")
        p.disc(-2.713, s*1.317, 0.991, 0.211, s, "alloy")
        p.disc(-2.922, s*1.317, 1.899, 0.141, s, "machined")
    p.keeper(-8.625, 1.244, 1.134, 1)
    for i in range(5):
        p.box((-4.596-i*0.561, 0, 2.679), (0.154, 1.952, 0.133), "webbing", 0.049)
    for s in (-1, 1):
        p.box((-2.379, s*0.71, 2.717), (0.739, 0.268, 0.167), "anodized", 0.037)
        p.tube((-3.362, s*0.722, 2.414), (-3.527, s*0.722, 2.409), 0.137, "alloy", 12)
    p.grip(-1.073, 0.032)
    p.box((4.967, 0, 1.241), (14.444, 2.639, 2.196), "anodized", 0.131)
    p.side([(-2.524, 0.362), (-2.434, -0.466), (2.661, -0.358),
            (3.736, 0.32)], 1.83, "slate")
    p.box((2.434, 0, 2.524), (8.818, 2.564, 0.528), "phosphate", 0.075)
    p.box((8.711, 0.218, 2.338), (3.628, 3.462, 0.271), "alloy", 0.074)
    p.box((8.786, 0.389, -0.115), (3.737, 2.797, 0.55), "panel", 0.083)
    p.selector(1.742, 0.173, 1.28)
    for s in (-1, 1):
        p.box((3.471, s*1.308, 1.056), (8.076, 0.117, 0.441), "dark", 0.048)
        p.box((2.654, s*1.291, 2.123), (7.94, 0.196, 0.344), "slate", 0.053)
        p.box((7.871, s*1.279, 0.62), (8.313, 0.226, 0.345), "slate", 0.079)
        for x, z in ((-1.583, 1.88), (0.346, 1.561), (4.456, 1.626),
                     (6.837, 1.586), (10.505, 1.607), (11.62, 1.617)):
            p.disc(x, 1.321*s, z, 0.151, s, "phosphate")
        p.band(2.558, 1.712, 1.326, 2.655, s)
    p.bind("j_reload")
    p.box((3.707, -1.334, 1.008), (4.792, 0.183, 0.264), "machined", 0.076)
    p.tube((3.754, -1.373, 1.054), (3.755, -2.467, 1.135), 0.145, "blued", 16, 0.239)
    p.box((3.818, -2.521, 1.159), (1.294, 0.457, 0.597), "alloy", 0.103)
    p.bind("j_ammo_cover")
    p.underside(10.811, 2.782, 11.46)
    p.box((4.765, 0, 3.206), (12.255, 2.672, 0.796), "phosphate", 0.188)
    p.box((4.865, 0, 3.578), (11.422, 2.219, 0.267), "olive", 0.096)
    p.ladder(5.823, 8.403, 3.756, 1.659)
    for s in (-1, 1):
        p.tube((10.885, s*0.621, 3.67), (10.885, s*1.502, 3.67),
               0.326, "anodized", 18, bevel=0.056)
        p.disc(10.885, 1.484*s, 3.67, 0.196, s)
        p.box((0.106, 1.323*s, 3.077), (1.339, 0.241, 0.496), "shadow", 0.071)
        for i in range(5):
            p.box((-.357+i*.212, 1.445*s, 3.038), (.094, .061, .337), "panel", .016)
        p.box((5.386, s*1.316, 3.164), (6.682, 0.112, 0.344), "slate", 0.047)
    p.bind()
    p.case(8.643, 0.362, -0.514, 4.779, 4.157, False)
    p.feed(True)

    # A heat shield with staggered vents above an olive hand guard.
    p.shroud(11.329, 15.186, 2.235, 0.946, "anodized")
    p.shroud(14.619, 33.059, 2.235, 0.587, "blued", 0.387)
    p.shroud(12.758, 28.889, 0.563, 0.456, "anodized", 0.314)
    p.box((18.686, 0, 0.629), (12.419, 2.507, 1.65), "forest", .291)
    p.box((19.773, 0, 2.295), (10.731, 2.014, 1.463), "shadow", 0.419)
    for s in (-1, 1):
        for i in range(10):
            x = 14.234+i*1.059
            p.box((x, s*1.216, 0.678), (0.532, 0.208, 1.302), "olive", 0.081)
            p.box((x, s*1.303, 1.007), (0.315, 0.092, 0.437), "dark", 0.043)
        for i in range(12):
            x = 15.129+i*0.854
            p.box((x, s*0.98, 2.353), (0.472, 0.113, 0.429), "dark", 0.05)
            p.box((x+.167, s*.462, 3.022), (0.472, 0.361, 0.054), "black", 0.014)
    p.bind("j_handle")
    p.tube((13.51, 0.953, 2.331), (13.51, 1.542, 2.331), 0.46, "alloy", 16, bevel=0.081)
    p.cable([(13.53, 1.507, 2.38), (14.041, 1.821, 2.873), (14.666, 1.935, 3.231),
             (20.36, 1.935, 3.231)], 0.193, "anodized")
    p.tube((14.833, 1.935, 3.231), (20.619, 1.935, 3.231), 0.381, "rubber", 20, bevel=0.101)
    for i in range(11):
        x = 15.348+i*0.431
        p.tube((x, 1.935, 3.23), (x+0.173, 1.935, 3.23), 0.417, "black", 14)
    p.bind()
    p.folded(28.291, 0.507, 10.161, 1.579)
    p.shroud(27.484, 29.067, 2.235, 0.679, "phosphate")
    p.box((28.461, 0, 1.457), (1.019, 1.077, 1.801), "alloy", 0.163)
    p.shroud(31.311, 31.637, 2.235, 0.533, "alloy")
    p.shroud(32.911, 34.556, 2.235, 0.536, "anodized")
    p.breech(34.443, 36.165, 0, 2.235, 0.628, 0.361, "panel")
    for s in (-1, 1):
        p.box((35.243, s*0.622, 2.235), (1.198, 0.048, 0.227), "dark", 0.023)
    p.quiet(36.165, 2.235)
    p.sight_pair(0.321, 28.359, 4.9145, 0.00088, 3.645, 2.414, 0.598)
    p.reflex(6.495, 3.986, 5.4366)
    p.skin(out, "bw_m249saw", 0.839, (-10.907, 0, -1.32), ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--")+1])
    compact(target)
    squad(target)
