"""Short-stroke carbines with separate small- and large-frame bodies."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_service_rifles import Carbine, Service, FINISH  # noqa: E402
from arsenal_mounts import full_kit  # noqa: E402

FINISH.update(
    {
        "tanned": ((0.248, 0.177, 0.095), 0.342, 0.464),
        "loam": ((0.169, 0.119, 0.062), 0.255, 0.537),
        "marl": ((0.131, 0.103, 0.071), 0.158, 0.659),
        "river": ((0.086, 0.096, 0.093), 0.425, 0.409),
        "clasp": ((0.054, 0.051, 0.041), 0.212, 0.592),
        "deck": ((0.188, 0.164, 0.129), 0.618, 0.419),
    }
)


def folding_stock(p, big):
    body, shoe = ("loam", "marl") if big else ("carbon", "graphite")
    rear = -13.673 if big else -12.64
    p.side(
        [(-3.194, 2.994), (-2.499, 2.962), (-1.567, 2.777), (-1.6, 0.307), (-2.89, 0.025), (-3.266, 0.323)],
        2.013,
        shoe,
    )
    for i in range(3):
        z = 0.161 + 0.927 * i
        p.tube(
            (-2.432, 0.929, z),
            (-2.432, 0.929, z + 0.904),
            0.314,
            "blacked" if i == 1 else body,
            16,
            bevel=0.047,
        )
    p.tube((-2.432, 0.929, 0.232), (-2.432, 0.929, 2.984), 0.161, "magwell", 14, bevel=0.032)
    p.side(
        [
            (-9.624, 2.61),
            (-8.14, 2.857),
            (-3.117, 2.868),
            (-2.79, 2.525),
            (-2.87, 0.229),
            (-4.77, -0.098),
            (-8.737, -0.163),
            (-9.197, 0.242),
        ],
        1.932,
        body,
    )
    p.side(
        [(-9.356, 2.107), (-8.223, 3.151), (-5.279, 3.192), (-3.877, 2.916), (-3.735, 2.579), (-4.326, 1.976)],
        2.137,
        shoe,
    )
    p.side(
        [
            (rear + 0.38, 2.562),
            (-8.91, 2.588),
            (-9.011, 0.233),
            (-9.652, -0.021),
            (-11.318, -0.133),
            (rear + 1.746, -2.588),
            (rear + 0.879, -2.763),
            (rear - 0.092, 1.245),
        ],
        1.637,
        body,
    )
    p.side(
        [
            (rear - 0.071, 2.622),
            (rear + 0.579, 2.544),
            (rear + 1.444, -2.843),
            (rear + 0.911, -2.936),
            (rear + 0.528, -2.313),
            (rear - 0.282, 1.839),
        ],
        1.967,
        "rubber",
    )
    for i in range(12):
        p.box((rear - 0.159 + i * 0.073, 0, 1.843 - i * 0.36), (0.154, 2.008, 0.114), "carbon", 0.032)
    for s in (-1, 1):
        if s < 0:
            p.disc(-2.423, -1.022, 1.486, 0.437, -1, "graphite")
        p.box((-5.973, s * 0.947, 1.006), (4.572, 0.119, 1.342), shoe, 0.054)
        p.box((-5.891, s * 1.012, 0.936), (3.849, 0.046, 0.255), "clasp", 0.021)
        p.disc(-8.279, 1.03 * s, 0.849, 0.279, s, "graphite")
        p.disc(-3.501, 1.009 * s, 1.078, 0.194, s, "blacked")
        p.ribbon((rear + 1.094, 1.938), (-9.44, 1.935), 0.272, 0.097, "clasp", 0.82 * s)
        p.ribbon((rear + 2.023, 0.392), (-9.543, 0.761), 0.129, 0.097, "river", 0.82 * s)
        p.disc(rear + 1.611, s * 0.839, -0.55, 0.218, s, "graphite")
        for i in range(4):
            p.box((-7.78 + i * 0.734, 1.041 * s, 0.924), (0.232, 0.062, 0.105), "dark", 0.023)
    p.box((-8.347, 0, -0.196), (1.541, 1.519, 0.311), "carbon", 0.111)


def magazine(p, big):
    if big:
        p.well(4.347, -0.779, 3.492, "magwell", "brushed", 0.03, 0.168, 2, 4.418)
    else:
        p.well(4.328, -0.421, 2.836, "graphite", "river", 0.243, 0.828, 4, 4.097)


def chassis(p, big):
    # The upper runs continuously into the handguard. Keep the receiver's
    # heel, the ejection port and the catch registered to the SCAR hand set.
    upper, lower, pin = ("tanned", "loam", "deck") if big else ("river", "clasp", "graphite")
    a, b = (2.443, 6.32) if big else (2.711, 5.963)
    v = -0.779 if big else -0.421
    front = 17.882 if big else 15.812
    p.side(
        [
            (-1.772, 1.336),
            (7.412, 1.31),
            (7.336, 0.326),
            (b + 0.262, 0.123),
            (b, v - 0.072),
            (a, v - 0.072),
            (a - 0.212, -0.021),
            (-2.082, -0.087),
            (-2.174, 0.642),
        ],
        1.882,
        lower,
    )
    p.box(((a + b) / 2, 0, (v + 1.084) / 2), (b - a, 2.033, 1.084 - v), lower, 0.098)
    p.box(((a + b) / 2, 0, v + 0.021), (b - a + 0.176, 2.141, 0.249), pin, 0.086)
    Service.handle(p, lower, "rubber", 4.416, 0.269, stops=9)
    p.selector(-0.621, 0.688, 0.977)
    p.side(
        [
            (-1.987, 2.636),
            (-1.627, 3.051),
            (front - 0.348, 3.051),
            (front, 2.78),
            (front - 0.051, 0.674),
            (7.132, 0.694),
            (6.843, 0.939),
            (-1.897, 0.981),
        ],
        2.007,
        upper,
    )
    p.box(((front - 2.014) * 0.5, 0, 2.746), (front + 1.936, 1.787, 0.737), upper, 0.137)
    p.track(-1.869, front - 0.124, 3.172, 42 if big else 36)
    for s in (-1, 1):
        p.box(((front - 2.002) * 0.5, 1.007 * s, 2.882), (front + 1.789, 0.073, 0.141), pin, 0.027)
        p.box((4.08, 0.998 * s, 1.113), (11.64, 0.086, 0.211), pin, 0.028)
        p.vent(9.092, 2.44, 1.055, 5.984, 0.315, s, "carbon")
        p.box((9.622, s * 1.126, 2.422), (2.633, 0.107, 0.194), "magwell", 0.036)
        p.side(
            [
                (a + 0.266, v + 0.236),
                (b - 0.321, v + 0.221),
                (b - 0.189, 0.693),
                (a + 0.721, 0.817),
                (a + 0.24, 0.558),
            ],
            0.068,
            upper,
            s * 1.012,
        )
        p.disc(1.945, s * 0.93, 0.696, 0.228, s, "carbon")
        p.disc(-1.557, s * 1.022, 1.525, 0.189, s)
        p.disc(3.094, s * 1.014, 0.525, 0.189, s, "blacked")
        p.disc(6.78, s * 1.019, 0.996, 0.181, s)
        p.disc(9.095, s * 1.013, 1.657, 0.185, s)
        p.disc(10.075, s * 1.013, 1.657, 0.185, s)
        for i in range(6):
            x = front - 3.338 + i * 0.481
            p.ribbon((x - 0.133, 1.884), (x + 0.144, 2.632), 0.288, 0.057, "magwell", 1.034 * s)
            p.ribbon((x - 0.119, 1.955), (x + 0.096, 2.584), 0.132, 0.038, "black", 1.072 * s)
    p.vent(4.022, 2.184, 1.051, 3.208, 0.827, -1, "graphite")
    p.box((3.912, -1.119, 2.236), (2.541, 0.061, 0.496), "ash", 0.028)
    p.ribbon((1.608, 1.902), (2.498, 2.137), 0.717, 0.315, upper, -1.071)
    p.vent(2.07, 2.387, 1.046, 6.674, 0.311, 1, "graphite")
    p.bind("j_reload")
    p.tube((8.151, 0.611, 2.453), (8.192, 2.056, 2.433), 0.165, "graphite", 16)
    p.tube((8.177, 1.397, 2.451), (8.182, 2.262, 2.436), 0.239, "blacked", 16, bevel=0.049)
    p.bind()
    return front


def scar(out, big):
    p = Carbine(24.269 if big else 22.354, 1.533, "scar")
    folding_stock(p, big)
    front = chassis(p, big)
    magazine(p, big)
    length = front - 9.141
    pad = "marl" if big else "graphite"
    p.box((front - length * 0.5, 0, 0.643), (length, 2.035, 1.164), pad, 0.174)
    for s in (-1, 1):
        p.box((front - length * 0.5, s * 1.072, 0.978), (length, 0.196, 1.075), "carbon", 0.092)
        for t in range(int(length * 2.114)):
            p.box((front - 0.254 - t * 0.463, s * 1.162, 0.964), (0.283, 0.211, 1.277), "blacked", 0.056)
        p.disc(front - 0.366, 1.233 * s, 0.923, 0.189, s)
        p.disc(9.573, 1.233 * s, 0.923, 0.189, s)
        if big:
            p.box((13.386, 1.274 * s, 0.867), (4.757, 0.273, 1.427), "marl", 0.101)
            for i in range(8):
                p.box((11.506 + i * 0.527, s * 1.401, 0.892), (0.282, 0.122, 1.323), "loam", 0.046)
    for t in range(int(length * 2.013)):
        p.box((front - 0.283 - t * 0.486, 0, 0.082), (0.278, 1.35, 0.248), "graphite", 0.049)
    p.shroud(front - 0.519, front + 1.049, p.bore, 0.831, "carbon")
    p.shroud(front + 0.814, front + 1.338, p.bore, 0.896, "graphite")
    p.muzzle(front + 0.926, 0.531 if big else 0.464, front + 1.63)
    p.shroud(front - 0.474, front + 1.235, 2.342, 0.414, "blacked")
    p.shroud(front + 1.186, front + 1.743, 2.342, 0.365, "phosphate", n=8)
    p.bridge(
        -0.132 if big else -0.496,
        3.239,
        front + 0.16,
        2.763,
        4.457,
        3.217,
        hood=0.622 if big else 0.701,
        family="cm901",
    )
    full_kit(p, 3.438, 3.186, (4.67955, 4.45665, 4.34), (2.342, 0.777, 1.701))
    p.skin(out, "bw_scar30" if big else "bw_scar556", 0.833, (-10.633, 0, -1.685), ratio=4)


if __name__ == "__main__":
    target = Path(sys.argv[sys.argv.index("--") + 1])
    scar(target, False)
    scar(target, True)
