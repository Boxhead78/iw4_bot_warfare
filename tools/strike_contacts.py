"""Aircraft compass glyphs for the built-in IW4 vehicle layer.

All coordinates are in the stock 30-unit icon box, with the nose up.
Distance to the nearest stroke controls both the bright line and the halo.
No change to the stock compass draw code or the player's compass settings.
"""

from __future__ import annotations

import json
import math
import struct

# World order is significant for deterministic zone updates.
KINDS = ("osprey", "escort", "strafe", "overwatch", "stealthhelo", "gunship")
LITTLE = ("strafe", "overwatch")
SIZES = dict.fromkeys(KINDS, 27)
SIZES["strafe"] = 23  # five simultaneous markers
HUES = {"friend": (84, 252, 92), "hostile": (255, 127, 69)}


def label(kind, side):
    if kind not in KINDS or side not in HUES:
        raise ValueError("Unknown air contact")
    return "bw_map_" + kind + "_" + side


def design(kind):
    strokes = []
    rings = []

    def path(*points, pen=0.56):
        for (x, y), (u, v) in zip(points, points[1:]):
            dx, dy = u - x, v - y
            strokes.append((x, y, dx, dy, 1 / (dx * dx + dy * dy), pen))

    if kind in ("osprey", "escort"):
        # Twin proprotors, wing spar, long cabin and twin-fin empennage.
        path((0, -10), (-1.85, -7), (-1.8, 2), (0, 7), (1.8, 2), (1.85, -7), (0, -10))
        path((-8.8, -2.5), (-1.9, -2.5))
        path((1.9, -2.5), (8.8, -2.5))
        for x in (-8.8, 8.8):
            rings.append((x, -2.5, 4.24, 0.60))
            path((x, -4.25), (x, -0.75), pen=0.70)
        if kind == "osprey":
            path((0, 6), (0, 9.3))
            path((-5, 7.7), (-5, 10), (-4.3, 9), (4.3, 9), (5, 10), (5, 7.7))
        else:
            path((-5.1, 7.25), (-5.1, 12), (5.1, 12), (5.1, 7.25), (-5.1, 7.25))
            path((0, 8), (0, 11.3), pen=0.43)
    elif kind in LITTLE:
        # A compact fuselage inside the rotor, distinct support cues.
        rings.append((0, -2.9, 7.75, 0.65))
        path((0, -7.2), (-2.2, -4.1), (0, 1.1), (2.2, -4.1), (0, -7.2))
        path((0, 0.9), (0, 10))
        path((-2.5, 9), (2.5, 9))
        if kind == "strafe":
            for sign in (-1, 1):
                path((4 * sign, 5.5), (8 * sign, 2.7), (12 * sign, 5.5), pen=0.66)
                path((4 * sign, 10), (8 * sign, 7.2), (12 * sign, 10), pen=0.66)
        else:
            path((-10.8, 2), (-10, 6), (-6, 9.5), (0, 12.4), (6, 9.5), (10, 6), (10.8, 2))
    elif kind == "gunship":
        # Hind stub wings and twin stores.
        rings.append((0, -2, 7.5, 0.51))
        path((0, -11), (-2.4, -5.7), (-2.5, 1.5), (0, 6), (2.5, 1.5), (2.4, -5.7), (0, -11))
        for sign in (-1, 1):
            path((2.35 * sign, -1), (11 * sign, 1.4))
            path((11 * sign, -1.7), (11 * sign, 3.8), pen=0.86)
        path((0, 6), (0, 11.2))
        path((-3.9, 10), (3.9, 10))
    elif kind == "stealthhelo":
        # A broken outer ring and swept nose. No opposing marker.
        path((0, -9), (-4, -2), (-1.6, 4), (0, 8), (1.6, 4), (4, -2), (0, -9))
        path((-2.8, 9), (2.8, 9))
        for sign in (-1, 1):
            path((sign * 4.6, -10.4), (sign * 9, -6.8), (sign * 11, -2.5))
            path((sign * 11, 2.5), (sign * 9, 6.8), (sign * 5.7, 9.8))
    else:
        raise ValueError(kind)
    return strokes, rings


