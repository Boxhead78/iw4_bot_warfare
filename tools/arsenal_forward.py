"""Forward-feed rifles with dedicated deformation joints and mounted optics."""

import sys
from pathlib import Path
from math import sin, cos, tau

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_service_rifles import Bullpup, Service, Carbine, FINISH  # noqa: E402
from arsenal_mounts import full_kit  # noqa: E402

FINISH.update(
    {
        "tawny": ((0.195, 0.132, 0.068), 0.238, 0.516),
        "blonde": ((0.236, 0.195, 0.112), 0.143, 0.551),
        "plait": ((0.136, 0.098, 0.064), 0.171, 0.592),
        "oxide": ((0.037, 0.041, 0.046), 0.551, 0.381),
        "steel_blue": ((0.077, 0.084, 0.092), 0.609, 0.395),
        "paint_dot": ((0.517, 0.562, 0.44), 0.212, 0.41),
        "night": ((0.049, 0.054, 0.052), 0.196, 0.531),
        "parker": ((0.056, 0.061, 0.061), 0.505, 0.432),
        "gunbelt": ((0.104, 0.097, 0.068), 0.028, 0.721),
    }
)


class Action(Carbine):
    """Align the receiver to the mounted clip and bolt instead of M4 hands."""

    def __init__(self, flash, brass, clip, bolt, sight):
        Bullpup.__init__(self)
        self.tip, _, self.bore = flash
        self.hands(flash, brass, clip, "j_bolt", bolt, sight)


def turret(p, x, y, z, s, r):
    p.tube((x, s * y, z), (x, s * (y + 0.156), z), r, "oxide", 21, bevel=0.023)
    for i in range(14):
        a = i * tau / 14
        xx = x + cos(a) * r
        zz = z + sin(a) * r
        p.tube((xx, s * (y + 0.019), zz), (xx, s * (y + 0.137), zz), 0.015, "steel_blue", 7)
    p.disc(x, s * (y + 0.161), z, r * 0.49, s, "parker")


def bridge(p, rear, stand, line, front, base, aim, open_ring=False):
    p.bind("tag_sight_on")
    p.box((rear + 0.308, 0, stand + 0.081), (1.766, 1.574, 0.247), "oxide", 0.067)
    p.tube((rear + 0.412, -0.798, stand + 0.314), (rear + 0.412, 0.798, stand + 0.314), 0.198, "parker", 18)
    p.box((rear + 0.117, 0, stand + 0.312), (0.761, 0.839, 0.365), "black", 0.081)
    p.ribbon((rear + 0.218, stand + 0.262), (rear, line - 0.318), 0.384, 0.451, "oxide")
    hole = 0.337 if open_ring else 0.287
    p.ring(rear, line, hole + 0.132, hole, 0.105, "oxide", 44)
    p.ring(rear - 0.109, line, hole + 0.106, hole + 0.012, 0.023, "steel_blue", 42)
    for s in (-1, 1):
        p.ribbon((rear + 0.337, stand + 0.294), (rear - 0.031, line + 0.126), 0.428, 0.173, "parker", s * 0.535)
        p.box((rear - 0.05, s * 0.539, line + 0.129), (0.428, 0.184, 0.236), "oxide", 0.069)
        p.box((rear - 0.261, s * 0.54, line + 0.142), (0.037, 0.062, 0.088), "paint_dot", 0.012)
        p.disc(rear + 0.411, s * 0.844, stand + 0.316, 0.153, s, "steel_blue")
        p.disc(rear + 0.411, s * 0.863, stand + 0.316, 0.083, s, "oil")
    turret(p, rear, 0.602, line - 0.157, -1, 0.215)
    p.box((front, 0, base + 0.14), (1.207, 1.252, 0.296), "oxide", 0.035)
    p.tube((front, -0.67, base + 0.254), (front, 0.67, base + 0.254), 0.186, "graphite", 18)
    p.tube((front, 0, base + 0.213), (front, 0, aim - 0.241), 0.237, "oxide", 18, 0.189)
    p.tube((front, 0, aim - 0.289), (front, 0, aim), 0.083, "carbon", 16, 0.058)
    p.tube((front - 0.073, 0, aim - 0.091), (front - 0.087, 0, aim - 0.091), 0.047, "paint_dot", 14)
    for s in (-1, 1):
        y = 0.343 if open_ring else 0.424
        p.ribbon((front, base + 0.286), (front, aim - 0.224), 0.256, 0.147, "parker", y * s)
        p.tube((front, y * s, aim - 0.242), (front, s * (y + 0.127), aim + 0.116), 0.092, "oxide", 12, 0.061)
    p.bind()


