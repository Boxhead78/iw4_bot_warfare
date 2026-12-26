"""Original compact automatic silhouettes and sight fittings for IW4."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_vintage import Vintage  # noqa: E402


class Compact(Vintage):
    def notch(self, rear, top, height, notch=0.246):
        self.bind("tag_sight_on")
        self.box((rear+0.082, 0, top), (1.468, 1.468, 0.294), "deep", 0.094)
        self.tube((rear, -0.84, top+0.131), (rear, 0.84, top+0.131), 0.156,
                  "machined", 18, bevel=0.027)
        self.box((rear, 0, height-0.371), (0.464, 1.315, 0.331), "deep", 0.042)
        for side in (-1, 1):
            center = notch*0.5+0.355
            self.box((rear, side*center, height-0.207), (0.276, 0.71-notch, 0.418),
                     "blued", 0.045)
            self.box((rear-0.138, side*(notch+0.157), height-0.103), (0.03, 0.127, 0.072),
                     "mark", 0.011)
            self.disc(rear, side*0.831, top+0.131, 0.084, side)
            self.box((rear+0.127, side*0.687, top+0.176), (0.946, 0.143, 0.404),
                     "oil", 0.053)
        self.bind()

    def cap(self, front, top, height, w=0.394):
        self.bind("tag_sight_on")
        self.box((front, 0, top), (0.966, 1.017, 0.285), "oil", 0.054)
        for side in (-1, 1):
            self.ribbon((front-0.08, top+0.057), (front+0.081, height+0.257),
                        0.394, 0.136, "blued", w*side)
            self.ribbon((front-0.05, top+0.112), (front+0.29, height+0.073),
                        0.378, 0.132, "slate", w*side)
        self.tube((front, 0, top), (front, 0, height), 0.154, "black", 14, 0.047)
        self.tube((front-0.037, 0, height-0.059), (front-0.079, 0, height-0.059), 0.045, "light", 12)
        self.bind()


def skorpion(out):
    """Folded wire frame with the small twin cocking knobs and a curved clip."""
    p = Compact()
    p.hands((12.923, 0, 3.124), (3.071, 0, 3.929), (4.71, 0, 0.47), "j_reload",
            (9.217, 0, 3.458), (5.073, 0, 5.438))
    # Rounded heel, walnut side cheeks and a light stamped trigger guard.
    p.grip(-1.026, 0.04, key="brunette")
    for s in (-1, 1):
        p.side([(-1.514, 0.037), (-0.523, -0.011), (-1.451, -3.482),
                (-1.707, -3.939), (-2.487, -3.939), (-2.69, -3.716), (-1.936, -0.341)],
               0.247, "oak", s*0.633)
        p.disc(-1.521, s*0.759, -1.368, 0.146, s, "alloy")
        for i in range(6):
            p.ribbon((-2.252-i*0.048, -2.476-i*0.192), (-1.354-i*0.047, -2.331-i*0.192),
                     0.049, 0.046, "walnut", s*0.763)
    p.box((-2.149, 0, -4.024), (2.132, 1.66, 0.403), "walnut", 0.164)
    p.side([(-3.23, 1.994), (10.45, 1.976), (10.23, 1.008), (6.987, 0.4),
            (5.291, 0.156), (2.487, -0.079), (1.312, -0.092), (0.356, 0.087),
            (-0.584, -0.063), (-1.976, -0.452), (-2.783, 0.192)], 1.475, "oil")
    p.box((4.674, 0, 0.422), (3.373, 1.635, 1.992), "deep", 0.129)
    p.box((4.666, 0, -0.439), (3.484, 1.694, 0.35), "oil", 0.067)
    p.well(4.619, -0.451, 2.812, "slate", "deep", 0.487, 1.201, ribs=3, h=4.425)
    p.selector(-0.233, 0.623, 0.743)
    p.box((3.749, 0, 2.196), (13.688, 1.836, 1.986), "blued", 0.212)
    p.box((3.921, 0, 3.061), (13.383, 1.892, 1.317), "oil", 0.288)
    start = len(p.vertices)
    p.shroud(-3.089, 1.828, 3.106, 0.924, "slate", n=32)
    p.box((-2.763, 0, 2.519), (0.616, 1.943, 2.835), "deep", 0.186)
    p.density[start:] = [4.454 for _ in p.density[start:]]
    p.shroud(1.812, 10.557, 3.102, 0.919, "slate")
    p.box((9.802, 0, 2.188), (1.827, 1.995, 2.148), "oil", 0.194)
    p.box((3.074, 0, 3.979), (2.807, 0.941, 0.195), "deep", 0.082)
    p.box((3.089, 0, 4.053), (2.358, 0.618, 0.061), "black", 0.023)
    p.box((2.844, 0, 4.086), (1.786, 0.471, 0.045), "alloy", 0.016)
    for s in (-1, 1):
        p.box((3.704, s*0.931, 1.933), (13.23, 0.119, 0.192), "deep", 0.045)
        p.box((3.689, s*0.969, 1.923), (12.952, 0.074, 0.055), "blued", 0.018)
        p.box((2.932, s*0.921, 3.102), (8.061, 0.097, 0.617), "deep", 0.042)
        p.box((2.981, s*0.971, 3.102), (7.717, 0.041, 0.324), "black", 0.014)
        p.box((3.186, s*0.999, 3.081), (6.85, 0.033, 0.187), "alloy", 0.014)
        p.box((4.823, s*0.812, 0.689), (2.38, 0.107, 0.813), "slate", 0.049)
        for x,z in ((-2.117, 1.725), (-0.266, 1.658), (6.802, 1.705), (9.841, 1.755)):
            p.disc(x, 0.934*s, z, 0.158, s)
        p.disc(2.545, 0.762*s, 0.69, 0.224, s, "deep")
        for i in range(9):
            p.ribbon((1.466+0.193*i, 1.339), (1.545+0.193*i, 1.581),
                     0.081, 0.049, "deep", 0.926*s)
        p.bind("j_reload")
        p.tube((5.984, 0.783*s, 3.096), (5.984, 1.658*s, 3.096), 0.142, "oil", 16)
        p.tube((5.984, 1.198*s, 3.096), (5.984, 1.583*s, 3.096), 0.385,
               "blued", 26, bevel=0.033)
        for i in range(6):
            p.disc(5.984, (1.174+i*0.079)*s, 3.096, 0.408, s, "oil")
        p.disc(5.984, 1.597*s, 3.096, 0.147, s, "deep")
        p.bind()
    # Wire frame wraps the back, runs above the ejection opening and
    # returns on either side. The two sight planes remain unobstructed.
    start = len(p.vertices)
    p.box((-3.219, 0, 2.469), (0.679, 1.276, 1.893), "oil", 0.131)
    p.box((-3.073, 0, 3.327), (0.387, 1.826, 1.181), "deep", 0.175)
    p.shroud(-3.334, -2.937, 3.31, 0.762, "blued", n=32)
    p.shroud(-3.361, -3.217, 3.303, 0.638, "deep", n=32)
    p.shroud(-3.387, -3.336, 3.297, 0.493, "oil", n=32)
    p.box((-3.578, 0, 2.44), (0.119, 1.091, 1.653), "deep", 0.059)
    p.box((-3.634, 0, 2.376), (0.118, 0.894, 1.314), "slate", 0.057)
    p.shroud(-3.716, -3.609, 2.695, 0.268, "oil")
    p.shroud(-3.747, -3.701, 2.695, 0.157, "black", n=8)
    for k in range(5):
        p.box((-3.684, 0, 1.868+0.103*k), (0.088, 0.716, 0.046), "deep", 0.016)
    for s in (-1, 1):
        p.box((-3.094, 0.633*s, 3.642), (0.369, 0.175, 0.591), "oil", 0.072)
        p.box((-3.157, 0.524*s, 3.75), (0.339, 0.169, 0.324), "slate", 0.056)
    p.density[start:] = [5.07 for _ in p.density[start:]]
    p.tube((-3.263, -1.014, 3.131), (-3.263, 1.014, 3.131), 0.291, "slate", 22, bevel=0.048)
    for side in (-1, 1):
        p.disc(-3.255, 0.989*side, 3.129, 0.216, side, "oil")
        path = [(-3.264, side*0.881, 3.113), (-2.942, side*1.061, 3.872),
                (-2.523, side*1.022, 4.044), (8.693, side*0.757, 4.04),
                (9.291, side*0.922, 3.96), (10.202, side*1.047, 3.669),
                (10.949, side*1.18, 3.304), (11.229, side*1.128, 2.763),
                (11.231, side*0.962, 2.336), (11.008, side*0.495, 2.005), (10.937, 0, 1.982)]
        p.cable(path, 0.107, "blued")
        for v in path[1:-1]:
            p.tube((v[0]-0.044, v[1], v[2]), (v[0]+0.044, v[1], v[2]), 0.113, "oil", 12)
    p.shroud(10.474, 11.252, 3.124, 0.779, "oil")
    p.shroud(11.203, 11.607, 3.124, 0.564, "deep")
    p.shroud(11.54, 11.937, 3.124, 0.46, "machined")
    p.breech(11.882, 12.937, 0, 3.124, 0.474, 0.247, "blued", 24)
    p.quiet(12.929, 3.124)
    p.notch(0.411, 4.161, 4.846)
    p.cap(9.43, 4.081, 4.906)
    p.reflex(5.074, 4.089, 5.441)
    p.skin(out, "bw_skorpion", 0.968, (-10.408, 0, -1.765))


if __name__ == "__main__":
    skorpion(Path(sys.argv[sys.argv.index("--")+1]))
