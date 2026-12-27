"""Prepare the local client-only menu media from user-provided inputs.

This tool does no downloading. It will only write the specifically qualified
local resources. Do not include the output or private inputs in a release.
"""

from __future__ import annotations

import argparse
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import wave

FILES = {
    "userraw/briefing/operators.bgra": "0475a7b0412d0cbb89660f5dd6183089e5ad924f34f58fa8cd100ad3869825b6",
    "userraw/briefing/earth.dat": "2a75d17f0a955ee35b749774cf1a8b9db099e62a3fdb13b2b01b649a38c0d228",
    "userraw/sound/music/bw_frontend.wav": "839ff31801c7a5c27ba3ab12b48e7a43973136a4b81dbb292cec0b85d99d6f5a",
    "userraw/briefing/Credits.txt": "e677d59812da090b22d15bf1d8ac09bd88e42734926ae273615754fb134d72ad",
    "userraw/briefing/start.txt": "cbf588705ebb2459ce290a997f5c0da27ac17eedbc0c2e734533f326607679da",
}
CREDITS = """Geography and civil time in the multiplayer lobby

The animation estimates the number of people awake from settlement sizes
and a daily wake curve. The client uses its own clock. It collects no player
or location data.

City positions, population estimates and time zone names
GeoNames, cities1000, downloaded 2026-12-27
https://download.geonames.org/export/dump/
Creative Commons Attribution 4.0
https://creativecommons.org/licenses/by/4.0/
Modified by filtering localities and combining population into a density
grid with civil time regions and smooth light halos.

Coastlines and lakes
Made with Natural Earth, public domain
https://www.naturalearthdata.com/
Converted from Natural Earth 1:50m land and lake outlines to a distance grid.

Time zones
IANA Time Zone Database 2026f, public domain data
https://www.iana.org/time-zones
UTC offsets stored in a regional transition table for 2020 through 2050.
"""
PLATE = "b74320061ed742976ae17a78910c8244bd6e586547a46c5984318dda59293e25"
SOURCE = "c59016ce0e08db09512cf9084d55017896714bfdc9b3010b21f486ea658ee7dd"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unrecognized local input: {path.name}")
    return data


def decode(data, fmt, *options):
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-threads", "1", "-f", fmt, "-i", "pipe:0", *options, "pipe:1"],
        input=data,
        capture_output=True,
        check=True,
    ).stdout


def track(bank):
    import numpy as np
    from field_recordings import inspect_bank

    raw = checked(bank, SOURCE)
    (entry,) = [e for e in inspect_bank(raw) if e.key == 0x245126BC]
    if (entry.frames, entry.rate, entry.channels, entry.loop, entry.codec) != (5299201, 6, 2, 1, 8):
        raise ValueError("Unexpected local menu loop")
    data = raw[entry.offset : entry.offset + entry.length]
    if sha256(data).hexdigest() != "7fb156f56852f69ebdc3693ab6cc59f2fb709dc73aa8385ca32b97bfd6d377fa":
        raise ValueError("Unexpected audio payload")
    decoded = decode(data, "flac", "-f", "s16le")
    x = np.frombuffer(decoded, "<i2").reshape(-1, 2).copy()
    if len(x) != entry.frames or np.abs(x[-1].astype(int)).max() > 2:
        raise ValueError("Expected one trailing pad frame")
    # Keep the native 48 kHz rate and stereo width. Smooth just the 1.5 ms
    # immediately to either side of the loop boundary.
    x = x[:-1]
    fade = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 72))
    x[:72] = np.rint(x[:72] * fade[:, None])
    x[-72:] = np.rint(x[-72:] * fade[::-1, None])
    result = io.BytesIO()
    with wave.open(result, "wb") as stream:
        stream.setparams((2, 2, 48000, len(x), "NONE", "not compressed"))
        stream.writeframes(x.astype("<i2").tobytes())
    return result.getvalue()


def read_assets(operators, earth, bank):
    raw = checked(operators, PLATE)
    return {
        "userraw/briefing/start.txt": b"mods/mp_bots\n",
        "userraw/briefing/Credits.txt": CREDITS.encode("ascii"),
        "userraw/briefing/earth.dat": checked(earth, FILES["userraw/briefing/earth.dat"]),
        "userraw/briefing/operators.bgra": decode(
            raw, "image2pipe", "-an", "-vframes", "1", "-pix_fmt", "bgra", "-f", "rawvideo"
        ),
        "userraw/sound/music/bw_frontend.wav": track(bank),
    }


def publish(files, target):
    if set(files) != set(FILES) or any(sha256(data).hexdigest() != FILES[name] for name, data in files.items()):
        raise ValueError("Local menu output differs from the tested files")
    target.mkdir()
    for name, data in files.items():
        path = target / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as f:
            f.write(data)
        checked(path, FILES[name])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operators", type=Path, help="Local approved text-free artwork, PNG")
    cli.add_argument("earth", type=Path, help="Local atlas from frontend_atlas.py")
    cli.add_argument("bank", type=Path, help="User-supplied original sound bank")
    cli.add_argument("output", type=Path, help="New staging directory outside the game and repository")
    args = cli.parse_args()
    publish(read_assets(args.operators, args.earth, args.bank), args.output)
