"""Synthetic HUD audio tests. No game recordings are read by this suite."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_audio as sound
import field_local as loc
import field_text_audio as pulses


def recording(name, filename, *, rate=44100, size=48, flags=0x1A98):
    zone = loc.Zone.__new__(loc.Zone)
    sample = b"\x01\x10" * 24
    header = bytearray(56)
    struct.pack_into("<HHIIHH", header, 0, 1, 1, rate, 88200, 2, 16)
    struct.pack_into("<I", header, 24, size)
    struct.pack_into("<Q", header, 48, pulses.INLINE - 1)
    zone.b = (
        struct.pack("<3Q", pulses.INLINE, pulses.INLINE, 1)
        + name.encode("ascii")
        + b"\0"
        + pulses.TAKE.pack(
            100,
            0,
            0,
            0,
            0,
            pulses.INLINE,
            0,
            0.125,
            0.25,
            0.875,
            1.125,
            500000,
            2500000,
            0,
            flags,
            1,
            1,
            0,
            0,
            0,
            170,
            0,
            0,
            0,
            260,
        )
        + header
        + b"user_interface/"
        + filename.encode("ascii")
        + b"\0"
        + sample
    )
    return zone


class PulseTests(unittest.TestCase):
    def test_literal_alias_and_private_sample_preserve_timing_and_mix(self):
        pairs = {}
        for name, file in zip(sound.TEXT_CUES, pulses.FILES, strict=True):
            raw, props = pulses._cue(recording(name, file), name, file)
            self.assertEqual(raw, b"\x01\x10" * 24)
            pairs[name] = raw, props
        packed = loc.payload(sound.fixture(pairs))
        for name in sound.TEXT_CUES:
            label = name.encode() + b"\0"
            self.assertEqual(1, packed.count(label))
            take = packed.index(label) + len(label)
            self.assertEqual(
                struct.unpack_from("<6f", packed, take + 28), (0.125, 0.25, 0.875, 1.125, 500000, 2500000)
            )
            self.assertEqual(struct.unpack_from("<I", packed, take + 56)[0], 0x1A98)
            ref = packed.index(("bw_" + name[3:] + ".wav\0").encode())
            self.assertEqual(struct.unpack_from("<11i", packed, ref - 44)[3:9], (48, 44100, 16, 1, 24, 2))

    def test_other_literal_names_and_invalid_ranges_refused(self):
        for name in ("ui_text_type", "ui_pulse_text", "ui_pulse_text_delete_1"):
            with self.assertRaises(ValueError):
                sound.alias(name, bytes(4))
        for gain in ((1.0, 0.5), (0.9, 1.1), (0.5,), ()):
            with self.assertRaises(ValueError):
                sound.alias("bw_test", bytes(4), gain=gain)

    def test_damage_is_not_treated_as_silence(self):
        name, file = sound.TEXT_CUES[0], pulses.FILES[0]
        for options in ({"rate": 11025}, {"size": 47}, {"size": 50}, {"flags": 0x1A99}):
            with self.assertRaises(ValueError):
                pulses._cue(recording(name, file, **options), name, file)
        zone = recording(name, file)
        zone.b += zone.b
        with self.assertRaises(ValueError):
            pulses._cue(zone, name, file)
