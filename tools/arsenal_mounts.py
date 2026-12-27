"""Independent, articulated sight bodies in the weapon's actual aiming space."""

from math import cos, sin, tau


def bracket(p, x, base, z, tag, length, span):
    p.socket(tag, (x, 0, base))
    p.bind(tag)
    p.optional = p.optional | {tag}
    p.box((x, 0, base + 0.126), (length, span, 0.327), "carbon", 0.08)
    p.box(
        (x, 0, 0.5 * (base + 0.118 + z)),
        (0.882 * length, 0.932 * span, max(0.084, z - base - 0.118)),
        "phosphate",
        0.074,
    )
    for s in (-1, 1):
        p.box((x, s * (span * 0.5 - 0.057), base + 0.036), (length * 0.95, 0.224, 0.267), "graphite", 0.044)
        for t in (-1, 1):
            p.disc(x + t * 0.338 * length, s * (span * 0.5 + 0.039), base + 0.138, 0.115, s, "alloy")


def visor(p, x, z, depth, width, height, radius, gauge, key, bevel=0.016):
    """Rounded, beveled frame with a true opening, in the local sight plane."""

    def loop(at, inset):
        points = []
        for i, (y, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(7):
                a = tau * (i + j / 6) / 4
                points.append(
                    (
                        at,
                        (width - radius) * y + (radius - inset) * cos(a),
                        z + (height - radius) * v + (radius - inset) * sin(a),
                    )
                )
        return points

    right = x + depth / 2
    left = x - depth / 2
    p.solid(
        [
            loop(left + bevel, 0),
            loop(right - bevel, 0),
            loop(right, bevel),
            loop(right, gauge - bevel),
            loop(right - bevel, gauge),
            loop(left + bevel, gauge),
            loop(left, gauge - bevel),
            loop(left, bevel),
            loop(left + bevel, 0),
        ],
        key,
        True,
        False,
    )


def hologram(p, x, seat, z):
    bracket(p, x, seat, z - 0.664, "tag_eotech", 3.594, 1.497)
    p.box((x + 1.027, 0, seat + 0.402), (1.602, 1.562, 0.69), "phosphate", 0.135)
    p.box((x + 1.86, 0, seat + 0.424), (0.24, 1.59, 0.746), "rubber", 0.084)
    p.box((x - 0.48, 0, z - 1.014), (2.332, 1.525, 0.827), "blued", 0.123)
    # The retaining shroud is separate from the rubber seal.
    marker = len(p.density)
    visor(p, x - 0.528, z, 1.31, 0.793, 0.731, 0.312, 0.095, "ash")
    visor(p, x - 0.568, z, 0.993, 0.707, 0.645, 0.234, 0.114, "black")
    visor(p, x - 0.997, z, 0.098, 0.694, 0.632, 0.221, 0.092, "rubber")
    p.box((x - 1.602, 0, z - 1.012), (0.119, 1.312, 0.73), "blacked", 0.054)
    for s in (-1, 1):
        p.box((x - 0.519, s * 0.763, z - 0.901), (1.36, 0.137, 0.878), "ash", 0.051)
        p.screw(x - 0.39, s * 0.834, z - 0.883, 0.139, s)
        for t in (-1, 1):
            y, d = s * 0.521, z - 1.019 + t * 0.239
            p.tube((x - 1.694, y, d), (x - 1.641, y, d), 0.076, "silver", 10, bevel=0.014)
            p.tube((x - 1.705, y, d), (x - 1.691, y, d), 0.042, "dark", 6)
        p.box((x - 1.699, s * 0.301, z - 1.041), (0.093, 0.265, 0.221), "rubber", 0.035)
        p.box((x - 1.751, s * 0.301, z - 1.041), (0.012, 0.139, 0.028), "silver")
        if s > 0:
            p.box((x - 1.751, s * 0.301, z - 1.041), (0.012, 0.028, 0.139), "silver")
    p.tube((x - 1.746, 0, z - 0.843), (x - 1.641, 0, z - 0.843), 0.116, "carbon", 18, bevel=0.022)
    p.tube((x - 1.762, 0, z - 0.843), (x - 1.728, 0, z - 0.843), 0.074, "alloy", 14, bevel=0.012)
    p.box((x - 1.671, 0, z - 1.272), (0.198, 0.573, 0.135), "carbon", 0.045)
    p.density[marker:] = [v * 1.63 for v in p.density[marker:]]
    p.windows.append(("tag_eotech", "mtl_weapon_red_dot3", (x - 0.615, 0.003, z + 0.007), 1.308, 1.308))
    p.bind()


def glass(p, x, seat, z, thermal=False):
    tag = "tag_thermal_scope" if thermal else "tag_acog_2"
    bracket(p, x, seat, z - (0.442 if thermal else 0.819), tag, 3.8 if thermal else 3.296, 1.521)
    # The scene stays visible through the annular sight. The thermal overlay
    # takes over in settled ADS, including the native EMP presentation.
    if thermal:
        p.shroud(x - 3.13, x + 3.46, z, 0.927, "carbon")
        p.shroud(x - 0.87, x + 1.74, z, 1.081, "rubber")
        p.shroud(x + 1.568, x + 3.322, z, 1.147, "graphite")
        p.shroud(x - 3.474, x - 2.041, z, 1.01, "rubber")
        p.shroud(x - 3.504, x - 3.382, z, 0.796, "dark")
        for t in range(5):
            p.shroud(x - 3.469 + t * 0.231, x - 3.368 + t * 0.231, z, 1.063, "phosphate")
        p.box((x + 0.161, 0, z + 0.875), (2.19, 1.498, 0.711), "graphite", 0.174)
        for i in range(4):
            p.box((x - 0.548 + 0.475 * i, 0, z + 1.235), (0.277, 0.632, 0.075), "carbon", 0.037)
    else:
        # Recess the bracket and both caps below the inside diameter so they
        # stay out of the picture even on the short carbine hand set.
        marker = len(p.density)
        p.ring(x, z, 0.886, 0.76, 1.859, "blued", 52)
        p.ring(x - 1.41, z, 0.931, 0.801, 0.392, "rubber", 52)
        p.ring(x - 1.712, z, 0.939, 0.814, 0.086, "ash", 52)
        p.ring(x - 1.819, z, 0.924, 0.795, 0.068, "blacked", 52)
        p.ring(x - 1.868, z, 0.834, 0.748, 0.022, "dark", 52)
        p.ring(x + 1.797, z, 0.94, 0.821, 0.573, "phosphate", 52)
        for i in range(3):
            p.ring(x + 1.28 + 0.394 * i, z, 0.994, 0.918, 0.073, "carbon", 42)
        p.box((x + 0.375, 0, z + 0.91), (2.997, 0.441, 0.251), "carbon", 0.084)
        p.box((x + 0.351, 0, z + 1.038), (2.824, 0.14, 0.078), "amber", 0.033)
        for s in (-1, 1):
            p.tube((x - 0.376, 0.766 * s, z), (x - 0.376, 1.101 * s, z), 0.326, "graphite", 20, bevel=0.043)
            p.tube((x - 0.376, 1.041 * s, z), (x - 0.376, 1.126 * s, z), 0.351, "ash", 20, bevel=0.041)
        p.density[marker:] = [v * 1.335 for v in p.density[marker:]]
        p.windows.append((tag, "mtl_weapon_acog_2_reticle", (x - 0.158, 0, z), 1.543, 1.543))
    p.tube((x - 0.856, 0, z + 0.801), (x - 0.856, 0, z + 1.221), 0.321, "graphite", 18, bevel=0.07)
    p.tube((x - 0.856, 0, z + 1.099), (x - 0.856, 0, z + 1.266), 0.39, "ash", 18, bevel=0.055)
    p.bind()


def tracker(p, origin):
    x, y, z = origin
    center = y + 3.134
    p.socket("tag_heartbeat", origin)
    p.optional = p.optional | {"tag_heartbeat", "tag_motion_tracker"}
    axis = "tag_heartbeat"
    for name, value in (
        ("j_motion_tracker_roty", y + 0.523),
        ("j_motion_tracker_rotz", y + 0.815),
        ("tag_motion_tracker", center),
    ):
        p.socket(name, (x, value, z))
        p.parents[name] = axis
        axis = name
    for side, dy in (("l", 1.404), ("r", -1.404)):
        for edge, dz in (("b", -1.037), ("t", 1.037)):
            key = "tag_screen_" + edge + side
            p.socket(key, (x, center + dy, z + dz))
            p.parents[key] = axis
    p.bind("tag_heartbeat")
    p.box((x + 0.317, y + 0.218, z), (1.222, 0.73, 0.975), "phosphate", 0.124)
    p.box((x + 0.173, y + 0.783, z), (0.642, 0.85, 0.857), "graphite", 0.084)
    p.tube((x + 0.12, y + 0.973, z - 0.65), (x + 0.12, y + 0.973, z + 0.65), 0.178, "carbon", 16, bevel=0.072)
    p.bind("tag_motion_tracker")
    # Keep the animated display on its own surface. The four screen
    # locators are consumed by IW4 when it projects the sweep and contacts.
    p.box((x + 0.399, center, z), (0.628, 3.575, 2.788), "carbon", 0.166)
    p.box((x + 0.754, center, z), (0.372, 3.022, 2.321), "rubber", 0.155)
    p.box((x + 0.049, center, z), (0.079, 2.833, 2.119), "dark", 0.025)
    for s in (-1, 1):
        p.box((x + 0.019, center + s * 1.584, z), (0.226, 0.359, 2.579), "phosphate", 0.058)
        p.box((x + 0.018, center, z + s * 1.185), (0.244, 2.99, 0.287), "graphite", 0.068)
        for t in (-1, 1):
            yy, zz = center + s * 1.581, z + t * 1.117
            p.tube((x - 0.125, yy, zz), (x - 0.087, yy, zz), 0.083, "alloy", 10, bevel=0.013)
            p.tube((x - 0.13, yy, zz), (x - 0.125, yy, zz), 0.044, "dark", 6)
    for i in range(3):
        p.box((x - 0.106, center + 0.444 - i * 0.445, z - 1.171), (0.084, 0.241, 0.124), "rubber", 0.024)
    p.windows.append(("tag_motion_tracker", "mtl_motion_tracker_screen", (x, center, z), 2.808, 2.074))
    p.bind()


def full_kit(p, x, deck, aim, heart=None):
    p.windows = []
    z1, z2, z3 = aim
    if z1 is not None:
        hologram(p, x, deck, z1)
    if z2 is not None:
        glass(p, x - 0.254, deck, z2)
    if z3 is not None:
        glass(p, x - 0.611, deck, z3, True)
    if heart:
        tracker(p, heart)
