"""Store the reviewed public pair in plain Git, and deploy full IW4 files.

The manifest describes the two *joined* payloads. Checkout parts are transport
only. Reject ambiguous sources, gaps, noncanonical tails and redirections.
No game restart, loader hook, LFS client or persistent cache is needed.
"""

import hashlib
import os
from pathlib import Path
import re


FILES = ("mod.ff", "bw_assets.iwd")
PART_BYTES = 48 * 1024 * 1024


def _regular(path: Path):
    if path.resolve() != path.absolute() or not path.is_file():
        raise ValueError(f"Unknown or redirected public payload: {path.name}")
    return path


def sources(runtime: Path, key: str) -> tuple[Path, ...]:
    if key not in FILES or runtime.resolve() != runtime.absolute() or not runtime.is_dir():
        raise ValueError("Invalid asset root or name")
    whole = runtime / key
    parts = sorted(runtime.glob(key + ".part*"))
    if not parts:
        return (_regular(whole),)
    if whole.exists() or whole.is_symlink() or len(parts) < 2:
        raise ValueError(f"Mixed or incomplete asset files: {key}")
    for n, part in enumerate(parts, 1):
        if part.name != f"{key}.part{n:03d}":
            raise ValueError(f"Unexpected part of {key}")
        size = _regular(part).stat().st_size
        if not (size == PART_BYTES or (n == len(parts) and 0 < size < PART_BYTES)):
            raise ValueError(f"Invalid length: {part.name}")
    return tuple(parts)


def blocks(runtime: Path, key: str):
    for part in sources(runtime, key):
        with part.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                yield block


def digest(runtime: Path, key: str) -> str:
    checksum = hashlib.sha256()
    for block in blocks(runtime, key):
        checksum.update(block)
    return checksum.hexdigest()


def read(runtime: Path, key: str) -> bytes:
    return b"".join(blocks(runtime, key))


def write_verified(runtime: Path, key: str, dest: Path, expected: str) -> Path:
    """Stage an ordinary file in a new location before touching a live copy."""
    if dest.resolve() != dest.absolute() or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Invalid build path or checksum")
    items = sources(runtime, key)
    if dest.name != key or dest.absolute().is_relative_to(runtime.absolute()):
        raise ValueError("Expected a separate staging folder")
    dest.parent.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256()
    with dest.open("xb") as target:
        own = os.fstat(target.fileno())
        try:
            for path in items:
                with path.open("rb") as source:
                    while block := source.read(1024 * 1024):
                        checksum.update(block)
                        target.write(block)
            target.flush()
            if checksum.hexdigest() != expected or digest(dest.parent, key) != expected:
                raise ValueError(f"Checksum mismatch: {key}")
        except BaseException:
            target.close()
            if dest.is_file() and os.path.samestat(own, dest.lstat()):
                dest.unlink()
            raise
    return dest


def export(runtime: Path, dest: Path, expected: dict[str, str]):
    """Write a new checkout directory after validating a public build."""
    if (dest.exists() or dest.resolve() != dest.absolute() or dest.absolute().is_relative_to(runtime.absolute())
            or set(expected) != set(FILES)):
        raise ValueError("Expected a new folder for the two public assets")
    for key in FILES:
        if sources(runtime, key) != (runtime / key,) or digest(runtime, key) != expected[key]:
            raise ValueError("Expected a matching unsplit build")
    meta = _regular(runtime / "manifest.json").read_bytes()
    dest.mkdir()
    for key in FILES:
        flat = (runtime / key).stat().st_size <= PART_BYTES
        with (runtime / key).open("rb") as source:
            n = 0
            while block := source.read(PART_BYTES):
                n += 1
                name = key if flat else f"{key}.part{n:03d}"
                with (dest / name).open("xb") as sink:
                    sink.write(block)
        if digest(dest, key) != expected[key]:
            raise ValueError(f"Export did not match {key}")
    with (dest / "manifest.json").open("xb") as sink:
        sink.write(meta)