def angled_stock(p):
    p.side(
        [
            (-11.574, 1.722),
            (-3.646, 1.822),
            (-2.482, 1.767),
            (-1.844, 1.351),
            (-1.88, -0.568),
            (-2.663, -0.943),
            (-4.733, -0.851),
            (-8.142, -0.524),
            (-9.397, -1.386),
            (-10.779, -3.427),
            (-11.612, -3.371),
        ],
        1.566,
        "plait",
    )
    p.side(
        [(-11.439, 1.686), (-3.273, 1.794), (-2.805, 1.537), (-2.89, 0.318), (-4.65, 0.131), (-11.323, 0.238)],
        1.697,
        "tawny",
    )
    p.box((-6.952, 0, 1.692), (6.626, 1.831, 0.566), "blonde", 0.22)
    p.box((-6.912, 0, 1.946), (5.944, 1.496, 0.139), "tawny", 0.067)
    p.box((-2.671, 0, 0.517), (1.044, 1.774, 2.573), "tawny", 0.153)
    Service.stock(p, -12.031, 1.649, -3.461, 1.694, "plait")
    for s in (-1, 1):
        p.ribbon((-11.041, -2.682), (-8.417, -0.36), 0.519, 0.248, "tawny", s * 0.766)
        p.ribbon((-10.94, -1.056), (-5.027, -0.692), 0.374, 0.194, "tawny", s * 0.784)
        p.ribbon((-10.211, 1.431), (-3.849, 1.495), 0.301, 0.102, "plait", s * 0.846)
        for j in range(7):
            p.tube(
                (-8.84 + j * 0.579, s * 0.891, 0.898), (-8.84 + j * 0.579, s * 0.907, 0.898), 0.099, "oxide", 10
            )
        p.vent(-10.911, -0.113, 0.844, 0.881, 0.399, s, "oil")
        p.disc(-4.021, s * 0.891, 0.489, 0.316, s, "parker")
        p.disc(-4.021, s * 0.915, 0.489, 0.219, s, "oil")
        p.tube((-2.153, 0.829 * s, -0.688), (-2.153, 0.829 * s, 1.716), 0.237, "plait", 18, bevel=0.031)
        p.tube((-2.153, 0.829 * s, 0.126), (-2.153, 0.829 * s, 0.677), 0.247, "oxide", 18)
        p.box((-2.243, s * 0.988, 0.366), (0.398, 0.232, 0.421), "tawny", 0.046)
        p.disc(-2.275, s * 1.092, 0.389, 0.132, s, "parker")
    p.ribbon((-10.568, -3.224), (-6.486, -0.606), 0.373, 1.141, "tawny")
    p.box((-6.641, 0, -0.851), (1.597, 1.287, 0.336), "parker", 0.129)


