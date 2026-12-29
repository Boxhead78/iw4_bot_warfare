"""Check in-game armory art on diagnostic HUD sheets. Never ship these menus."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

GROUPS = ("card_bw_", "hud_bw_", "bw_key_", "bw_obit_", "bw_badge_")
SILHOUETTES = ("hud_bw_", "bw_key_", "bw_obit_")


def pages(zone):
    """Read the actual build, including any weapons added after this test."""
    keys = [line.partition(",")[2] for line in zone.splitlines() if line.startswith("material,")]
    keys = [key for key in keys if key.startswith(GROUPS)]
    for key, count in Counter(keys).items():
        if count != 1 or not re.fullmatch(r"[a-z0-9_]+", key):
            raise ValueError(f"invalid or repeated material {key!r}")
    cards = {key.removeprefix("card_bw_") for key in keys if key.startswith("card_bw_")}
    hud = {key.removeprefix("hud_bw_") for key in keys if key.startswith("hud_bw_")}
    if cards != hud:
        raise ValueError(f"unpaired class and HUD art {sorted(cards ^ hud)}")
    sheets = []
    for group in GROUPS:
        names = sorted(k for k in keys if k.startswith(group))
        if not names:
            raise ValueError(f"missing group {group}")
        sheets.extend(names[i : i + 35] for i in range(0, len(names), 35))
    return sheets


def center(cell):
    return 48 + cell % 7 * 90, 48 + cell // 7 * 88


def menus(sheets):
    """Generate test-only panels in a stable order for the isolated observer."""
    for index, names in enumerate(sheets):
        lines = [
            (
                f'{{ menuDef {{ name "bw_probe_sheet{index}" rect 0 0 640 480 4 4 popup visible 1 '
                "itemDef { rect -320 -240 640 480 2 2 style 3 decoration visible 1 "
                'forecolor .16 .16 .16 1 background "white" } '
            )
        ]
        for cell, key in enumerate(names):
            if not re.fullmatch("[a-z0-9_]+", key):
                raise ValueError("invalid test material")
            w, h = (56, 56) if key.startswith("bw_badge_") else (80, 40)
            x, y = center(cell)
            lines.append(
                f" itemDef {{ rect {x - 320 - w // 2} {y - 240 - h // 2} {w} {h} 2 2 style 3 decoration visible 1 "
                f'forecolor 1 1 1 1 background "{key}" }}'
            )
        yield "\n".join([*lines, "} }"])


def measure(rgb, cell):
    h, w, channels = rgb.shape
    if channels != 3 or h < 480 or w * 3 < h * 4:
        raise ValueError("expected an RGB capture at least 640 by 480 in 4:3 or wider")
    scale = h / 480
    cx, cy = center(cell)
    x = w / 2 + (cx - 320) * scale
    y = cy * scale
    tile = rgb[int(y - 33 * scale) : int(y + 33 * scale), int(x - 43 * scale) : int(x + 43 * scale)]
    mask = np.max(np.abs(tile.astype(np.int16) - 40), axis=2) > 12
    foreground = int(mask.sum())
    white = int((tile[mask].min(axis=1) > 231).sum())
    return foreground, white, mask.size


def verify(sheets, frames, log):
    names = {key for sheet in sheets for key in sheet}
    if not names or sum(map(len, sheets)) != len(names) or len(frames) != len(sheets):
        raise ValueError("incomplete or repeated coverage")
    resolved = set(re.findall(r"^BWDRAW88 find ([a-z0-9_]+) \d+ -1 1\r?$", log, re.MULTILINE))
    if resolved != names:
        raise ValueError(f"unexpected material lookup set {sorted(resolved ^ names)}")
    seen, counts, errors = set(), {}, {}
    dimensions = None
    for sheet, capture in zip(sheets, frames, strict=True):
        with Image.open(capture) as image:
            if dimensions is not None and image.size != dimensions:
                raise ValueError("mixed capture dimensions")
            dimensions = image.size
            pixels = np.asarray(image.convert("RGB"))
        checksum = hashlib.sha256(pixels.tobytes()).hexdigest()
        if checksum in seen:
            raise ValueError("repeated sheet image")
        seen.add(checksum)
        for cell, key in enumerate(sheet):
            ink, white, area = measure(pixels, cell)
            counts[key] = (ink, white)
            if ink <= 55 or ink > 0.9 * area:
                errors[key] = "empty or obscured"
            elif key.startswith(SILHOUETTES) and white < 0.15 * ink:
                errors[key] = "dark silhouette"
    return {"cells": len(counts), "min_pixels": min(p[0] for p in counts.values()), "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zone", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--menus", action="store_true")
    parser.add_argument("frames", nargs="*", type=Path)
    args = parser.parse_intermixed_args()
    sheets = pages(args.zone.read_text("utf-8-sig"))
    if args.menus:
        print("\n".join(menus(sheets)))
        return 0
    if not args.log:
        parser.error("--log is required to check runtime lookups")
    result = verify(sheets, args.frames, args.log.read_text("latin1"))
    print(json.dumps(result, sort_keys=True))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
