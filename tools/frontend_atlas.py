"""Build the menu planet's coast, settlement and civil-time lookup tables.

No images, user locations, servers or game files are used. Longitude and
latitude are cell centers. Bake once, then use the tables entirely offline.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
import struct
from zoneinfo import ZoneInfo
from zipfile import ZipFile

import numpy as np
from scipy import ndimage as nd


WIDTH, HEIGHT = 4096, 2048
START = datetime(2020, 1, 1, tzinfo=timezone.utc)
END = datetime(2051, 1, 1, tzinfo=timezone.utc)
HEADER = b"BWEARTH1"
STEP = 7 * 24 * 60
CIVIL_DATA = "tzdata-2026.6-py2.py3-none-any.whl"
CIVIL_SHA = "0a10eec6e13ef16b627fabed9a5f2ba61a62b1c67f327305f4e7e412a70b4aec"


def civil_zone(source, name):
    """Read TZif bytes only. No installation or changes to the host time zone."""
    if not name or any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError("Invalid zone")
    data = source.read("tzdata/zoneinfo/" + name)
    if not data.startswith(b"TZif"):
        raise ValueError("No civil time data")
    return ZoneInfo.from_file(BytesIO(data), key=name)


def offsets(name, start=START, end=END, *, source=None):
    """UTC minutes at each change, retaining uncommon quarter-hour offsets."""
    tz = ZoneInfo(name) if source is None else civil_zone(source, name)

    def value(minute):
        dt = datetime.fromtimestamp(minute * 60, tz=timezone.utc).astimezone(tz)
        seconds = int(dt.utcoffset().total_seconds())
        if seconds % 900 or abs(seconds) > 14 * 3600:
            raise ValueError(f"Unrepresentable UTC offset in {name}")
        return 128 + seconds // 900

    now = int(start.timestamp()) // 60
    stop = int(end.timestamp()) // 60
    prior = value(now)
    out = [(0, prior)]
    while now < stop:
        later = min(stop, now + STEP)
        after = value(later)
        if after != prior:
            lo, hi = now, later
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if value(mid) == prior:
                    lo = mid
                else:
                    hi = mid
            out.append((hi, after))
            prior = after
        now = later
    return tuple(out)


def schedules(names, *, source=None):
    distinct = {}
    indexes = {}
    events = []
    for name in sorted(set(names)):
        changes = offsets(name, source=source)
        if changes not in distinct:
            ix = len(distinct)
            if ix >= 256:
                raise ValueError("Too many distinct time zone rules")
            distinct[changes] = ix
            events.extend((minute, ix, offset) for minute, offset in changes)
        indexes[name] = distinct[changes]
    return indexes, sorted(events)


def member(path: Path, name: str, limit: int):
    with ZipFile(path) as src:
        info = src.getinfo(name)
        if not 0 < info.file_size < limit or src.namelist().count(name) != 1:
            raise ValueError("Unexpected geographic data member")
        return src.read(info)


def rings(data):
    """Read polygon coordinates from the Natural Earth shapefiles."""
    if (
        len(data) < 100
        or struct.unpack_from(">I", data)[0] != 9994
        or struct.unpack_from("<I", data, 32)[0] != 5
    ):
        raise ValueError("Expected a polygon shapefile")
    at = 100
    while at < len(data):
        size = 2 * struct.unpack_from(">I", data, at + 4)[0]
        at += 8
        shape, n, p = struct.unpack_from("<I32xII", data, at)
        if shape != 5 or not (1 <= n <= p < 1500000 and 44 + 4 * n + 16 * p == size and at + size <= len(data)):
            raise ValueError("Invalid polygon")
        edges = np.frombuffer(data, dtype="<u4", count=n, offset=at + 44)
        vertices = np.frombuffer(data, dtype="<f8", count=p * 2, offset=at + 44 + 4 * n).reshape(-1, 2)
        if edges[0] or np.any(edges >= p) or np.any(edges[:-1] >= edges[1:]):
            raise ValueError("Invalid polygon sections")
        if not np.all(np.isfinite(vertices)) or np.any(np.abs(vertices) > [180.001, 90.001]):
            raise ValueError("Invalid WGS84 position")
        for a, b in zip(edges, (*edges[1:], p)):
            ring = vertices[a:b]
            if len(ring) < 4 or np.any(ring[0] != ring[-1]):
                raise ValueError("Unclosed coast")
            yield ring
        at += size


def coverage(polygons, w=WIDTH, h=HEIGHT):
    """Scan all ring edges using the even-odd rule. Ignore horizontal edges."""
    v = np.concatenate([np.column_stack((ring[:-1], ring[1:])) for ring in polygons])
    v = (v + [180, -90, 180, -90]) * [w / 360, -h / 180, w / 360, -h / 180]
    x0, y0, x1, y1 = v.T
    low = np.maximum(0, np.ceil(np.minimum(y0, y1) - 0.5)).astype(int)
    high = np.minimum(h, np.ceil(np.maximum(y0, y1) - 0.5)).astype(int)
    length = np.maximum(0, high - low)
    index = np.repeat(np.arange(len(low)), length)
    rows = np.arange(len(index)) + (low - np.cumsum(length) + length)[index]
    k = (rows + 0.5 - y0[index]) / (y1[index] - y0[index])
    cols = np.clip(np.ceil(x0[index] + k * (x1[index] - x0[index]) - 0.5), 0, w).astype(int)
    parity = np.zeros((h, w + 1), np.uint8)
    np.bitwise_xor.at(parity, (rows, cols), 1)
    np.bitwise_xor.accumulate(parity, axis=1, out=parity)
    if np.any(parity[:, -1]):
        raise ValueError("Unpaired crossings")
    return parity[:, :w] != 0


def shoreline(root):
    def area(name):
        stem = "ne_50m_" + name
        return coverage(rings(member(root / (stem + ".zip"), stem + ".shp", 12 * 1024 * 1024)))

    land = area("land")
    land &= ~area("lakes")
    padded = np.pad(land, ((0, 0), (12, 12)), "wrap")
    d = nd.distance_transform_edt(padded) - nd.distance_transform_edt(~padded)
    signed = d[:, 12:-12] - np.sign(d[:, 12:-12]) * 0.5
    return np.clip(np.rint(128 + 20 * signed), 0, 255).astype(np.uint8)


def settlements(root):
    """Geonames cities1000. Exclude districts to limit double counting."""
    local = member(root / "cities1000.zip", "cities1000.txt", 100 * 1024 * 1024)
    seen = set()
    rows = []
    for line in local.splitlines():
        parts = line.split(b"\t")
        if len(parts) != 19:
            raise ValueError("Unexpected GeoNames record")
        if parts[7] not in {
            b"PPL",
            b"PPLA",
            b"PPLA2",
            b"PPLA3",
            b"PPLA4",
            b"PPLA5",
            b"PPLC",
            b"PPLG",
            b"STLMT",
        }:
            continue
        pop = int(parts[14])
        if pop < 1000 or not parts[17]:
            continue
        lat, lon = map(float, parts[4:6])
        key = parts[0]
        if key in seen or not (-180 <= lon <= 180 and -90 <= lat <= 90 and pop <= 100000000):
            raise ValueError("Invalid population record")
        seen.add(key)
        rows.append((lon, lat, pop, parts[17].decode("ascii")))
    return rows


def density(cities, groups, w=WIDTH, h=HEIGHT):
    # Maxima and local density are separate. A city has a bright center
    # and a wider, dimmer footprint. Neither claims live player counts.
    ordered = sorted(cities, key=lambda r: r[2])
    lon, lat, pop = np.array([r[:3] for r in ordered], dtype=np.float64).T
    zones = np.array([groups[r[3]] for r in ordered], np.uint8)
    col = np.floor((lon + 180) * (w / 360)).astype(int) % w
    row = np.clip(np.floor((90 - lat) * (h / 180)).astype(int), 0, h - 1)
    center = np.zeros((h, w), np.float32)
    np.add.at(center, (row, col), pop)
    zone = np.zeros_like(center, dtype=np.uint8)
    # A shared cell takes the time zone of its largest settlement.
    _, chosen = np.unique((row * w + col)[::-1], return_index=True)
    mask = len(row) - chosen - 1
    zone[row[mask], col[mask]] = zones[mask]
    west_east = 18
    nearest = nd.distance_transform_edt(
        np.pad(center == 0, ((0, 0), (west_east, west_east)), "wrap"),
        return_distances=False,
        return_indices=True,
    )
    rules = zone[nearest[0], (nearest[1] - west_east) % w][:, west_east:-west_east]

    def blur(a, sigma):
        return nd.gaussian_filter(a, sigma, mode=("nearest", "wrap"), truncate=3.0)

    near = blur(center, 0.61)
    mass = blur(center, 1.93)
    distant = blur(center, 5.25)
    pins = 1 - np.exp(-(center / 115000 + near / 112000 + mass / 590000))
    glow = 1 - np.exp(-(mass / 110000 + distant / 77000))
    return np.rint(pins * 255).astype(np.uint8), np.rint(glow * 255).astype(np.uint8), rules


def build(root, output):
    rows = settlements(root)
    if len(rows) < 100000:
        raise ValueError("Incomplete city table")
    catalog = (root / CIVIL_DATA).read_bytes()
    if sha256(catalog).hexdigest() != CIVIL_SHA:
        raise ValueError("Expected Python tzdata 2026.6, IANA release 2026f")
    with ZipFile(BytesIO(catalog)) as source:
        indexes, events = schedules((r[3] for r in rows), source=source)
    shore = shoreline(root)
    points, glow, clock = density(rows, indexes)
    # Byte order within each cell matches B8G8R8A8 in the game client.
    cells = np.stack((points, glow, shore, clock), axis=2)
    assert cells.shape == (HEIGHT, WIDTH, 4) and cells.dtype == np.uint8
    if output.exists():
        raise FileExistsError(output)
    with output.open("xb") as f:
        f.write(HEADER)
        f.write(struct.pack("<4I", WIDTH, HEIGHT, len(set(indexes.values())), len(events)))
        for event in events:
            f.write(struct.pack("<IBB", *event))
        cells.tofile(f)
    print(
        "Populated places",
        len(rows),
        "zones",
        len(indexes),
        "schedules",
        len(set(indexes.values())),
        "changes",
        len(events),
    )
    print("Time zone table runs through 2050. Refresh it for new civil time rules.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path, help="Directory with the Natural Earth and GeoNames data archives")
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    build(args.data, args.output)