def acr(out):
    p = Action((24.109, 0, 0.596), (0.523, 0, 1.782), (6.116, 0, -1.042), (12.679, 0, 1.905), (3.245, 0, 3.396))
    angled_stock(p)
    p.side(
        [
            (-2.256, 1.69),
            (-1.614, 2.067),
            (8.291, 2.153),
            (10.017, 1.843),
            (9.826, 0.117),
            (8.122, -0.132),
            (7.731, -1.173),
            (4.346, -1.748),
            (3.682, -0.635),
            (1.878, -0.232),
            (-0.109, -0.231),
            (-1.592, -0.622),
            (-2.189, -0.416),
        ],
        1.893,
        "tawny",
    )
    p.side(
        [
            (-2.002, 1.944),
            (15.953, 2.11),
            (16.247, 1.938),
            (16.196, 0.917),
            (9.094, 0.62),
            (7.966, 0.323),
            (1.276, 0.276),
            (-2.025, 0.616),
        ],
        2.102,
        "blonde",
    )
    p.box((6.974, 0, 1.998), (17.798, 1.867, 0.326), "tawny", 0.092)
    # Each raised tooth is a single bevelled profile. Avoid buried
    # duplicate faces under the sights and receiver.
    p.box((7.213, 0, 2.138), (18.1, 1.121, 0.347), "blued", 0.065)
    for i in range(37):
        pos = -1.698 + 17.823 * (i + 0.5) / 37
        p.box((pos, 0, 2.331), (0.303, 1.402, 0.211), "phosphate", 0.043)
    Service.handle(p, "plait", "night", 5.176, 0.277, stops=9)
    p.selector(-0.711, 0.128, 1.021)
    p.ribbon((1.355, -0.917), (3.916, -1.186), 0.332, 0.562, "tawny")
    p.side([(3.509, 0.052), (8.261, 0.081), (7.783, -1.288), (4.321, -1.794), (3.915, -1.578)], 2.001, "plait")
    p.ribbon((4.125, -1.684), (7.756, -1.142), 0.261, 2.146, "tawny")
    p.well(6.035, -1.279, 2.976, "oxide", "steel_blue", 0.204, 0.812, 4, 4.274)
    for s in (-1, 1):
        p.box((6.232, s * 0.984, -0.574), (2.943, 0.198, 0.854), "tawny", 0.086)
        p.band(6.251, -0.492, 1.078, 2.133, s)
        p.disc(3.127, 1.032 * s, -0.257, 0.155, s)
        p.disc(7.797, 1.056 * s, 0.062, 0.157, s)
        p.disc(8.305, 1.076 * s, 0.546, 0.118, s, "parker")
        p.disc(-1.333, 1.042 * s, -0.031, 0.163, s, "oxide")
        p.vent(5.122, 1.809, 1.061, 11.337, 0.257, s, "plait")
        p.vent(10.105, 1.474, 1.053, 6.543, 0.312, s, "oxide")
        p.ribbon((-1.756, 0.539), (5.819, 0.333), 0.176, 0.063, "plait", 1.059 * s)
        p.box((2.72, s * 1.058, 0.061), (1.101, 0.129, 0.421), "plait", 0.061)
        for j in range(5):
            p.box((2.442 + 0.135 * j, 1.137 * s, 0.059), (0.079, 0.048, 0.314), "tawny", 0.018)
    p.vent(2.954, 0.939, 1.066, 4.122, 0.721, -1, "oil")
    p.box((3.45, -1.094, 0.925), (2.842, 0.055, 0.486), "parker", 0.034)
    p.box((1.808, -1.114, 0.918), (0.679, 0.052, 0.377), "black", 0.034)
    p.bind("j_bolt")
    p.box((12.214, 0.979, 1.481), (1.149, 0.776, 0.276), "oxide", 0.067)
    p.tube((12.497, 1.294, 1.505), (12.344, 2.571, 1.623), 0.145, "parker", 17, 0.231, 0.031)
    p.box((12.359, 2.354, 1.618), (0.693, 0.513, 0.543), "oxide", 0.093)
    for i in range(5):
        p.box((12.137 + i * 0.112, 2.614, 1.618), (0.053, 0.108, 0.352), "steel_blue", 0.023)
    p.bind()
    p.side(
        [(8.257, 1.245), (16.276, 1.078), (16.243, -0.131), (15.918, -0.688), (9.283, -0.737), (8.025, -0.278)],
        2.296,
        "tawny",
    )
    for s in (-1, 1):
        p.box((12.191, s * 1.148, 0.345), (7.705, 0.194, 0.952), "plait", 0.076)
        for j in range(9):
            p.vent(8.908 + j * 0.823, 0.421, 1.245, 0.576, 0.413, s, "oxide")
        for j in range(5):
            p.vent(9.468 + j * 1.366, -0.309, 1.151, 0.764, 0.239, s, "plait")
        p.box((11.018, s * 1.264, 0.348), (4.27, 0.188, 1.168), "oxide", 0.088)
        for j in range(9):
            p.box((9.128 + j * 0.464, s * 1.406, 0.374), (0.241, 0.204, 1.309), "parker", 0.039)
        p.disc(15.859, 1.27 * s, 0.378, 0.181, s)
    for j in range(15):
        p.box((9.153 + j * 0.452, 0, -0.806), (0.264, 1.356, 0.316), "parker", 0.029)
    p.shroud(15.95, 16.818, 0.623, 0.913, "oxide", 0.84)
    p.shroud(15.908, 17.521, 1.482, 0.417, "parker", 0.374, 9)
    p.shroud(17.321, 17.789, 1.482, 0.379, "oxide", 0.311, 8)
    p.muzzle(16.376, 0.511, 17.381)
    p.shroud(19.733, 20.166, 0.596, 0.526, "steel_blue")
    bridge(p, -0.356, 2.427, 3.5518, 15.627, 2.41, 3.60935, True)
    p.reflex(3.662, 2.381, 3.3947)
    full_kit(p, 3.051, 2.374, (3.79944, 3.4872, 3.4046), (2.853, 1.024, 0.798))
    p.skin(out, "bw_acr68", 0.883, (-10.619, 0, -1.455), ratio=4)


def para_stock(p):
    p.side(
        [
            (-3.591, 1.881),
            (-2.516, 1.664),
            (-2.422, -0.103),
            (-3.92, -0.529),
            (-4.213, -0.271),
            (-4.195, 1.534),
        ],
        1.721,
        "oxide",
    )
    p.tube((-3.9, 0.762, -0.541), (-3.9, 0.762, 1.823), 0.339, "parker", 21, bevel=0.054)
    for dz in (-0.441, 0.351, 1.516):
        p.tube((-3.9, 0.762, dz), (-3.9, 0.762, dz + 0.235), 0.384, "steel_blue", 21, bevel=0.039)
    p.shroud(-13.641, -3.861, 1.164, 0.402, "parker")
    p.shroud(-12.932, -5.336, 1.187, 0.629, "night")
    p.shroud(-5.788, -5.361, 1.187, 0.644, "oxide")
    p.shroud(-12.965, -12.508, 1.187, 0.647, "oxide")
    p.ribbon((-12.636, -1.089), (-6.139, -0.62), 0.494, 0.773, "oxide")
    p.tube((-13.613, 0, -1.332), (-5.876, 0, -0.619), 0.366, "parker", 18)
    p.tube((-6.104, 0, -0.643), (-4.032, 0, -0.101), 0.384, "parker", 18)
    p.box((-13.806, 0, -0.633), (0.874, 1.229, 4.582), "oxide", 0.223)
    p.box((-14.134, 0, -0.73), (0.392, 1.377, 4.495), "rubber", 0.102)
    for s in (-1, 1):
        p.ribbon((-13.749, -0.299), (-12.084, 1.398), 0.204, 0.108, "oxide", s * 0.493)
        p.disc(-13.717, s * 0.641, -1.876, 0.175, s)
        p.disc(-13.717, s * 0.649, 0.769, 0.175, s)
        p.disc(-3.351, s * 0.883, 0.542, 0.188, s)
    for j in range(13):
        p.box((-14.344, 0, 1.078 - j * 0.303), (0.112, 1.107, 0.127), "night", 0.027)


