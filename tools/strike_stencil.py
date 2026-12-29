"""Rasterize small, transparent IW4 glyphs from original vector geometry."""

import json
import math
import struct
from hashlib import sha256
from pathlib import Path

import strike_assets


def drawing():
    """Place shapes in painter's order. Negative space is transparent."""
    parts = []

    def shape(*points, solid=True):
        if len(points) < 3:
            raise ValueError("An outline needs three vertices")
        parts.append((solid, points))

    def rect(x, y, w, h, solid=True):
        shape((x, y), (x + w, y), (x + w, y + h), (x, y + h), solid=solid)

    def disc(x, y, r, solid=True):
        shape(
            *[(x + r * math.cos(i * math.pi / 16), y + r * math.sin(i * math.pi / 16)) for i in range(32)],
            solid=solid,
        )

    def line(x, y, u, v, weight=1.6, solid=True):
        half = weight / (2 * math.hypot(u - x, v - y))
        dx = (v - y) * half
        dy = (x - u) * half
        shape((x + dx, y + dy), (u + dx, v + dy), (u - dx, v - dy), (x - dx, y - dy), solid=solid)

    def ring(x, y, r, width=1.6):
        disc(x, y, r)
        disc(x, y, r - width, False)

    return parts, shape, rect, disc, line, ring


def raster(key, parts, w, h, units):
    """Scan convert a centred design with four samples on each axis."""
    ss = 4
    width, height = w * ss, h * ss
    scale = units * ss
    cx, cy = width / 2, height / 2
    coverage = bytearray(width * height)
    for solid, xy in parts:
        points = [(cx + (x - 16 * w / h) * scale, cy + (y - 16) * scale) for x, y in xy]
        loop = list(zip(points, points[1:] + points[:1]))
        start = math.floor(min(y for x, y in points))
        end = math.ceil(max(y for x, y in points))
        for row in range(start, end):
            mid = row + 0.5
            hits = sorted(
                u + (x - u) * (mid - v) / (y - v) for (u, v), (x, y) in loop if min(v, y) <= mid < max(v, y)
            )
            if len(hits) % 2:
                raise ValueError(f"Unpaired vertices for {key}")
            for a, b in zip(hits[::2], hits[1::2], strict=True):
                left = math.ceil(a - 0.5)
                right = math.ceil(b - 0.5)
                if not 0 <= row < height or not 0 <= left <= right <= width:
                    raise ValueError(f"Clipped {key}")
                coverage[row * width + left : row * width + right] = bytes([int(solid)]) * (right - left)
    return bytes(
        (sum(sum(coverage[j : j + ss]) for j in range(i, i + width * ss, width)) * 255 + 8) // 16
        for y in range(0, height, ss)
        for i in range(y * width, (y + 1) * width, ss)
    )


def sprite(matte, w, h, *, radius=4.55, darkness=244, softness=2.6, drop=0.55):
    """Encode straight alpha with a soft stroke, clear of the texture edge."""
    if len(matte) != w * h or min(w, h) < 16:
        raise ValueError("Invalid glyph dimensions")
    shadow = bytearray(w * h)
    reach = math.ceil(radius + abs(drop))
    radial = []
    for dx in range(-reach, reach + 1):
        for dy in range(-reach, reach + 1):
            t = (radius - math.hypot(dx, dy - drop)) / softness
            weight = round(darkness * max(0, min(1, t)))
            if weight:
                radial.append((dy * w + dx, weight))
    for i, alpha in enumerate(matte):
        if not alpha:
            continue
        if min(i % w, w - 1 - i % w, i // w, h - 1 - i // w) < reach:
            raise ValueError("Insufficient clearance around glyph")
        for offset, weight in radial:
            at = i + offset
            shadow[at] = max(shadow[at], (alpha * weight + 127) // 255)
    pixels = bytearray()
    for a, b in zip(matte, shadow, strict=True):
        border = (b * (255 - a) + 127) // 255
        total = a + border
        shade = (255 * a + 9 * border + total // 2) // total if total else 0
        pixels.extend((shade, shade, shade, total))
    return struct.pack("<4sIBB3H4I", b"IWi\x08", 0x173, 1, 0, w, h, 1, *([32 + len(pixels)] * 4)) + pixels


def stage(folder: Path, order, names, texture):
    """Write linker inputs once. Return only the matching IWD entries."""
    raw = folder / "raw"
    if not folder.is_absolute() or folder.resolve() != folder or raw.exists():
        raise ValueError("Expected an unused symbol staging folder")
    extra = ["material," + name for name in names.values()]
    if set(order).intersection(extra) or len(set(extra)) != len(names):
        raise ValueError("Duplicate HUD material")
    files = {}
    seen = set()
    for key, name in names.items():
        image = texture(key)
        digest = sha256(image).hexdigest()
        if digest in seen:
            raise ValueError(f"Duplicate HUD symbol {key}")
        seen.add(digest)
        material = json.dumps(strike_assets.material(name), separators=(",", ":")).encode("ascii")
        files["images/" + name + ".iwi"] = image
        strike_assets.save(raw / "images" / (name + ".iwi"), image)
        strike_assets.save(raw / "materials" / (name + ".json"), material)
    order.extend(extra)
    return files
