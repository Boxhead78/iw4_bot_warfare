"""Bind the two native typewriter cues in a private overlay for map ports."""

from __future__ import annotations

import struct

import field_audio
import field_local

SOURCE = "zone/iw4x/stage/english/mp_rust.ff"
STAMP = "11290bda5257a32b308d29ef13e8f54cf97c5e8e1c5fc1bd5a252e78a546a378"
FILES = ("ui_computer_text_blip1x.wav", "ui_computer_text_delete1.wav")
INLINE = (1 << 64) - 1
TAKE = struct.Struct("<6Qi7fi4fiQ3f4xQ")


def _cue(source, name, filename):
    # The reviewed 64-bit zone stores the alias list and its PCM separately.
    # Require the full profile. An unsupported take must not become a silent or
    # incorrectly mixed game-wide UI sound.
    index, end = source.find(name, 24)
    if struct.unpack_from("<3Q", source.b, index) != (INLINE, INLINE, 1):
        raise ValueError(f"{name}: expected one take")
    fields = TAKE.unpack_from(source.b, end)
    if (
        fields[1:7] != (0, 0, 0, 0, INLINE, 0)
        or fields[13:20] != (0, 0x1A98, 1, 1, 0, 0, 0)
        or fields[21:24] != (0, 0, 0)
    ):
        raise ValueError(f"{name}: unexpected alias flags or mix")
    index, start = source.find("user_interface/" + filename, 56)
    spec = struct.unpack_from("<HHIIHH", source.b, index)
    size = struct.unpack_from("<I", source.b, index + 24)[0]
    if (
        spec != (1, 1, 44100, 88200, 2, 16)
        or not 0 < size <= 176400
        or size % 2
        or start + size > len(source.b)
        or struct.unpack_from("<Q", source.b, index + 48)[0] != INLINE - 1
    ):
        raise ValueError(f"{name}: unsupported loaded sound")
    return source.b[start : start + size], {
        "gain": fields[7:9],
        "pitch": fields[9:11],
        "near": fields[11],
        "reach": fields[12],
        "channel": fields[14] >> 9,
        "flags": fields[14] & 127,
        "rate": spec[2],
    }


def recordings(game):
    """Read only the approved local revision, including both volume ranges."""
    source = field_local.Zone(field_local.checked(game / SOURCE, STAMP))
    return {
        name: _cue(source, name, sample) for name, sample in zip(field_audio.TEXT_CUES, FILES, strict=True)
    }


def append(game, cache, order, inputs):
    """Leave map loading independent of the source map and its other assets."""
    pairs = recordings(game)
    entries = ["sound," + name for name in pairs]
    if set(order).intersection(entries):
        raise ValueError("Text cues already present")
    path = cache / "typewriter.ff"
    with path.open("xb") as f:
        f.write(field_audio.fixture(pairs))
    inputs.insert(0, path)
    order.extend(entries)