def para_frame(p):
    p.side(
        [
            (-3.361, 1.619),
            (-2.955, 1.938),
            (9.341, 1.936),
            (10.376, 1.549),
            (10.02, -0.419),
            (8.362, -0.552),
            (7.995, -0.792),
            (4.471, -0.956),
            (3.421, -0.196),
            (0.451, -0.283),
            (-2.229, -0.704),
            (-3.258, -0.126),
        ],
        1.779,
        "parker",
    )
    p.side(
        [(-2.836, 1.228), (4.065, 0.824), (4.851, 0.152), (3.229, -0.475), (-1.428, -0.716), (-2.76, -0.109)],
        1.814,
        "night",
    )
    p.shroud(-2.684, 9.979, 1.356, 0.787, "steel_blue")
    p.side(
        [(-2.919, 1.496), (-2.464, 2.035), (9.497, 2.035), (9.94, 1.48), (8.242, 0.936), (3.211, 0.937)],
        1.676,
        "oxide",
    )
    p.track(-0.461, 9.36, 2.059, 19)
    p.grip(-1.025, 0.183, key="night")
    p.selector(-0.685, 0.761, 0.943)
    p.well(6.498, -0.636, 3.396, "oxide", "parker", 0.07, 0.129, 2, 4.042)
    for s in (-1, 1):
        p.ribbon((1.41, 0.331), (4.591, 0.388), 0.432, 0.139, "oxide", s * 0.912)
        p.disc(3.535, 0.964 * s, 0.351, 0.246, s, "steel_blue")
        p.disc(3.535, 0.985 * s, 0.351, 0.126, s, "oxide")
        p.disc(-2.131, s * 0.951, 0.038, 0.129, s)
        p.ribbon((4.648, -0.583), (8.116, -0.266), 0.384, 0.104, "steel_blue", s * 0.913)
        for j in range(6):
            p.disc(-1.823 + j * 2.091, s * 0.853, 1.711, 0.097, s, "graphite")
    p.vent(5.89, 1.362, 0.947, 7.754, 0.302, 1, "black")
    p.vent(4.366, 1.109, 0.913, 4.118, 0.725, -1, "oil")
    p.box((4.701, -0.975, 1.068), (3.218, 0.128, 0.597), "steel_blue", 0.055)
    p.box((3.471, -1.054, 1.067), (0.546, 0.067, 0.417), "oil", 0.033)
    p.bind("j_bolt")
    p.box((8.516, 0.991, 1.374), (1.618, 0.252, 0.416), "oxide", 0.057)
    p.tube((8.468, 0.886, 1.364), (8.469, 1.613, 1.366), 0.197, "steel_blue", 16)
    p.tube((8.469, 1.391, 1.366), (8.469, 1.863, 1.366), 0.313, "night", 21, bevel=0.057)
    p.bind()


def para_sights(p):
    p.bind("tag_sight_on")
    x = -1.118
    line = 2.79549
    p.box((x + 0.087, 0, 2.079), (1.691, 1.409, 0.346), "parker", 0.064)
    p.tube((x + 0.043, -0.817, 2.27), (x + 0.043, 0.817, 2.27), 0.21, "oxide", 21)
    p.ring(x, line, 0.417, 0.289, 0.083, "parker", 42)
    p.ring(x - 0.085, line, 0.393, 0.313, 0.017, "oxide", 42)
    p.box((x, 0, 2.378), (0.242, 0.441, 0.289), "parker", 0.055)
    for s in (-1, 1):
        p.ribbon((x + 0.076, 2.184), (x + 0.179, line + 0.163), 0.621, 0.208, "oxide", 0.671 * s)
        p.box((x + 0.173, s * 0.677, line + 0.197), (0.634, 0.21, 0.172), "parker", 0.079)
        p.tube(
            (x - 0.243, s * 0.661, line - 0.094), (x - 0.281, s * 0.661, line - 0.094), 0.069, "paint_dot", 14
        )
    turret(p, x, 0.708, 2.425, 1, 0.203)
    x = 17.423
    p.box((x, 0, 2.081), (1.204, 1.523, 0.291), "parker", 0.043)
    p.tube((x, 0, 2.033), (x, 0, 2.515), 0.263, "oxide", 18, 0.16)
    p.tube((x, 0, 2.432), (x, 0, 3.0682), 0.097, "oxide", 18, 0.064)
    for s in (-1, 1):
        p.ribbon((x, 2.171), (x, 2.699), 0.708, 0.182, "parker", s * 0.532)
        p.tube((x, s * 0.519, 2.658), (x, s * 0.826, 3.461), 0.114, "oxide", 16, 0.077)
        p.disc(x, 0.628 * s, 2.367, 0.157, s, "steel_blue")
    p.bind()