def texture(kind, side, size=64):
    label(kind, side)
    if size != 64:
        raise ValueError("Unreviewed compass size")
    hidden = side == "hostile" and kind == "stealthhelo"
    rgb = HUES[side]
    strokes, rings = design(kind)
    raw = bytearray()
    for j in range(size):
        y = (j + 0.5) * 30 / size - 15
        for i in range(size):
            x = (i + 0.5) * 30 / size - 15
            d = 99
            for u, v, dx, dy, k, pen in strokes:
                a, b = x - u, y - v
                t = max(0, min(1, (a * dx + b * dy) * k))
                d = min(d, math.hypot(a - dx * t, b - dy * t) - pen)
            for u, v, r, pen in rings:
                d = min(d, abs(math.hypot(x - u, y - v) - r) - pen)
            if hidden or d >= 2.25:
                raw.extend(bytes(4))
            else:
                halo = math.exp(-(max(d, 0) ** 2) * 1.15)
                hot = max(0, min(1, 0.51 - d * 1.13))
                alpha = 1 if d <= 0 else 0.59 * halo + 0.41 * max(0, 1 - 2 * d)
                raw.extend(round(v + (252 - v) * hot) for v in reversed(rgb))
                raw.append(round(255 * alpha))
    return struct.pack("<4sIBB3H4I", b"IWi\x08", 0x173, 1, 0, size, size, 1, *([len(raw) + 32] * 4)) + raw


def vehicle_text(name):
    if name not in KINDS:
        raise ValueError(name)
    gun = "cobra_player_minigun_mp" if name == "osprey" else "cobra_20mm_mp"
    if name in LITTLE:
        gun = "littlebird_20mm_mp"
    icon = "bw_map_" + name
    vehicle = dict(
        type="helicopter",
        health=110,
        textureScrollScale=5.5,
        topSpeed=64,
        accel=18,
        rotRate=108,
        rotAccel=84,
        fakeBodyAccelPitch=0.16,
        fakeBodyAccelRoll=0.16,
        fakeBodyPitchStrength=30,
        fakeBodyRollStrength=30,
        fakeBodyPitchDampening=3,
        fakeBodyRollDampening=3,
        collisionDamage=200,
        collisionSpeed=15,
        killcamZDist=52,
        killcamBackDist=1150,
        killcamUpDist=0,
        playerProtected=1,
        bulletDamage=1,
        armorPiercingDamage=1,
        grenadeDamage=1,
        projectileDamage=1,
        projectileSplashDamage=1,
        heavyExplosiveDamage=1,
        physicsEnabled=0,
        camLerp=8,
        camPitchInfluence=1,
        camRollInfluence=0.6,
        camFovIncrease=20,
        camFovOffset=4,
        camFovSpeed=65,
        turretWeaponName=gun,
        turretHorizSpanLeft=180,
        turretHorizSpanRight=180,
        turretVertSpanUp=0,
        turretVertSpanDown=89,
        turretRotRate=360,
        compassFriendlyIcon=icon + "_friend",
        compassEnemyIcon=icon + "_hostile",
        compassIconWidth=30,
        compassIconHeight=30,
        engineSndSpeed=21,
        inAirPitch=1.1,
    )
    if name in LITTLE:
        vehicle.update(
            turretHorizSpanLeft=60,
            turretHorizSpanRight=60,
            turretVertSpanUp=35,
            turretVertSpanDown=30,
            turretRotRate=55,
        )
    elif name != "osprey":
        vehicle.update(
            turretHorizSpanLeft=135,
            turretHorizSpanRight=135,
            turretVertSpanUp=-20,
            turretVertSpanDown=85,
            turretRotRate=90,
        )
    vehicle.update(compassIconWidth=SIZES[name], compassIconHeight=SIZES[name])
    # The proprotor loop is owned by the airframe. It follows destruction
    # and is never doubled across four rotorcraft engine layers.
    if name not in ("osprey", "escort"):
        family = "littlebird" if name in LITTLE else "cobra"
        for slot, suffix in (
            ("lowIdleSnd", "idle_low"),
            ("highIdleSnd", "idle_high"),
            ("lowEngineSnd", "engine_low"),
            ("highEngineSnd", "engine_high"),
        ):
            vehicle[slot] = family + "_" + suffix
    return ("VEHICLEFILE" + "".join("\\" + k + "\\" + str(v) for k, v in vehicle.items())).encode("ascii")


def register(zone):
    zone.extend(["weapon,," + gun + "_mp" for gun in ("cobra_player_minigun", "cobra_20mm", "littlebird_20mm")])
    for voice in ("cobra", "littlebird"):
        zone.extend("sound,," + voice + "_" + tag for tag in ("idle_low", "idle_high", "engine_low", "engine_high"))
    for kind in KINDS:
        for side in HUES:
            key = label(kind, side)
            zone.append("material," + key)
        key = "bw_" + kind + "_mp"
        zone.append("vehicle," + key)


GLYPHS = {label(kind, side): (64, 64) for kind in KINDS for side in HUES}


def contact_files(raw, save, material, zone):
    register(zone)
    for kind in KINDS:
        for side in HUES:
            key = label(kind, side)
            save(raw / "images" / (key + ".iwi"), texture(kind, side))
            save(raw / "materials" / (key + ".json"), json.dumps(material(key), indent=2).encode("ascii"))
        save(raw / "vehicles" / ("bw_" + kind + "_mp"), vehicle_text(kind))
