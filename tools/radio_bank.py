"""Verify the private voice bank without adding recordings to the repository."""
from __future__ import annotations

import argparse
import csv
import io
import re
import struct
import wave
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path

import strike_radio

ROOT = Path(__file__).resolve().parents[1]
TABLE = "mp/bw_radio.csv"
NATIVE_TABLE = "mp/bw_radio_native.csv"
NATIVE_INDEX = Path(__file__).with_name("radio_native.csv")
INDEX = Path(__file__).with_name("radio_bank.csv")
ROLES = ("us", "ns", "uk", "ab", "pg", "ru", "iw5_us", "iw5_uk", "iw5_ru", "iw5_fr", "iw5_ic", "iw5_pc", "iw5_af")
LOCALES = ("de", "en")
EVENTS = tuple(k.removeprefix("bw_radio_") for k in strike_radio.NAMES)
LABELS = tuple(sorted(f"bw_call_{role}_1mc_{event}" for role in ROLES for event in EVENTS))
PREFIX = "userraw/sound/bw_dispatch/"
RATE = 22050
MAX_FRAMES = 32 * RATE
MAX_BYTES = 44 + 2 * MAX_FRAMES
COLUMNS = ["alias", "de_frames", "de_crc32", "en_frames", "en_crc32"]


@dataclass(frozen=True)
class Sample:
    frames: int
    checksum: int

    @property
    def duration(self) -> int:
        return (self.frames * 1000 + RATE - 1) // RATE


def inspect(data: bytes, name: str) -> Sample:
    if len(data) > MAX_BYTES or len(data) < 44:
        raise ValueError(f"Invalid file size: {name}")
    chunks = struct.unpack_from("<4sI4s4sIHHIIHH4sI", data)
    if chunks != (b"RIFF", len(data) - 8, b"WAVE", b"fmt ", 16, 1, 1, RATE, 2 * RATE,
                  2, 16, b"data", len(data) - 44):
        raise ValueError(f"Expected canonical mono 16-bit PCM at {RATE} Hz: {name}")
    with wave.open(io.BytesIO(data), "rb") as wav:
        frames = wav.getnframes()
    if not RATE // 2 <= frames <= MAX_FRAMES or len(data) != 44 + frames * 2:
        raise ValueError(f"Invalid duration or truncated audio: {name}")
    if not any(abs(x) > 1024 for x in memoryview(data)[44:].cast("h")):
        raise ValueError(f"No speech level detected: {name}")
    return Sample(frames, zlib.crc32(data))


def recording(name: str) -> str:
    """Share only pre-approved stock calls within one team and event type."""
    prefix, event = name.split("_1mc_")
    state, reward = event.split("_", 1)
    group = "general"
    if reward in ("gunship", "stealthhelo"):
        group = "heli"
    elif reward in ("napalm", "hellstorm", "hunter", "reaper", "swarm", "strafe", "dragonfire"):
        group = "airstrike"
    elif reward in ("advanced", "recon"):
        group = "uav"
    elif reward == "osprey":
        group = {"ready": "general", "friendly": "airdrop", "enemy": "airstrike"}[state]
    elif state == "friendly" and reward in ("guardian", "ims", "sam"):
        group = "online"
    elif state == "friendly" and reward == "vest":
        group = "carepackage"
    elif reward in ("escort", "jugger", "reconarmor", "trap"):
        group = "carepackage" if state == "ready" else "airdrop"
    elif reward == "overwatch":
        group = "littlebird"
    elif reward == "remote":
        group = "emplaced" if state == "friendly" else "sentrygun"
    if prefix.startswith("bw_call_iw5_"):
        if reward in ("advanced", "escort", "assaultdrone", "jugger", "moab",
                      "osprey", "overwatch", "recon", "strafe", "trap"):
            group = reward
        if reward == "reconarmor":
            group = "jugger"
        if reward == "sam" and (state != "friendly" or prefix == "bw_call_iw5_uk"):
            group = "sam"
        if state == "ready" and reward in ("ims", "vest", "remote"):
            group = reward
    return f"{prefix}_1mc_{state}_{group}"


def recordings() -> tuple[str, ...]:
    return tuple(sorted({recording(name) for name in LABELS}))


def validate(rows: dict[str, tuple[Sample, Sample]]) -> None:
    if set(rows) != set(LABELS):
        raise ValueError(f"Unexpected or missing events: {sorted(set(rows) ^ set(LABELS))[:3]}")
    for name, pair in rows.items():
        if len(pair) != 2 or any(not RATE // 2 <= s.frames <= MAX_FRAMES or
                                 not 0 <= s.checksum < 2**32 for s in pair):
            raise ValueError(f"Invalid row: {name}")
    calls = {}
    for name, pair in rows.items():
        key = recording(name)
        if calls.setdefault(key, pair) != pair:
            raise ValueError(f"Inconsistent stock recording: {key}")
    de, en = ({row[i] for row in calls.values()} for i in range(2))
    if de & en:
        raise ValueError("Identical recordings in different language banks")
    if len(de) != len(calls) or len(en) != len(calls):
        raise ValueError("Unexpected reuse across stock calls or listening teams")


