"""Synthetic block checks for the optional, locally supplied T5 effects."""

import struct
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_classic_io as archive


def take(channels=1, blocks=1, rate=48023):
    header = [0] * 15
    raw = bytes(262 * channels * blocks)
    header[2:5] = blocks * 512, rate, channels
    header[8], header[13] = 6, len(raw)
    return header, raw


class ClassicLoopTests(unittest.TestCase):
    def test_wave_preserves_rate_count_and_channel_order(self):
        for channels in (1, 2):
            h, raw = take(channels, 2)
            result = archive.msadpcm(h, raw)
            self.assertEqual(result[:4], b"RIFF")
            self.assertEqual(struct.unpack_from("<I", result, 4)[0], len(result) - 8)
            self.assertEqual(result[8:16], b"WAVEfmt ")
            fmt = struct.unpack_from("<IHHIIHHHHH", result, 16)
            self.assertEqual(
                fmt, (50, 2, channels, 48023, 48023 * channels * 262 // 512, 262 * channels, 4, 32, 512, 7)
            )
            self.assertEqual(
                struct.unpack_from("<4sII4sI", result, 70), (b"fact", 4, 1024, b"data", len(raw))
            )
            self.assertEqual(result[90:], raw)

    def test_stream_header_padding_length_and_codec(self):
        h, raw = take(blocks=2)
        h[1] = 1
        h[5:8] = 2096, 67072, 536576
        data = struct.pack("<14I", *h[1:]) + bytes(2096 - 56) + raw
        self.assertEqual(archive.streamed_adpcm(data), (tuple(h), b"", raw))
        for bad in (data[:12], data[:-1], data + b"x", data[:100] + b"x" + data[101:]):
            with self.assertRaises(ValueError):
                archive.streamed_adpcm(bad)
        for word in (1, 5, 6, 7, 8, 12, 14):
            changed = h.copy()
            changed[word] += 1
            with self.assertRaises(ValueError):
                archive.streamed_adpcm(struct.pack("<14I", *changed[1:]) + data[56:])

    def test_wrong_size_format_and_predictor(self):
        h, raw = take(2, 2)
        for k, bad in ((2, 1025), (3, 0), (4, 3), (8, 7), (11, 4), (12, 1), (13, len(raw) - 1)):
            changed = h.copy()
            changed[k] = bad
            with self.assertRaises(ValueError):
                archive.msadpcm(changed, raw)
        with self.assertRaises(ValueError):
            archive.msadpcm(h[:-1], raw)
        with self.assertRaises(ValueError):
            archive.msadpcm(h, raw[:-1])
        for offset in (0, 1, 524, 525):
            damaged = bytearray(raw)
            damaged[offset] = 7
            with self.assertRaisesRegex(ValueError, "predictor"):
                archive.msadpcm(h, bytes(damaged))

    @patch.object(archive.subprocess, "run")
    def test_loop_must_have_exact_frame_count(self, decode):
        h, raw = take(2)
        voices = object.__new__(archive.Voices)
        voices.waves = {"sample": (h, b"", raw)}
        for frames in (511, 513):
            decode.return_value = SimpleNamespace(returncode=0, stderr=b"", stdout=bytes(frames * 8))
            with self.assertRaises(ValueError):
                voices.pcm("bo", "sample")
        decode.return_value = SimpleNamespace(returncode=0, stderr=b"", stdout=bytes(512 * 8))
        data, rate = voices.pcm("bo", "sample")
        self.assertEqual((data.shape, rate), ((512, 2), 48023))
        args = decode.call_args.args[0]
        self.assertEqual(args[args.index("-f") + 1], "wav")
        self.assertEqual(decode.call_args.kwargs["input"], archive.msadpcm(h, raw))

    @patch.object(archive.subprocess, "run")
    def test_no_fallback_to_another_format_or_partial_seek(self, decode):
        h, raw = take()
        voices = object.__new__(archive.Voices)
        for kind, index in ((6, b"abc"), (7, b""), (8, b"")):
            h[8] = kind
            voices.waves = {"sample": (h, index, raw)}
            with self.assertRaises(ValueError):
                voices.pcm("bo", "sample")
        decode.assert_not_called()


if __name__ == "__main__":
    unittest.main()