def osw(out):
    p = Action((22.481, 0, 0.745), (2.18, 0, 1.897), (6.485, 0, -0.11), (9.322, 0, 1.152), (4.065, 0, 3.705))
    para_stock(p)
    para_frame(p)
    p.shroud(9.118, 17.584, 1.682, 0.436, "steel_blue", 0.37)
    p.shroud(9.446, 10.43, 0.694, 1.162, "oxide")
    p.box((13.422, 0, 0.692), (6.995, 2.176, 2.203), "night", 0.294)
    p.track(9.667, 16.528, 1.982, 15)
    for s in (-1, 1):
        p.box((13.467, 1.083 * s, 0.626), (6.317, 0.248, 0.917), "oxide", 0.099)
        for j in range(13):
            p.box((10.553 + 0.483 * j, 1.246 * s, 0.632), (0.248, 0.229, 1.138), "parker", 0.044)
        for j in range(7):
            p.vent(10.876 + 0.831 * j, 1.41, 1.096, 0.482, 0.244, s, "oil")
        p.disc(10.413, 1.233 * s, 0.657, 0.161, s)
        p.disc(16.393, 1.228 * s, 0.631, 0.16, s)
        p.tube((13.241, 1.398 * s, 0.203), (13.271, 1.397 * s, 1.106), 0.159, "gunbelt", 12)
    for j in range(15):
        p.box((10.266 + j * 0.43, 0, -0.471), (0.222, 1.422, 0.24), "steel_blue", 0.046)
    p.shroud(16.421, 17.873, 1.083, 0.915, "oxide", 0.861)
    p.shroud(16.744, 18.678, 1.654, 0.418, "steel_blue", 0.386, 9)
    p.muzzle(16.878, 0.499, 18.126)
    p.shroud(20.151, 20.884, 0.745, 0.593, "steel_blue")
    para_sights(p)
    p.reflex(4.106, 2.136, 3.717)
    full_kit(p, 3.611, 2.122, (4.09105, 3.84373, 3.75235), (4.242, 0.722, 1.306))
    p.skin(out, "bw_falauto", 0.841, (-10.913, 0, -1.301), ratio=4)