def index(path: Path = INDEX) -> dict[str, tuple[Sample, Sample]]:
    rows = {}
    with path.open(encoding="ascii", newline="") as src:
        reader = csv.reader(src)
        if next(reader, None) != COLUMNS:
            raise ValueError("Invalid voice bank header")
        for name, a, b, c, d in reader:
            if name in rows:
                raise ValueError(f"Duplicate row: {name}")
            if not all(re.fullmatch(r"[0-9a-f]{8}", token) for token in (b, d)):
                raise ValueError(f"Invalid CRC32 format: {name}")
            rows[name] = (Sample(int(a), int(b, 16)), Sample(int(c), int(d, 16)))
    validate(rows)
    return rows


def timing(rows=None) -> bytes:
    if rows is None:
        rows = index()
    validate(rows)
    # The server cannot assume a language. Each client plays exactly one file to EOF.
    return "".join(f"{key},{max(sample.duration for sample in rows[key])}\n" for key in LABELS).encode("ascii")


def native_timing(path: Path = NATIVE_INDEX) -> bytes:
    """Upper bound across installed variants which outlast the stock three-second lock."""
    rows = {}
    with path.open(encoding="ascii", newline="") as src:
        for name, duration in csv.reader(src):
            if (not re.fullmatch(r"(?:iw[35]_)?[a-z]{2}_1mc_[a-z0-9_]+", name)
                    or name in rows or not 2950 < int(duration) <= 32000):
                raise ValueError(f"Invalid native call duration: {name}")
            rows[name] = int(duration)
    if not rows:
        raise ValueError("No extended native call durations")
    return "".join(f"{name},{rows[name]}\n" for name in sorted(rows)).encode("ascii")


def catalogue(bank: Path, output: Path) -> None:
    bank = bank.resolve(strict=True)
    if bank.is_relative_to(ROOT) or output.exists():
        raise ValueError("Use a private source folder and a new index path")
    rows = {}
    for locale in LOCALES:
        folder = bank / locale
        if folder.resolve() != folder or {p.name for p in folder.iterdir()} != {k + ".wav" for k in recordings()}:
            raise ValueError(f"Unexpected files or missing language: {locale}")
    physical = {}
    for name in recordings():
        files = [bank / locale / (name + ".wav") for locale in LOCALES]
        if any(f.resolve() != f or not f.is_file() or f.stat().st_size > MAX_BYTES for f in files):
            raise ValueError(f"Invalid source path: {name}")
        physical[name] = tuple(inspect(f.read_bytes(), str(f)) for f in files)
    rows = {name: physical[recording(name)] for name in LABELS}
    validate(rows)
    with output.open("x", encoding="ascii", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(COLUMNS)
        for name, (de, en) in rows.items():
            writer.writerow([name, de.frames, f"{de.checksum:08x}", en.frames, f"{en.checksum:08x}"])


def verify(archive: Path, locale: str, rows=None) -> int:
    if rows is None:
        rows = index()
    validate(rows)
    i = LOCALES.index(locale)
    with zipfile.ZipFile(archive) as pack:
        expected = {f"{PREFIX}{locale}/{recording(name)}.wav": rows[name][i] for name in LABELS}
        if len(pack.infolist()) != len(expected) or set(pack.namelist()) != set(expected):
            raise ValueError("Incomplete, duplicated or incorrect language package")
        for path, target in expected.items():
            if pack.getinfo(path).file_size != target.frames * 2 + 44 or inspect(pack.read(path), path) != target:
                raise ValueError(f"Language, event or recording mismatch: {path}")
    return len(expected)


def pack(bank: Path, locale: str, output: Path, rows=None) -> None:
    if rows is None:
        rows = index()
    bank = bank.resolve(strict=True)
    if bank.is_relative_to(ROOT) or output.resolve().is_relative_to(ROOT) or output.exists():
        raise ValueError("Use a private input folder and a new archive outside the checkout")
    validate(rows)
    i = LOCALES.index(locale)
    # Only publish a complete archive. A failed build never replaces another package.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream, "w") as archive:
                required = {recording(name): rows[name][i] for name in LABELS}
                for name in sorted(required):
                    path = bank / locale / (name + ".wav")
                    if path.resolve() != path or not path.is_file() or path.stat().st_size > MAX_BYTES:
                        raise ValueError(f"Invalid source path: {path}")
                    data = path.read_bytes()
                    if inspect(data, str(path)) != required[name]:
                        raise ValueError(f"Unexpected local recording: {path}")
                    archive.writestr(zipfile.ZipInfo(PREFIX + locale + "/" + path.name), data,
                                     compress_type=zipfile.ZIP_DEFLATED)
            stream.flush()
            verify(output, locale, rows)
        except BaseException:
            stream.close()
            output.unlink()
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("index", "pack", "verify"))
    cli.add_argument("path", type=Path)
    cli.add_argument("--locale", choices=LOCALES)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.action != "index" and not args.locale:
        cli.error("--locale is required for verification and packing")
    if args.action != "verify" and not args.output:
        cli.error("--output is required for a new index or archive")
    if args.action == "index":
        catalogue(args.path, args.output)
    elif args.action == "pack":
        pack(args.path, args.locale, args.output)
    else:
        print("Verified recordings:", verify(args.path, args.locale))
