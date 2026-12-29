"""Monochrome kill-feed artwork for locally mounted streaks.

The stock obituary renderer supplies the names, fade and tint. Its three
widths are part of the weapon definition. Keep ribbons in the menu and
action-slot art on the bound key. A damage event still names the actual
weapon for the stock scoreboard, challenges and killcam.
"""

from pathlib import Path

import strike_feed as feed
import strike_stencil as stencil

# Feed-only descriptors cover projectiles and vehicles. A held weapon can
# be credited in its own right, including the launcher on a direct impact.
LAUNCHER = "rpg_none_none_bwvalkyrie_mp"
RECIPES = {"weapons/mp/" + feed.visual(key): key for key in (*feed.DEVICES, *feed.HELD)}
RECIPES["weapons/mp/" + LAUNCHER] = "valkyrie"
NAMES = {key: "bw_obit_" + key for key in RECIPES.values()}
SQUARE = {"ims", "trap", "remote", "moab", "mortar", "valkyrie", "guardian", "hellstorm", "hunter"}
WIDE = {"deathmachine"}


def ratio(key):
    if key not in NAMES:
        raise ValueError(f"Unknown kill credit {key}")
    return 1 if key in SQUARE else 4 if key in WIDE else 2


def design(key):
    """Side views, flight profiles and ordnance on a 32-unit baseline."""
    parts, shape, rect, disc, line, ring = stencil.drawing()

    def skid(x, y, length):
        line(x, y, x + length, y, 1.65)
        line(x + length - 0.5, y, x + length + 2, y - 1.7)
        for leg in (x + 3, x + length - 2):
            line(leg, y, leg + 1, y - 4, 1.7)

    def rotor(cx, y, reach):
        line(cx, y - 0.5, cx, y + 6, 2.4)
        line(cx - reach, y, cx + reach, y, 1.6)
        rect(cx - 3, y - 1.2, 6, 2.4)

    def tail(x, y):
        ring(x, y, 3.3, 1.4)
        line(x - 2.5, y + 2, x + 2.5, y - 2, 1.6)

    def missile(x, y, s, fins=True):
        # A downward-facing missile. Give the rocket a narrow waist.
        def hull(*xy):
            shape(*[(x + s * u, y + s * v) for u, v in xy])

        hull((-2.2, -11), (2.2, -11), (2.2, 7), (1.2, 10), (0, 12), (-1.2, 10), (-2.2, 7))
        hull((-5, -12), (0, -10), (5, -12), (5, -6), (0, -7), (-5, -6))
        if fins:
            hull((0, 0), (5, -1), (5, 2), (0, 5), (-5, 2), (-5, -1))

    def turbine(cx, y, scale):
        # Nacelles and rotor arcs of a tiltrotor in front elevation.
        ring(cx, y, 8.35 * scale, 1.35)
        disc(cx, y, 2.4 * scale)
        line(cx, y, cx + 3.1 * scale, y - 7 * scale, 1.5)
        line(cx, y, cx - 7.5 * scale, y + 0.6 * scale, 1.5)
        line(cx, y, cx + 4.4 * scale, y + 6.2 * scale, 1.5)

    def drone(cx, cy, s):
        # Swept wings and the forked tail of the released micro UAVs.
        shape(
            *[
                (cx + x * s, cy + y * s)
                for x, y in (
                    (12, 0),
                    (7, -2),
                    (3, -2),
                    (-5, -10),
                    (-9, -10),
                    (-5, -2),
                    (-11, -5),
                    (-9, 0),
                    (-11, 5),
                    (-5, 2),
                    (-9, 10),
                    (-5, 10),
                    (3, 2),
                    (7, 2),
                )
            ]
        )

    if key == "strafe":
        rotor(37, 6, 21)
        tail(7, 11)
        shape(
            (7, 13),
            (6, 6),
            (9, 6),
            (13, 12),
            (30, 14),
            (33, 11),
            (42, 11),
            (49, 14),
            (53, 18),
            (56, 18),
            (56, 21),
            (43, 22),
            (32, 21),
            (27, 17),
            (12, 15),
        )
        line(7, 19, 10, 14, 2)
        skid(30, 25, 17)
        shape((41, 13), (46, 14), (51, 18), (44, 18), solid=False)
        rect(35, 14, 4, 4, False)
        # Forward guns and a stream of falling rounds.
        line(49, 20, 55, 23, 2)
        for x, y in ((48, 26), (53, 27), (57, 26)):
            line(x, y - 1, x + 2, y + 2, 1.75)
    elif key == "overwatch":
        rotor(39, 5.5, 21)
        tail(7.5, 10.5)
        shape(
            (6, 7),
            (10, 9),
            (16, 14),
            (34, 15),
            (35, 11),
            (46, 11),
            (51, 14),
            (52, 19),
            (49, 22),
            (35, 22),
            (31, 18),
            (14, 16),
            (7, 14),
        )
        line(12, 13, 9, 19, 2)
        skid(31, 26, 19)
        shape((44, 13), (47, 14), (50, 17), (49, 19), (46, 19), solid=False)
        rect(37, 14, 5, 6, False)
        line(47, 22, 55, 22, 2.1)
    elif key == "gunship":
        rotor(36, 6, 23)
        tail(7.5, 9)
        shape(
            (8, 13),
            (6, 5),
            (10, 5),
            (15, 12),
            (24, 13),
            (29, 10),
            (43, 10),
            (45, 12),
            (52, 13),
            (56, 17),
            (59, 18),
            (59, 21),
            (52, 21),
            (50, 23),
            (34, 23),
            (25, 19),
            (21, 16),
            (9, 14),
        )
        rect(30, 13, 7, 5, False)
        rect(39, 13, 4, 5, False)
        shape((45, 14), (51, 15), (54, 18), (46, 18), solid=False)
        for x in (29, 48):
            line(x, 20, x - 1, 26, 1.75)
            disc(x - 1, 26, 2)
        rect(34, 21, 9, 3)
        line(51, 22, 60, 24, 1.7)
    elif key == "stealthhelo":
        rotor(37, 6, 21)
        shape(
            (4, 9),
            (13, 8),
            (15, 11),
            (28, 13),
            (32, 10),
            (42, 10),
            (54, 16),
            (60, 19),
            (60, 21),
            (48, 24),
            (27, 21),
            (20, 17),
            (13, 16),
            (9, 21),
            (6, 21),
        )
        disc(10.2, 12.7, 2.3, False)
        shape((37, 12), (41, 12), (50, 17), (42, 17), solid=False)
        line(27, 15, 37, 15, 2.1, False)
        line(43, 23, 55, 26, 2)
    elif key in ("osprey", "escort"):
        height = 12 if key == "escort" else 15
        for sign in (-1, 1):
            turbine(32 + 19 * sign, height, 0.9 if key == "escort" else 1.05)
            line(32 + sign * 7, height + 4, 32 + sign * 10, height - 6, 1.9)
        rect(13, height - 1.6, 38, 3.8)
        shape(
            (24, height), (27, height - 5), (37, height - 5), (40, height), (37, height + 8), (27, height + 8)
        )
        rect(27, height - 2, 10, 3.3, False)
        rect(31, height - 2, 2, 4)
        if key == "escort":
            line(32, 19, 32, 23, 1.8)
            rect(25, 21, 14, 7)
            for x in (28, 34):
                rect(x, 21, 1.9, 7, False)
        else:
            rect(29, 22, 6, 3)
            rect(31, 24, 2.5, 4)
            for x in (24, 40):
                line(x, 17, x + 1, 24, 2)
                disc(x + 1, 24, 1.9)
    elif key == "reaper":
        # Long straight wing, underwing stores and a V-tail.
        shape(
            (31, 3),
            (33, 3),
            (35, 7),
            (35, 12),
            (59, 15),
            (59, 17),
            (34, 16),
            (34, 23),
            (41, 27),
            (41, 29),
            (32, 27),
            (23, 29),
            (23, 27),
            (30, 23),
            (30, 16),
            (5, 17),
            (5, 15),
            (29, 12),
            (29, 7),
        )
        for x in (17, 23, 41, 47):
            line(x, 11, x, 19, 2)
        rect(31, 7, 2, 3, False)
    elif key == "napalm":
        shape(
            (6, 6),
            (10, 6),
            (17, 11),
            (39, 10),
            (46, 8),
            (52, 10),
            (60, 14),
            (59, 16),
            (41, 17),
            (27, 17),
            (7, 14),
            (4, 12),
            (9, 12),
        )
        shape((34, 14), (19, 5), (25, 5), (45, 14), (26, 21), (22, 21))
        line(45, 11, 52, 12, 1.8, False)
        for x, y in ((15, 22), (24, 26), (35, 23)):
            line(x - 3, y - 1, x + 3, y + 1, 2.8)
            line(x - 3, y - 2.7, x - 4, y + 0.6, 1.7)
    elif key == "hunter":
        drone(16, 16, 1.13)
        line(9, 12, 17, 16, 1.5, False)
        line(9, 20, 17, 16, 1.5, False)
    elif key == "swarm":
        drone(46, 16, 0.91)
        drone(25, 9, 0.65)
        drone(21, 23, 0.63)
        drone(10, 15, 0.53)
    elif key == "dragonfire":
        # Low front angle, four guarded rotors and suspended gimbal.
        for x, y in ((19, 7), (45, 7), (12, 16), (52, 16)):
            line(x, y + 1, 32, 15, 2.6)
            rect(x - 8, y - 1, 16, 2.2)
            line(x, y - 3, x, y + 3, 2.5)
            line(x - 6, y + 2, x + 6, y + 2, 1.55)
        shape((22, 13), (27, 10), (37, 10), (42, 13), (38, 19), (26, 19))
        for x in (23, 41):
            line(x, 16, x, 25, 2)
            line(x - 3, 25, x + 3, 25, 2)
        rect(30, 18, 4, 4)
        disc(32, 23, 4)
        disc(32, 23, 1.8, False)
    elif key == "ims":
        # Four individual tubes on the carrier and a raised shell.
        shape((5, 14), (27, 14), (26, 26), (6, 26))
        for x in (8, 13, 18, 23):
            rect(x - 1.6, 11, 3.2, 5)
            rect(x - 1.5, 17, 3, 6, False)
        rect(4, 24, 24, 2.4)
        rect(7, 25, 4, 3)
        rect(21, 25, 4, 3)
        rect(13, 5, 6, 4)
        line(12, 5, 20, 5, 1.8)
    elif key == "trap":
        # Canted lid and a broken safety latch on the decoy crate.
        shape((5, 11), (25, 4), (27, 7), (7, 14))
        rect(4, 15, 24, 12)
        for x in (7, 22):
            rect(x, 16, 2.7, 10, False)
        rect(5, 18, 22, 1.5, False)
        shape((16, 12), (18, 15), (21, 15), (18, 20), (14, 20), (11, 15), (14, 15))
        disc(16, 18, 2.3, False)
    elif key in ("remote", "guardian"):
        line(16, 16, 16, 21, 3)
        for x in (6, 16, 26):
            line(16, 18, x, 27, 2.3)
            rect(x - 2, 26, 4, 2)
        if key == "remote":
            rect(6, 7, 13, 9)
            rect(9, 4, 8, 4)
            rect(17, 9, 10, 3)
            rect(25, 8, 3, 5)
            rect(8, 10, 4, 3, False)
            line(7, 8, 6, 4, 1.55)
        else:
            line(8, 10, 15, 14, 2.5)
            shape((8, 5), (21, 4), (21, 15), (14, 17), (8, 15))
            rect(10, 7, 8, 2, False)
            rect(10, 11, 8, 2, False)
            for x in (23, 26):
                line(x, 5, x + 1, 9, 1.6)
                line(x + 1, 9, x, 14, 1.6)
    elif key == "assaultdrone":
        # Low armoured track assembly, camera mast and offset turret.
        shape((7, 18), (48, 18), (52, 22), (49, 27), (10, 27), (5, 23))
        for x in range(11, 49, 7):
            disc(x, 22.5, 2.1, False)
        rect(12, 14, 32, 5)
        rect(17, 10, 20, 6)
        rect(24, 6, 9, 5)
        rect(29, 7, 2.5, 2, False)
        line(16, 15, 14, 4, 1.7)
        line(21, 11, 20, 6, 1.7)
        rect(34, 11, 21, 2.6)
        rect(54, 10, 6, 4.6)
        rect(40, 15, 10, 2.2)
    elif key == "rcxd":
        # RC suspension, exposed rear aerial and thick knobbly tyres.
        shape((8, 17), (15, 14), (19, 14), (24, 10), (33, 10), (41, 15), (56, 17), (57, 21), (9, 22))
        rect(6, 13, 9, 4)
        line(11, 16, 15, 20, 2.5)
        line(19, 16, 14, 4, 1.5)
        line(29, 11, 33, 15, 2, False)
        line(36, 15, 41, 20, 2.7, False)
        for x in (17, 47):
            disc(x, 21, 7.8, False)
            disc(x, 21, 6.6)
            disc(x, 21, 2.65, False)
    elif key == "dogs":
        # A long back, erect ears, muzzle, reaching foreleg and trailing tail.
        shape(
            (5, 17),
            (11, 15),
            (17, 11),
            (25, 11),
            (32, 13),
            (39, 12),
            (44, 9),
            (47, 5),
            (48, 9),
            (52, 5),
            (51, 11),
            (54, 13),
            (60, 14),
            (58, 17),
            (51, 17),
            (54, 19),
            (49, 19),
            (45, 17),
            (42, 20),
            (33, 20),
            (25, 17),
            (19, 18),
            (12, 18),
            (6, 20),
            (4, 19),
        )
        shape((21, 13), (23, 19), (16, 22), (12, 26), (5, 27), (6, 24), (10, 24), (14, 19), (16, 14))
        shape((26, 14), (24, 20), (29, 23), (26, 27), (23, 27), (25, 24), (18, 19))
        shape((38, 17), (43, 18), (46, 23), (56, 24), (59, 27), (46, 27), (40, 25))
        line(38, 18, 34, 25, 3)
        line(33, 25, 40, 26, 2.4)
        line(42, 10, 46, 16, 1.7, False)
        disc(51, 13, 1, False)
    elif key == "moab":
        # Ring fin and bulky blast casing, across the feed.
        shape(
            (5, 10), (11, 13), (16, 10), (23, 10), (28, 14), (28, 18), (23, 22), (16, 22), (11, 19), (5, 22)
        )
        rect(4, 8, 3, 16)
        rect(11, 10, 1.75, 12, False)
        rect(20, 10, 2, 12, False)
    elif key == "mortar":
        line(5, 24, 26, 6, 6)
        line(5, 26, 16, 26, 2.5)
        line(18, 13, 25, 27, 2.5)
        line(17, 16, 15, 27, 2)
        line(21, 5, 27, 11, 2.35)
        line(17, 8, 23, 14, 1.6, False)
        line(19, 7, 25, 13, 1.45)
    elif key == "hellstorm":
        # The central bus flanked by independently released submunitions.
        missile(16, 15, 1.02, False)
        for x, t in ((6.8, 1), (25.2, -1)):
            line(x, 25, x + 1.6 * t, 15, 2.6)
            line(x - 1.2, 15, x + 1.2 + 2 * t, 15, 2)
            line(x + 1.8 * t, 10, x + 3.1 * t, 6, 1.5)
    elif key == "valkyrie":
        missile(16, 16, 1.0)
        line(10, 9, 10, 19, 2)
        line(22, 9, 22, 19, 2)
        rect(12, 21, 8, 1.5, False)
    elif key == "deathmachine":
        # Forward grip, rotary barrel group, carrying frame and belt.
        shape((10, 12), (23, 11), (29, 8), (52, 8), (62, 12), (63, 21), (52, 23), (24, 23), (18, 18), (9, 18))
        rect(8, 8, 5, 15)
        rect(12, 9, 10, 3)
        rect(26, 21, 9, 6)
        rect(38, 6, 12, 5)
        rect(44, 4, 25, 3)
        line(68, 4, 79, 12, 3)
        rect(24, 13, 25, 2.5, False)
        rect(38, 18, 14, 2, False)
        for y in (11, 15.4, 19.8):
            rect(60, y, 57, 2.4)
        for x in (55, 64, 87, 108, 116):
            rect(x, 9, 4, 15)
        for x in range(40, 57, 4):
            rect(x, 21, 2.75, 6 + (x - 40) * 0.1)
    elif key == "warmachine":
        shape(
            (4, 10),
            (16, 10),
            (21, 8),
            (40, 8),
            (46, 11),
            (58, 11),
            (58, 17),
            (40, 17),
            (24, 16),
            (19, 20),
            (16, 27),
            (12, 27),
            (14, 17),
            (11, 16),
            (5, 21),
        )
        rect(23, 5, 13, 4)
        rect(27, 4, 6, 3)
        rect(55, 10, 5, 8)
        rect(46, 16, 4, 10)
        disc(32, 18, 10, False)
        disc(32, 18, 8.6)
        for x, y in ((28, 14), (34, 13), (37, 18), (35, 22), (29, 23), (27, 18)):
            disc(x, y, 1.8, False)
    else:
        raise ValueError(f"No feed silhouette for {key}")
    return parts


