"""Produce the matching private x64 inventory source changes for IW4x r5562.

Use a separate, clean upstream checkout. No binary or game files are fetched.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

REVISION = "269806c267a97e4cf45728ab478a4d39e63f0f44"
EXECUTABLE = "76218b4965cb91de4577883effd77086dc6a51a7317e77275301a10b7b39bfde"
ORIGINALS = frozenset({
    "16d3252d9f974fd4a997d3921554d8a26b20bb1d266c6f1aed706dba4c4f611b",  # r5510
    "107f79604bd448cdab743fda361439d9ac1e9d8e5dc60056009c119c376f88d7",  # r5550
    "ed16e5ac936e5e489909b8d8ce6bdebf22c91b0caa37ae42caac567f33f1fdd0",  # r5562
})
# The module is local. A rebuild with a different compiler needs its own
# qualification. Never admit a test build with input simulation.
RELEASE = "1f53b53e54ed4ce35569d4d45c9e8111aa23c6457626477b237b03fa2e9ae1a0"
PROTOCOL = 0x429B
CAPACITY = 3072
MODULE = "iw4x.dll"
SOURCES = {
    "Components/Modules/Weapon.cpp": (
        "1419d12371d4b452032f8eee4b07a45d6c098ee2556e20f94de5ca9c685ae7cd",
        "0ac7b53f608ca1b7b265872c33daa726f93cb5b6b8afca41a5eca53927726944",
    ),
    "Components/Modules/Weapon.hpp": (
        "d447253c78ac9e8f881acec79529ea8d6cd95bf971f28cad67c1855409aa95cc",
        "6fe7134dcd737883d6d8c37456d9de9f9dc2c489eba0f8733d070e390dd406e1",
    ),
    "Game/Structs.hpp": (
        "8859d716ff282f8a993a67e86571bd5dad3078b2885ef45f8a4aac5bb1e172e8",
        "aa95d215813cd789e839e643070ca08953661d07577ccd3199596ecb17b60000",
    ),
}


def render(name: str, original: bytes) -> bytes:
    """Check normalized input AND output. Retain the checkout line endings."""
    before, after = SOURCES[name]
    data = original.replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != before:
        raise ValueError(f"Unexpected IW4x source revision in {name}")
    if name.endswith("Weapon.cpp"):
        extra = Path(__file__).with_name("inventory.inc").read_bytes().replace(b"\r\n", b"\n")
        data = data.replace(b"  void Weapon::PatchLimit()", extra.rstrip() + b"\n\n  void Weapon::PatchLimit()")
        data = data.replace(b"      PatchLimit();\n",
                            b'      PatchLimit();\n      if (!Flags::HasFlag("iw4x_legacydemo"))\n'
                            b'        ExtendInventoryFormat();\n')
    elif name.endswith("Weapon.hpp"):
        data = data.replace(b"WEAPON_LIMIT = 2400;", f"WEAPON_LIMIT = {CAPACITY};".encode("ascii"))
    else:
        data = data.replace(b"#define PROTOCOL 0x99", f"#define PROTOCOL 0x{PROTOCOL:X}".encode("ascii"))
    if sha256(data).hexdigest() != after:
        raise ValueError(f"Unexpected inventory implementation in {name}")
    return data.replace(b"\n", b"\r\n") if b"\r\n" in original else data


def prepare_source(checkout: Path):
    root = checkout.resolve(strict=True)

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args]).decode("utf-8").strip()

    if (git("rev-parse", "HEAD") != REVISION or git("status", "--porcelain")
            or Path(git("rev-parse", "--show-toplevel")).resolve() != root):
        raise ValueError("Provide a clean checkout of the pinned IW4x revision")
    writes = {}
    for name in SOURCES:
        path = root / "src" / name
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
            raise ValueError("Use direct, independent source files")
        writes[path] = render(name, path.read_bytes())
    for path, data in writes.items():
        path.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    prepare_source(parser.parse_args().checkout)