def ar_sights(p, side_knob, arch, original):
    front = arch
    p.bind("tag_sight_on")
    # Keep both ends of each iron set on the same folding joint. The
    # alternate bridge must fully disappear when a glass is selected.
    field = not side_knob
    commando = field and not original
    shell = "oxide" if commando else "parker"
    if side_knob:
        p.box((1.977, 0, 3.54), (7.658, 1.411, 0.248), "oxide", 0.067)
    else:
        p.box((1.977, 0, 3.493), (7.516, 1.172, 0.214), shell, 0.052)
    for s in (-1, 1):
        p.ribbon((-1.518, 3.626), (-1.183, 4.238), 0.81, 0.354, shell, s * 0.484)
        p.ribbon((-1.358, 4.22), (0.671, 4.437), 0.414, 0.236, shell, s * 0.514)
        p.ribbon((5.741, 3.573), (4.447, 4.327), 0.311, 0.204, "oxide", s * 0.449)
        p.ribbon((-0.931, 4.236), (4.433, 4.334), 0.237, 0.147, "oxide", s * 0.507)
        p.tube((-1.517, s * 0.588, 3.964), (-1.511, s * 0.59, 4.497), 0.177, shell, 18, 0.138)
        if side_knob:
            for j in (1.405, 4.803):
                turret(p, j, 0.653, 3.661, s, 0.207)
    p.ribbon((-0.846, 4.192), (4.523, 4.237), 0.163, 0.976, "night")
    if side_knob:
        # Detachable bridge, stepped elevation drum, separate moving saddle.
        p.box((-1.055, 0, 4.038), (1.953, 1.69, 0.251), "oxide", 0.048)
        p.tube((-1.156, 0, 4.141), (-1.156, 0, 4.359), 0.743, "oxide", 36)
        for k in range(27):
            a = k * tau / 27
            point = (-1.156 + 0.743 * cos(a), 0.743 * sin(a))
            p.tube((*point, 4.162), (*point, 4.337), 0.038, "steel_blue", 7)
        p.box((-0.972, 0, 4.406), (1.718, 1.594, 0.186), "parker", 0.05)
        for s in (-1, 1):
            p.side(
                [
                    (-1.772, 4.403),
                    (-1.737, 5.203),
                    (-1.608, 5.372),
                    (-1.181, 5.369),
                    (-0.247, 4.751),
                    (-0.137, 4.434),
                ],
                0.166,
                "parker",
                s * 0.673,
            )
            p.box((-1.769, s * 0.663, 5.059), (0.042, 0.073, 0.064), "paint_dot", 0.012)
        x = -0.93
        p.tube((x, -0.767, 4.603), (x, 0.775, 4.603), 0.112, "steel_blue", 18)
        for j in range(11):
            p.box(
                (-1.858, (j - 5) * 0.117, 4.413),
                (0.024, 0.022, 0.104 if j % 5 == 0 else 0.058),
                "paint_dot",
                0.004,
            )
        p.box((-1.252, 0, 4.702), (0.457, 0.508, 0.343), "oxide", 0.043)
        p.tube((x, 0, 4.536), (x, 0, 4.781), 0.244, "parker", 16)
        turret(p, x, 0.758, 4.844, -1, 0.366)
        r, inside = 0.383, 0.277
    elif original:
        # Integral long-rifle handle with a narrow, flat flip leaf.
        x = -0.606
        p.box((-0.65, 0, 4.398), (1.884, 1.25, 0.25), "parker", 0.085)
        for s in (-1, 1):
            p.side(
                [
                    (-1.579, 4.376),
                    (-1.558, 4.676),
                    (-1.19, 5.175),
                    (-0.84, 5.279),
                    (-0.426, 5.279),
                    (0.254, 4.545),
                    (0.327, 4.308),
                ],
                0.149,
                "parker",
                s * 0.577,
            )
            p.ribbon((-1.546, 4.68), (-1.102, 5.187), 0.066, 0.106, "steel_blue", s * 0.588)
        p.tube((x, -0.684, 4.689), (x, 0.734, 4.689), 0.128, "parker", 18)
        turret(p, x, 0.65, 4.755, -1, 0.235)
        p.box((x + 0.167, 0, 4.597), (0.848, 0.413, 0.177), "oxide", 0.04)
        p.box((x, 0, 4.73), (0.136, 0.456, 0.343), "oxide", 0.023)
        p.box((-1.233, 0, 4.557), (0.708, 0.479, 0.178), "parker", 0.033)
        r, inside = 0.324, 0.242
    else:
        # The short carbine has a reinforced field leaf. Keep the two
        # broad ears apart so the front post remains visible in motion.
        x = -1.145
        p.box((-1.106, 0, 4.406), (1.653, 1.569, 0.283), "oxide", 0.092)
        for s in (-1, 1):
            p.side(
                [
                    (-1.937, 4.176),
                    (-1.981, 4.947),
                    (-1.821, 5.28),
                    (-1.527, 5.554),
                    (-1.18, 5.593),
                    (-0.743, 5.32),
                    (0.135, 4.569),
                    (0.185, 4.267),
                ],
                0.196,
                "oxide",
                s * 0.695,
            )
            p.ribbon((-1.989, 4.953), (-1.813, 5.275), 0.047, 0.118, "steel_blue", s * 0.697)
            p.tube((-2.001, s * 0.7, 4.891), (-1.84, s * 0.7, 4.891), 0.077, "parker", 16)
            p.tube((-2.006, s * 0.7, 4.891), (-1.923, s * 0.7, 4.891), 0.041, "paint_dot", 12)
        p.box((x + 0.018, 0, 4.692), (0.412, 0.456, 0.396), "oxide", 0.04)
        p.tube((x, -0.845, 4.656), (x, 0.818, 4.656), 0.136, "steel_blue", 17)
        turret(p, x, 0.821, 4.742, -1, 0.211)
        r, inside = 0.451, 0.348
    z = 5.06737 + 0.00293 * x
    p.ring(x, z, r, inside, 0.103, "oxide", 48)
    if not original:
        p.ring(x - 0.106, z, r - 0.021, inside + 0.018, 0.025, "parker", 42)
    p.tube((front - 1.837, 0, 2.18), (front - 1.74, 0, 2.961), 0.297, "parker", 12, 0.245)
    p.ribbon((front - 1.762, 2.845), (front, 4.357), 0.273, 0.537, "oxide")
    p.ribbon((front + 0.288, 2.2), (front + 0.031, 4.273), 0.427, 0.551, "parker")
    p.box((front, 0, 4.243), (0.821, 1.073, 0.238), "parker", 0.052)
    p.tube((front, 0, 4.282), (front, 0, 4.544), 0.197, "oxide", 16, 0.163)
    line = 5.06737 + 0.00293 * front
    p.tube((front, 0, 4.433), (front, 0, line), 0.091, "oxide", 18, 0.069)
    p.box((front - 0.087, 0, line - 0.116), (0.032, 0.088, 0.15), "paint_dot", 0.014)
    for s in (-1, 1):
        p.ribbon((front, 4.306), (front, 4.989), 0.318, 0.153, "oxide", s * 0.364)
        p.tube((front, s * 0.357, 4.93), (front + 0.019, s * 0.611, 5.419), 0.091, "oxide", 14, 0.063)
    p.bind()


def taped(p, x, z, r, width):
    p.shroud(x, x + width, z, r, "gunbelt", r + 0.02, 28)
    for j in range(8):
        p.shroud(x + 0.02 + 0.123 * j, x + 0.069 + 0.123 * j, z, r + 0.023, "gunbelt", r + 0.031, 28)
    for s in (-1, 1):
        p.ribbon((x + 0.15, z - 0.121), (x + width - 0.217, z + 0.083), 0.321, 0.027, "night", s * (r + 0.017))


