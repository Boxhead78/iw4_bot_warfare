"""Check arsenal text against a local IW4x language's font metrics, without rendering."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import arsenal_menu as ui


@dataclass(frozen=True)
class Sample:
    menu: str
    text: str
    font: int
    scale: float
    width: float
    height: float
    wrapped: bool = False


def metrics(zone):
    """Read advance widths only from the client's staged IW4x language zone."""
    source = zone.read_bytes()
    if source[:8] != b"IWffu100" or zone.name != "localized_code_post_gfx_mp.ff":
        raise ValueError("Expected the IW4x stage file localized_code_post_gfx_mp.ff")
    unpacker = zlib.decompressobj()
    data = unpacker.decompress(source[21:], 32 * 1024 * 1024)
    if not unpacker.eof:
        raise ValueError("Unexpected or oversized IW4x language zone")
    result = {}
    # The stage stores a 64-bit Font header and 24-byte glyphs. UI scales
    # are fractions of a 48-unit em. No textures or font data are exported.
    for font, name in ((3, b"smallFont"), (6, b"objectiveFont"), (9, b"hudBigFont")):
        offset = data.index(b"fonts/" + name + b"\0")
        height, count = struct.unpack_from("<ii", data, offset - 32)
        start = offset + len(name) + 7
        if not (10 <= height <= 120 and 95 <= count <= 4096 and start + count * 24 <= len(data)):
            raise ValueError(f"Unrecognized font metrics for UI font {font}")
        widths = {}
        for i in range(count):
            code, advance = struct.unpack_from("<H2xB", data, start + i * 24)
            widths[chr(code)] = 48 * advance / height
        if not all(widths.get(chr(code), 0) > 0 for code in range(32, 127)):
            raise ValueError(f"Incomplete ASCII widths for UI font {font}")
        result[font] = widths
    return result


def fixed_text():
    """Generated items occupy one line each. Exclude live class names and localized references."""
    for filename, contents in ui.files().items():
        menu = filename
        for line in contents.decode("ascii").splitlines():
            if match := re.search(r'menuDef \{ name "([^"]+)"', line):
                menu = match[1]
            if "itemDef " not in line or not (literal := re.search(r'\btext "([^"]+)"', line)):
                continue
            if literal[1].startswith("@"):
                continue
            box = re.search(r"\brect (-?[\d.]+) (-?[\d.]+) ([\d.]+) ([\d.]+)", line)
            if not box:
                # The lobby entry uses a dynamic Y position within its stock parent.
                if 'name "bw_lobby"' not in line:
                    raise ValueError(f"Missing rectangle in {menu}")
                continue
            left, _, width, height = map(float, box.groups())
            font = re.search(r"\btextfont (\d+)", line)
            size = re.search(r"\btextscale ([\d.]+)", line)
            if not font or not size:
                raise ValueError(f"Missing font information in {menu}")
            if button := re.search(r'name "(bw_(?:offer|pick|fit)_\w+)"', line):
                # Reserve the right part of this button for the level or lock indicator.
                if button[1].startswith("bw_offer_"):
                    width -= 64 + (24 if menu == "bw_specialist" else 71)
                else:
                    # Left anchored native rows end at the first pixel
                    # of the lock badge or the Bling conflict label.
                    stop = 146 if button[1].startswith("bw_fit_") else 162
                    width = min(width, stop - left)
            if inset := re.search(r"\btextalignx ([\d.]+)", line):
                width -= float(inset[1])
            if inset := re.search(r"\btextalignx -([\d.]+)", line):
                width -= float(inset[1])
            yield Sample(menu, re.sub(r"\^[0-9]", "", literal[1]), int(font[1]), float(size[1]), width, height,
                         "autowrapped" in line)


def quick_text():
    """Long combinations in the ten-row in-match menu and the weapon statistics panel."""
    source = (ROOT / "ui_mp/scriptmenus/bw_arsenal.menu").read_text(encoding="ascii")
    line = float(re.search(r"textfont 3 textscale ([\d.]+) forecolor", source)[1])
    _, labels, attachments, levels, rewards, _ = ui.catalog()
    for gun in levels:
        yield Sample("weapon description", ui.variant_note(gun, labels), 3, .375, 190, 36, True)
        yield Sample("weapon title", labels[gun], 9, .375, 194, 20)
    for part, description in ui.MOUNT_NOTES.items():
        yield Sample("attachment title", attachments[part], 3, .375, 128, 20)
        yield Sample("attachment function", description, 3, .375, 128, 62, True)
    for task in ["Kills with this weapon", *(title for _, title in ui.TASKS.values())]:
        yield Sample("attachment challenge", task, 3, .375, 192, 20)
    yield Sample("attachment count", "1000 / 1000", 3, .375, 82, 20)
    for reward in rewards.values():
        for prefix in ("Select  ", "Deploy  "):
            yield Sample("ready list", prefix + reward.name, 3, line, 208, 20)
        yield Sample("ready details", reward.description, 3, .375, 272, 44, True)
        yield Sample("ready title", reward.name, 9, .45, 272, 27)
        yield Sample("package title", reward.name, 9, .46, 226, 25)
        yield Sample("package details", reward.description, 3, .375, 223, 72, True)
    yield Sample("ready note", "Select for the reward key or deploy immediately.", 3, .35, 260, 48, True)
    yield Sample("package count", "16-30 / 30", 3, .33, 69, 20)
    yield Sample("package price", "40 unlock points", 3, .375, 291, 20)


def overflow(item, fonts):
    def line_width(s):
        return sum(fonts[item.font][char] for char in s) * item.scale

    lines = [item.text]
    if item.wrapped:
        lines = [""]
        for word in item.text.split():
            extended = (lines[-1] + " " + word).lstrip()
            if lines[-1] and line_width(extended) > item.width:
                lines.append(word)
            else:
                lines[-1] = extended
    return max(0, max(map(line_width, lines)) - item.width, 48 * item.scale * len(lines) - item.height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zones", nargs="+", type=Path)
    fixed, quick = list(fixed_text()), list(quick_text())
    if not fixed or not quick:
        raise ValueError("Expected generated and in-match labels")
    failures = 0
    for zone in parser.parse_args().zones:
        fonts = metrics(zone)
        total = 0
        for sample in [*fixed, *quick]:
            excess = overflow(sample, fonts)
            if excess > .01:
                print(f"{sample.menu}: {sample.text!r} exceeds its box by {excess:.1f} units")
                total += 1
        print(f"{zone.parent.name}: {len(fixed)} fixed labels, {len(quick)} samples, {total} overflows")
        failures += total
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
