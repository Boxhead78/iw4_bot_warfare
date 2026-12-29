"""Original single-colour action icons for the stock IW4 reward key.

The action slot already supplies the key label, colour and feedback.
Keep the larger ribbon art in the menu and the award animation. This
file describes silhouettes in a 32-unit square independent of screen
resolution. No player controls or inventory slots are reassigned.
"""

import math
from pathlib import Path

import strike_assets
import strike_stencil as stencil

ORDER = tuple(k for group in ("package", "operations") for k in strike_assets.ATLASES[group])
NAMES = {key: "bw_key_" + key for key in ORDER}
FEED = "scripts/mp/bw_feed.gsc"


def design(key):
    """Return solid and recessed shapes, from back to front."""
    parts, shape, rect, disc, line, ring = stencil.drawing()

    def drone(cx, cy, s):
        def hull(*xy):
            shape(*[(cx + x * s, cy + y * s) for x, y in xy])

        hull(
            (-12, 2),
            (-2, -2),
            (0, -9),
            (2, -2),
            (12, 2),
            (12, 4),
            (2, 2),
            (1, 6),
            (5, 9),
            (-5, 9),
            (-1, 6),
            (-2, 2),
            (-12, 4),
        )
        line(cx, cy - 7 * s, cx, cy + 6 * s, 2.4 * s)

    if key == "dogs":
        # Raised ears, folded cheek, muzzle and ruff.
        shape(
            (6, 12),
            (10, 10),
            (10, 4),
            (15, 8),
            (20, 4),
            (20, 11),
            (24, 17),
            (25, 23),
            (24, 26),
            (14, 25),
            (15, 21),
            (11, 18),
            (7, 18),
            (4, 15),
            (4, 13),
        )
        shape((10, 12), (15, 10), (13, 13), solid=False)
        shape((14, 17), (19, 13), (17, 18), (22, 22), (17, 21), solid=False)
    elif key in ("osprey", "escort"):
        rect(6, 11, 20, 3)
        shape(
            (13, 9),
            (16, 5),
            (19, 9),
            (18, 16),
            (17, 21),
            (21, 22),
            (21, 24),
            (11, 24),
            (11, 22),
            (15, 21),
            (14, 16),
        )
        for x in (7, 25):
            ring(x, 12.5, 4.6, 1.35)
            rect(x - 1.25, 9.5, 2.5, 6)
        if key == "escort":
            rect(12, 21, 8, 6)
            rect(15, 21, 2, 6, False)
            rect(12, 23, 8, 1.3, False)
    elif key in ("strafe", "overwatch", "gunship", "stealthhelo"):
        # Side view gives the attack craft a different silhouette from
        # the small compass contacts, which are always seen from above.
        if key == "stealthhelo":
            shape((3, 14), (7, 11), (10, 12), (19, 10), (28, 15), (23, 19), (13, 19), (10, 15))
            shape((4, 15), (3, 7), (8, 13))
            line(7, 7, 23, 7, 1.4)
            rect(14, 7, 2, 5)
            shape((20, 13), (24, 15), (19, 15), solid=False)
            line(13, 22, 17, 22, 1.4)
            line(20, 22, 24, 22, 1.4)
        else:
            rect(6, 8, 20, 1.5)
            rect(15, 9, 2, 4)
            line(5, 12, 15, 16, 2.5)
            rect(4, 9, 2, 7)
            shape((10, 13), (14, 11), (21, 11), (26, 15), (26, 17), (22, 19), (14, 19), (10, 17))
            shape((19, 12), (22, 13), (24, 15), (19, 15), solid=False)
            if key == "gunship":
                rect(11, 17, 8, 4)
                rect(21, 18, 6, 2)
                rect(13, 22, 9, 1.6)
            if key == "strafe":
                for x in (14, 20, 26):
                    line(x, 20, x - 4, 25, 1.9)
            if key == "overwatch":
                shape((6, 15), (11, 17), (10, 23), (6, 26), (2, 23), (1, 17))
                line(3, 19, 6, 22, 1.3, False)
                line(6, 22, 9, 18, 1.3, False)
    elif key in ("reaper", "hunter", "swarm"):
        if key == "reaper":
            drone(16, 15, 1.04)
            rect(6, 15, 1.8, 7)
            rect(24, 15, 1.8, 7)
        elif key == "hunter":
            shape((4, 23), (13, 13), (26, 5), (22, 16), (19, 25), (15, 19), (10, 22))
            shape((10, 19), (19, 12), (14, 18), solid=False)
        else:
            drone(16, 9, 0.60)
            drone(8, 21, 0.56)
            drone(24, 21, 0.56)
    elif key in ("recon", "dragonfire"):
        if key == "dragonfire":
            for x in (8, 24):
                for y in (8, 24):
                    ring(x, y, 4.1)
                    line(16, 16, x, y, 2.3)
            shape((12, 12), (20, 12), (19, 19), (16, 22), (13, 19))
            disc(16, 16, 1.65, False)
        else:
            rect(5, 12, 22, 3)
            for x in (7, 25):
                rect(x - 4, 8, 8, 1.7)
                rect(x - 1, 9, 2, 5)
            rect(12, 12, 8, 6)
            ring(16, 20, 5, 2)
            line(6, 19, 9, 15)
            line(26, 19, 23, 15)
    elif key in ("jugger", "reconarmor"):
        shape((7, 13), (10, 7), (16, 5), (22, 7), (25, 13), (24, 22), (19, 26), (13, 26), (8, 22))
        shape((9, 13), (23, 13), (21, 17), (11, 17), solid=False)
        for x in (13, 16, 19):
            rect(x - 0.65, 20, 1.3, 4, False)
        if key == "reconarmor":
            shape((3, 15), (5, 13), (14, 13), (16, 15), (16, 27), (3, 27), solid=False)
            rect(4, 15, 10, 11)
            rect(6, 17, 6, 2.5, False)
    elif key == "vest":
        shape(
            (10, 5),
            (14, 5),
            (14, 8),
            (16, 11),
            (18, 8),
            (18, 5),
            (22, 5),
            (22, 11),
            (25, 14),
            (24, 26),
            (8, 26),
            (7, 14),
            (10, 11),
        )
        for y in (15, 20):
            rect(9, y, 14, 1.8, False)
        rect(15, 11, 2, 14, False)
    elif key in ("rcxd", "assaultdrone"):
        if key == "rcxd":
            shape((4, 19), (5, 14), (11, 14), (14, 10), (19, 10), (21, 15), (27, 17), (28, 20), (5, 20))
            line(8, 16, 5, 5, 1.4)
            rect(14, 12, 4, 3, False)
            for x in (9, 23):
                disc(x, 21, 4.85, False)
                disc(x, 21, 3.8)
                disc(x, 21, 1.3, False)
        else:
            rect(5, 16, 20, 4)
            rect(10, 10, 9, 7)
            rect(17, 11, 11, 2.3)
            rect(8, 8, 5, 4)
            line(6, 18, 4, 7)
            shape((4, 20), (8, 18), (23, 18), (27, 21), (24, 25), (8, 25))
            for x in (9, 15, 21):
                disc(x, 21.5, 1.55, False)
    elif key in ("sam", "remote", "mortar", "guardian"):
        line(16, 16, 6, 26, 2.4)
        line(16, 16, 26, 26, 2.4)
        rect(15, 16, 2, 10)
        if key == "sam":
            shape((4, 14), (20, 4), (25, 12), (9, 22))
            line(7, 18, 23, 8, 1.35, False)
            line(18, 6, 22, 13, 1.3, False)
        elif key == "mortar":
            line(11, 24, 20, 7, 5)
            line(16, 6, 23, 10, 2.6)
            rect(6, 24, 11, 2.5)
            line(15, 16, 23, 17, 1.8)
        elif key == "guardian":
            rect(7, 8, 10, 10)
            rect(9, 10, 6, 2, False)
            rect(9, 14, 6, 2, False)
            for x in (20, 25):
                line(x, 7, x + 2, 12)
                line(x + 2, 12, x, 17)
        else:
            rect(7, 10, 12, 8)
            rect(6, 7, 6, 4)
            rect(17, 11, 11, 3)
            rect(25, 10, 3, 5)
            rect(10, 12, 5, 2, False)
    elif key in ("ims", "trap"):
        if key == "ims":
            rect(6, 12, 20, 9)
            rect(4, 20, 24, 3)
            for x in (6, 13, 20):
                rect(x, 8, 6, 5)
                rect(x + 1.5, 12, 3, 6, False)
            rect(8, 23, 3, 2)
            rect(21, 23, 3, 2)
        else:
            rect(5, 9, 22, 15)
            rect(5, 13, 22, 1.5, False)
            rect(8, 9, 1.5, 15, False)
            rect(22, 9, 1.5, 15, False)
            shape((16, 7), (23, 22), (9, 22), solid=False)
            rect(15, 13, 2, 5)
            disc(16, 20, 1)
    elif key in ("hellstorm", "valkyrie", "napalm"):
        if key == "hellstorm":
            shape(
                (27, 4),
                (25, 10),
                (25, 13),
                (21, 12),
                (16, 17),
                (14, 18),
                (14, 16),
                (15, 12),
                (20, 8),
                (19, 5),
                (22, 5),
            )
            for x, y in ((9, 13), (11, 20), (18, 22)):
                shape((x - 5, y + 5), (x - 4, y), (x, y - 4), (x + 3, y - 1), (x - 2, y + 4))
        elif key == "valkyrie":
            for dx, dy in ((-4, -3), (4, 3)):
                shape(
                    *[(x + dx, y + dy) for x, y in ((6, 24), (12, 23), (24, 10), (24, 6), (20, 6), (9, 17))]
                )
                line(17 + dx, 9 + dy, 21 + dx, 14 + dy, 1.4, False)
                line(10 + dx, 15 + dy, 15 + dx, 20 + dy, 2.8)
        else:
            shape(
                (6, 21),
                (5, 15),
                (10, 18),
                (10, 12),
                (14, 15),
                (16, 4),
                (22, 12),
                (21, 16),
                (26, 11),
                (25, 19),
                (23, 24),
                (17, 27),
                (11, 26),
            )
            shape((11, 24), (11, 19), (15, 21), (18, 14), (21, 21), (19, 25), (15, 26), solid=False)
    elif key in ("deathmachine", "warmachine"):
        if key == "deathmachine":
            rect(4, 11, 9, 10)
            rect(5, 8, 8, 2)
            for y in (11, 15, 19):
                rect(11, y, 18, 2)
            for x in (15, 25):
                rect(x, 10, 2.2, 12)
            rect(5, 21, 3, 4)
            rect(12, 21, 3, 4)
        else:
            rect(4, 12, 25, 4)
            rect(12, 9, 6, 4)
            shape((5, 14), (8, 15), (7, 23), (4, 23))
            disc(16, 19, 6.8, False)
            disc(16, 19, 5.5)
            for t in (0, 2.1, 4.2):
                disc(16 + 2.7 * math.sin(t), 19 + 2.7 * math.cos(t), 1.25, False)
            rect(24, 16, 2.5, 6)
    elif key == "advanced":
        ring(16, 16, 10.5, 1.6)
        ring(16, 16, 6, 1.6)
        disc(16, 16, 2)
        shape((16, 16), (29, 5), (29, 13), (16, 18), solid=False)
        line(16, 16, 26, 6, 2.1)
        disc(8, 9, 2.8)
        disc(21, 20, 2.5)
    elif key == "moab":
        # Distinguish the underwing bomb and tail fins from a nuke emblem.
        shape(
            (5, 12),
            (7, 10),
            (14, 10),
            (21, 14),
            (23, 13),
            (27, 11),
            (27, 21),
            (22, 19),
            (20, 18),
            (14, 22),
            (7, 22),
            (5, 20),
            (3, 16),
        )
        rect(9, 10, 1.6, 12, False)
        rect(18, 11, 1.6, 10, False)
        rect(22, 15, 5, 2, False)
    else:
        raise ValueError(f"Unknown action slot binding {key}")
    return parts


def mask(key, edge=64):
    """Scan convert the shape at 4x, keeping the key and count clear."""
    return stencil.raster(key, design(key), edge, edge, 1.5)


def texture(key):
    return stencil.sprite(mask(key), 64, 64)


def bind(data):
    """Register only in a package that carries the matching slot materials."""
    header = b"init()\n{\n\tlevel.bw_feed = [];\n"
    if not data.startswith(header) or b"bw_actionIcons" in data or b"bw_key_" in data:
        raise ValueError("Check existing local reward registration")
    # IW4x runs main handlers before any init handler. The strike script
    # registers exactly one shader per action even with an older archive.
    fragment = ["main()", "{", "\tlevel.bw_actionIcons = [];"]
    for key, name in NAMES.items():
        fragment.append(f'\tlevel.bw_actionIcons["{key}"] = "{name}";')
    return ("\n".join(fragment) + "\n}\n\n").encode("ascii") + data


def prepare(folder: Path, order):
    """Return additional IWD images and append the matching zone inputs."""
    return stencil.stage(folder, order, NAMES, texture)