def retractable(p, short):
    edge = -10.89 if short else -12.831
    p.shroud(edge + 1.062, -1.781, 2.228, 0.693, "oxide")
    p.shroud(-2.906, -2.116, 2.228, 0.886, "steel_blue")
    p.shroud(-3.248, -2.977, 2.228, 0.821, "parker")
    p.box((-4.279, 0, 1.54), (4.333, 0.741, 0.412), "parker", 0.079)
    p.shroud(edge + 0.132, edge + 6.195, 2.252, 0.837, "night")
    p.ribbon((edge + 0.553, -1.963), (edge + 5.623, 1.693), 0.667, 1.267, "night")
    p.box((edge + 2.996, 0, 1.258), (5.951, 1.294, 0.814), "night", 0.074)
    p.ribbon((edge + 4.384, 1.321), (edge + 4.238, -0.258), 0.583, 1.456, "night")
    p.ribbon((edge + 3.718, -0.152), (edge + 5.741, 0.177), 0.234, 1.28, "oxide")
    p.ribbon((edge + 0.032, 2.877), (edge + 0.367, -2.273), 0.528, 1.417, "night")
    p.box((edge + 0.149, 0, 0.331), (0.349, 1.501, 5.024), "oxide", 0.149)
    if not short:
        p.side(
            [(edge + 0.421, 1.636), (edge + 4.805, 1.68), (edge + 3.384, 0.692), (edge + 0.682, -1.211)],
            1.303,
            "night",
        )
        for s in (-1, 1):
            p.ribbon((edge + 0.792, -0.719), (edge + 3.546, 0.914), 0.221, 0.133, "parker", s * 0.654)
            p.vent(edge + 1.359, 0.208, 0.651, 0.923, 0.243, s, "oil")
    else:
        taped(p, edge + 1.191, 2.252, 0.859, 1.061)
    for s in (-1, 1):
        p.disc(edge + 4.333, 0.727 * s, 1.102, 0.155, s, "oxide")
        p.disc(edge + 0.788, 0.861 * s, 2.181, 0.194, s, "parker")
    for j in range(15):
        p.box((edge - 0.016, 0, 2.572 - j * 0.309), (0.146, 1.376, 0.093), "rubber", 0.029)


def smooth_butt(p):
    p.side(
        [
            (-14.862, 3.033),
            (-2.467, 3.106),
            (-2.151, 2.536),
            (-2.386, 1.234),
            (-4.213, 0.678),
            (-6.144, 0.386),
            (-12.841, -2.115),
            (-14.491, -2.312),
        ],
        1.748,
        "night",
    )
    p.shroud(-14.472, -2.378, 2.493, 0.863, "night", 0.747)
    Service.stock(p, -15.177, 3.241, -2.391, 1.804, "oxide")
    p.ribbon((-13.831, -1.974), (-5.336, 0.852), 0.466, 1.751, "night")
    p.shroud(-3.393, -2.03, 2.281, 0.897, "oxide")
    p.box((-13.446, 0, -2.287), (1.142, 0.374, 0.219), "parker", 0.077)
    for s in (-1, 1):
        p.ribbon((-14.166, 2.339), (-3.782, 2.458), 0.093, 0.055, "parker", s * 0.864)
        p.disc(-13.771, s * 0.896, -1.317, 0.136, s)


def triangle_guard(p, front):
    # A rounded triangle in section with a continuous tapered ridge.
    def row(x, scale):
        return [
            (x, y * scale, 2.142 + z * scale)
            for y, z in (
                (-0.334, 1.37),
                (-0.137, 1.448),
                (0.162, 1.448),
                (0.334, 1.37),
                (0.937, 0.217),
                (1.202, -0.379),
                (1.218, -0.74),
                (0.916, -1.054),
                (0.421, -1.19),
                (0, -1.211),
                (-0.421, -1.19),
                (-0.916, -1.054),
                (-1.218, -0.74),
                (-1.202, -0.379),
                (-0.937, 0.217),
            )
        ]

    p.solid(
        [row(7.172, 1.111), row(7.526, 1.117), row(front - 0.727, 0.753), row(front - 0.394, 0.727)],
        "night",
        True,
    )
    p.shroud(6.956, 7.596, 2.201, 1.513, "oxide", 1.413)
    for s in (-1, 1):
        p.ribbon((7.559, 1.131), (front - 0.409, 1.472), 0.161, 0.111, "parker", 0.766 * s)
        for j in range(11):
            x = 8.037 + j * 1.044
            z = 3.665 - j * 0.044
            p.box((x, 0.187 * s, z), (0.596, 0.197, 0.088), "oxide", 0.027)
            p.box((x, 0.188 * s, z + 0.026), (0.426, 0.115, 0.096), "oil", 0.024)
    p.shroud(front - 1.621, front - 0.903, 2.247, 0.872, "oxide", 0.837)


def round_guard(p, front, short):
    start = 7.562
    end = front - 1.149
    p.shroud(6.614, 7.443, 2.264, 1.332, "oxide", 1.194)
    p.shroud(7.124, 7.628, 2.264, 1.277, "parker", 1.37)
    p.shroud(7.529, end, 2.22, 1.229, "night", 1.09)
    p.shroud(end - 0.213, end + 0.241, 2.22, 1.161, "oxide", 1.062)
    for j in range(7 if short else 10):
        f = j / (6 if short else 9)
        x = start + 0.264 + f * (end - start - 0.593)
        r = 1.35 - 0.111 * f
        p.shroud(x, x + 0.172, 2.22, r, "night", r - 0.033, 26)
        y = 2.22 + r - 0.113
        p.box((x + 0.274, 0, y), (0.277, 0.521, 0.096), "oxide", 0.033)
        p.box((x + 0.275, 0, y + 0.04), (0.183, 0.366, 0.069), "oil", 0.026)
    for s in (-1, 1):
        p.ribbon((start, 2.224), (end, 2.218), 0.162, 0.172, "night", s * 1.196)
    if short:
        taped(p, 8.977, 2.211, 1.366, 1.161)
        taped(p, end - 1.851, 2.217, 1.298, 1.242)