def texture(key):
    # At 720p the stock feed uses 27 pixels between baselines, with a
    # 36-pixel cell (18 for 4:1). Leave space for the adjacent rows and
    # the soft edge even when a new message is scrolling into view.
    width = 64 * ratio(key)
    parts = design(key)
    scale = 1.53
    if key in WIDE:
        scale = 1.92
    elif key in ("strafe", "gunship", "overwatch", "stealthhelo"):
        # The long main rotor spans almost the full width like the Hind.
        parts = [(solid, [(x, 16 + (y - 16) * 0.73) for x, y in path]) for solid, path in parts]
        scale = 1.89
    elif key in ("swarm", "reaper"):
        scale = 1.41
    elif key in ("moab", "hellstorm", "valkyrie"):
        scale = 1.65
    coverage = stencil.raster(key, parts, width, 64, scale)
    return stencil.sprite(coverage, width, 64, radius=2.95, darkness=225, softness=1.9, drop=0.4)


def prepare(folder: Path, order):
    """Call before linking a fresh local zone. No script shader is consumed."""
    return stencil.stage(folder, order, NAMES, texture)


def bind(path, data):
    """Change only the rendered kill material and its ratio in this record."""
    key = RECIPES[path]
    parts = data.decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) != 1 + 2 * len(set(parts[1::2])):
        raise ValueError(f"Invalid obituary record {path}")
    values = dict(zip(parts[1::2], parts[2::2], strict=True))
    previous = values.get("killIcon"), values.get("killIconRatio")
    if previous != (feed.strike_assets.ICONS[key], "1:1"):
        raise ValueError(f"Review the existing kill icon on {path}")
    values.update(killIcon=NAMES[key], killIconRatio=f"{ratio(key)}:1")
    parts[2::2] = values.values()
    return "\\".join(parts).encode("ascii")
