"""Synthetic IWi records, map scopes and release wiring. No game files."""

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import classic_map_effects as fx
import classic_native
import classic_release


def image(flags=0xC0, sizes=(104, 72, 64, 56)):
    return (struct.pack("<4sBB3H4x8I", b"IWi\r", 11, flags, 8, 8, 1, *sizes, 0, 0, 0, 0)
            + bytes(range(56)))


class MapEffects(unittest.TestCase):
    def test_header_adapts_offsets_but_preserves_all_mips(self):
        src = image()
        dst = fx.iw4_image(src)
        self.assertEqual(struct.unpack_from("<4sIBB3H4I", dst),
                         (b"IWi\x08", 0x170, 11, 0, 8, 8, 1, 88, 56, 48, 40))
        self.assertEqual(dst[32:], src[48:])

    def test_unmipped_icon_remains_unmipped(self):
        dst = fx.iw4_image(image(0xC3, (104,) * 4))
        self.assertEqual(struct.unpack_from("<I", dst, 4), (0x173,))
        self.assertEqual(struct.unpack_from("<4I", dst, 16), (88,) * 4)

    def test_wrong_version_short_texture_and_invalid_mip_offsets_are_rejected(self):
        for src in (b"", image()[:-1], b"IWi\x08" + image()[4:], image(flags=0xC5),
                    image(sizes=(104, 64, 72, 56)), image(sizes=(104, 72, 64, 48))):
            with self.assertRaises(ValueError):
                fx.iw4_image(src)

    def test_native_loader_is_in_both_paths_exactly_once(self):
        lookup = "    const std::string fsGame = (*Game::fs_gameDirVar)->current.string;"
        marker = "  std::vector<std::string> FastFiles::ZonePaths;"
        load = "    Game::DB_LoadXAssets(data.data(), static_cast<unsigned int>(data.size()), sync);"
        src = "\n".join((marker, lookup, load, "", "    Scheduler::OnGameInitialized"))

        def render(code):
            return classic_native.render(classic_native.ZONES, code.encode()).decode()

        result = render(src)
        self.assertEqual(result.count("ClassicMapEffects::Append(data);"), 1)
        self.assertEqual(result.count("ClassicMapEffects::Location(file,"), 1)
        self.assertLess(result.index("ClassicMapEffects::Append"), result.index(load))
        self.assertLess(result.index("ClassicMapEffects::Append"), result.index("Dedicated::IsEnabled"))
        for bad in (src.replace(marker, ""), src.replace(lookup, ""), src + "\n" + lookup):
            with self.assertRaises(ValueError):
                render(bad)

    def test_map_build_needs_the_private_linker(self):
        with self.assertRaisesRegex(ValueError, "--oat"):
            classic_release.build({}, Path("."), black_ops=Path("."))


if __name__ == "__main__":
    unittest.main()