def classic_ar(out, key):
    short = key == "bw_m4commando"
    long = key == "bw_m16classic"
    p = Carbine(28.433 if long else (20.693 if short else 23.88), 2.267)
    front = 20.314 if long else (14.717 if short else 16.344)
    p.receiver(-0.447, 3.319, 0.814, "parker", "oxide")
    p.catches(4.167, 2.257, 0.861, under=True)
    p.box((2.061, 0, 3.318), (7.837, 1.353, 0.304), "parker", 0.06)
    p.track(-1.458, 5.742, 3.484, 16)
    p.box((6.31, 0, 2.823), (1.487, 1.134, 0.756), "oxide", 0.081)
    for s in (-1, 1):
        p.disc(0.828, 0.861 * s, 1.862, 0.343, s, "steel_blue")
        p.disc(0.828, 0.885 * s, 1.862, 0.272, s, "oxide")
        p.disc(1.879, 0.838 * s, 1.461, 0.097, s, "oil")
        p.disc(6.045, 0.902 * s, 1.216, 0.127, s, "oxide")
        p.ribbon((3.168, 0.814), (5.406, 0.964), 0.137, 0.061, "steel_blue", 0.862 * s)
        p.box((2.115, 0.833 * s, 1.491), (0.984, 0.133, 0.469), "parker", 0.045)
        for j in range(3):
            p.ribbon((0.016 + j * 0.237, 1.201), (0.072 + j * 0.234, 1.402), 0.088, 0.029, "oxide", s * 0.824)
    p.tube((1.439, -0.618, 2.331), (0.253, -1.536, 2.322), 0.298, "oxide", 16, 0.243)
    p.tube((0.408, -1.4, 2.312), (0.143, -1.626, 2.313), 0.371, "parker", 21)
    p.well(4.409, -0.546, 2.945, "parker" if long else "oxide", "steel_blue", 0.191, 0.956, 3, 4.274)
    if short:
        p.bind("tag_clip")
        p.ribbon((3.726, -3.626), (6.829, -3.312), 0.897, 1.211, "gunbelt")
        p.ribbon((3.844, -4.191), (6.962, -3.872), 0.213, 1.244, "gunbelt")
        p.bind()
    if long:
        smooth_butt(p)
        triangle_guard(p, front)
    else:
        retractable(p, short)
        round_guard(p, front, short)
    if short:
        # A fabric sleeve follows the narrow extension, including the
        # edge at the rear of the receiver that stays in the first person view.
        taped(p, -4.862, 2.218, 0.836, 1.121)
        for j in range(3):
            p.ribbon((-4.626 + j * 0.237, 2.563), (-4.489 + j * 0.237, 2.759), 0.131, 0.031, "gunbelt", 0.703)
    if not long:
        p.tube((-1.977, -1.27, 3.051), (-1.973, 1.286, 3.053), 0.132, "oxide", 12)
        p.ribbon((-1.999, 3.088), (-1.836, 3.36), 0.235, 0.414, "parker", 1.229)
        if not short:
            p.box((-1.913, 1.293, 3.112), (0.372, 0.64, 0.284), "oxide", 0.067)
            for j in range(6):
                p.box((-2.116, 1.134 + j * 0.087, 3.16), (0.053, 0.038, 0.159), "steel_blue", 0.011)
    ar_sights(p, not short and not long, front, long)
    p.shroud(front - 1.841, front + 1.156, p.bore, 0.624, "oxide", 0.498)
    for j in (-1.68, 0.189):
        p.shroud(front + j - 0.233, front + j + 0.241, p.bore, 0.731, "steel_blue")
        p.box((front + j, 0, 1.542), (0.343, 0.367, 0.437), "oxide", 0.052)
    if short:
        p.shroud(15.069, 16.658, p.bore, 0.469, "oxide")
        p.shroud(16.219, 16.668, p.bore, 0.609, "parker")
        p.shroud(16.656, 17.063, p.bore, 0.636, "steel_blue", 0.789)
        p.shroud(17.022, p.tip - 0.372, p.bore, 0.747, "oxide")
        p.breech(p.tip - 0.415, p.tip, 0, p.bore, 0.747, 0.26, "parker", 28)
        for j in range(8):
            y = 0.754 * sin(tau * j / 8)
            z = p.bore + 0.754 * cos(tau * j / 8)
            p.tube((p.tip - 1.456, y, z), (p.tip - 0.374, y, z), 0.086, "oil", 12)
        p.quiet(p.tip, p.bore)
    else:
        p.muzzle(front + 0.363, 0.445, front + 1.41)
        if not long:
            p.shroud(18.241, 19.273, p.bore, 0.543, "oxide")
            p.shroud(19.893, 21.736, p.bore, 0.552, "oxide")
    p.reflex(4.007, 3.583, 5.13375)
    if short:
        full_kit(p, 3.886, 3.594, (5.51585, 5.29785, 5.15995), (3.808, 0.625, 2.345))
    p.skin(out, key, 0.851 if short else 0.829, (-10.869, 0, -1.448), ratio=4)


def commando(out):
    classic_ar(out, "bw_m4commando")


def m4(out):
    classic_ar(out, "bw_m4classic")


def m16(out):
    classic_ar(out, "bw_m16classic")


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--") + 1])
    acr(target)
    osw(target)
    commando(target)
    m4(target)
    m16(target)
