"""Package a local game-camera still as an opaque, lossless GPU texture."""

import binascii
import csv
import functools
import hashlib
import json
from pathlib import Path
import re
import struct
import zlib

HEADER = struct.Struct("<8s6I")
SIGNATURE = b"IW4SHOT1"
MAP = re.compile(r"mp_[a-z0-9_]{1,37}")


def encode(path, aspect=None):
    """Keep actual capture dimensions. The lens ratio may be anamorphic."""
    with Path(path).open("rb") as stream:
        if stream.readline(16).strip() != b"P6":
            raise ValueError("Expected an uncompressed RGB game capture")
        dims = stream.readline(48).split()
        if len(dims) == 1:
            dims += stream.readline(24).split()
        width, height = (int(t) for t in dims)
        if not (320 <= width <= 8192 and 180 <= height <= 4320 and width * height <= 20_000_000):
            raise ValueError("Unsupported screenshot dimensions")
        if stream.readline(16).strip() != b"255":
            raise ValueError("Expected 8 bit components")
        raw = stream.read(width * height * 3 + 1)
    if len(raw) != width * height * 3:
        raise ValueError("Incorrect screenshot payload length")
    numerator, denominator = (width, height) if aspect is None else aspect
    if not (0 < denominator <= 8192 and 0 < numerator <= 16384 and 1 <= numerator / denominator <= 7):
        raise ValueError("Invalid lens ratio")
    buf = zlib.compress(raw, 1)
    header = HEADER.pack(SIGNATURE, width, height, numerator, denominator, len(buf), binascii.crc32(raw))
    return header + buf


def package(source, output, name, aspect=None):
    if not MAP.fullmatch(name):
        raise ValueError("Invalid map name")
    payload = encode(source, aspect)
    target = Path(output) / (name + ".bwi")
    with target.open("xb") as stream:
        stream.write(payload)
    return hashlib.sha256(payload).hexdigest()


ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "server/bw_maps.csv"
PIN = ROOT / "assets/briefings.json"
BASE = "userraw/briefings/"


def catalog():
    """Only paths derived from the server map list can be installed."""
    with LIST.open(encoding="ascii", newline="") as stream:
        names = [row["Map"] for row in csv.DictReader(stream)]
    if not names or len(set(names)) != len(names) or not all(MAP.fullmatch(key) for key in names):
        raise ValueError("Invalid or duplicate map identifier")
    return tuple(sorted(names))


def pins(path):
    data = json.loads(path.read_text(encoding="ascii"))
    if set(data) != set(catalog()):
        raise ValueError("Briefing list differs from the rotation inventory")
    result = {}
    for key, pair in data.items():
        if not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]:
            raise ValueError(f"Expected two camera projections for {key}")
        for folder, digest in zip(("", "wide/"), pair):
            if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise ValueError(f"Invalid digest for {key}")
            result[BASE + folder + key + ".bwi"] = digest
    return result


def inspect(path, wide):
    """Reject incomplete, padded or distorted local camera output before qualification."""
    if path.resolve(strict=True) != path or path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError(f"Unexpected camera file {path}")
    data = path.read_bytes()
    if len(data) < HEADER.size:
        raise ValueError(f"Missing camera header in {path}")
    signature, w, h, num, den, length, checksum = HEADER.unpack_from(data)
    if (signature != SIGNATURE or not 320 <= w <= 8192 or not 180 <= h <= 4320 or w * h > 20_000_000
            or not 0 < den <= 8192 or not 0 < num <= 16384 or len(data) != length + HEADER.size
            or (num * 9 != den * 32 if wide else num * 18 != den * 43)):
        raise ValueError(f"Wrong lens, size or format in {path}")
    stream = zlib.decompressobj()
    raw = stream.decompress(data[HEADER.size:], w * h * 3 + 1)
    if (not stream.eof or stream.unused_data or len(raw) != w * h * 3
            or binascii.crc32(raw) != checksum):
        raise ValueError(f"Failed RGB integrity check in {path}")
    return hashlib.sha256(data).hexdigest()


def measure(source):
    source = source.resolve(strict=True)
    return {key: [inspect(source / BASE / folder / (key + ".bwi"), bool(folder))
                  for folder in ("", "wide")] for key in catalog()}


@functools.lru_cache(maxsize=1)
def files():
    return pins(PIN)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("pack", help="Package one original frame without painting or resampling it")
    add.add_argument("source", type=Path)
    add.add_argument("output", type=Path)
    add.add_argument("map", choices=catalog())
    add.add_argument("--wide", action="store_true", help="The camera used a 32:9 projection")
    check = sub.add_parser("check", help="Validate both local camera passes for the entire rotation")
    check.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "pack":
        print(package(args.source, args.output, args.map, (32, 9) if args.wide else None))
    else:
        if measure(args.directory) != json.loads(PIN.read_text(encoding="ascii")):
            raise SystemExit("Lens files do not match the qualified local set")
        print(f"Verified {len(files())} camera frames")
