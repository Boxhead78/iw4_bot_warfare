"""Compare isolated hip-fire frames of a heartbeat sensor with a stock control.

Use PNG or PPM frames from the same lit scene, zoom and stance. The view
must include the full cyan display. Select a frame with no HUD overlap and
no target directly on the origin. A white origin, complete scan arc and
clear panel are separate checks. They can diverge when a mesh moves but
the projection tags stay behind. This does not certify target detection,
motion, sound or the aiming pose. The optional CLI uses NumPy and OpenCV
to read already captured game frames and never controls a game or desktop.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def _components(mask):
    import cv2

    _, labels, sizes, centers = cv2.connectedComponentsWithStats(mask.astype("uint8"))
    return [(sizes[i], centers[i], i) for i in range(1, len(sizes))], labels


def measure(frame):
    """Return coordinates relative to the illuminated display. Input is BGR8."""
    import cv2
    import numpy as np

    if frame is None or frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8:
        raise ValueError("Expected an 8-bit three-channel frame")
    rows, cols = frame.shape[:2]
    if rows < 240 or cols < 320:
        raise ValueError("The frame is too small to measure the sensor")
    # The unzoomed sensor sits near the center, below the sight. Exclude
    # minimap, sky and the lower corners of the HUD before color selection.
    ox, oy = cols // 6, rows // 2
    roi = frame[oy:, ox : 3 * cols // 4]
    b, g, r = np.moveaxis(roi.astype("int16"), -1, 0)
    panel = (b - r >= 15) & (g - r >= 10) & (abs(b - g) < 60) & (b > 54) & (g > 52)
    blobs, labels = _components(panel)
    panels = []
    for (x, y, width, height, area), _, key in blobs:
        if width < 90 or height < 68 or not 1.15 <= width / height <= 1.70:
            continue
        if area < 0.75 * width * height or x < 1 or y < 1:
            continue
        if x + width >= roi.shape[1] or y + height >= roi.shape[0]:
            continue
        panels.append(tuple(map(int, (x, y, width, height, key))))
    if len(panels) != 1:
        raise ValueError("Expected one complete unzoomed cyan display")
    x, y, width, height, key = panels[0]
    panel_rect = np.s_[y : y + height, x : x + width]
    mask = (labels[panel_rect] == key).astype("uint8")
    points = cv2.findNonZero(mask)
    hull = cv2.convexHull(points)
    hull_mask = np.zeros_like(mask)
    cv2.fillConvexPoly(hull_mask, hull, 1)
    margin = max(2, round(height * 0.03))
    kernel = np.ones((2 * margin + 1, 2 * margin + 1), dtype="uint8")
    inside = cv2.erode(hull_mask, kernel, borderValue=0) > 0
    b, g, r = b[panel_rect], g[panel_rect], r[panel_rect]
    shadows, _ = _components(inside & (np.maximum(b, g) < 55))
    dark = max((int(size[4]) for size, _, _ in shadows), default=0)

    arcs, _ = _components((b > 205) & (g > 215) & (r > 135) & (mask > 0))
    if not arcs:
        raise ValueError("The scan arc is missing")
    (left, top, span, depth, _), _, _ = max(arcs, key=lambda a: a[0][4])
    yy, xx = np.indices(mask.shape)
    # The warm return from a nearby player must not count as a white origin.
    white = (r > 210) & (g > 222) & (b > 188)
    focus = (abs(xx / width - 0.5) < 0.07) & (abs(yy / height - 0.86) < 0.065)
    marks, _ = _components(white & focus & (hull_mask > 0))
    dots = [
        (shape, center)
        for shape, center, _ in marks
        if 0.00085 <= shape[4] / (width * height) <= 0.005 and 0.61 <= shape[2] / shape[3] <= 1.70
    ]
    dot = max(dots, key=lambda a: a[0][4], default=None)
    return {
        "panel": [ox + x, oy + y, width, height],
        "obstruction": dark,
        "arc": [float(left / width), float(top / height), float(span / width), float(depth / height)],
        "origin": None if dot is None else [float(dot[1][0] / width), float(dot[1][1] / height)],
    }


def issues(reference, sample):
    """Report differences in panel fractions, using a clear reference frame."""

    def obstruction(data):
        width, height = data["panel"][2:]
        return data["obstruction"] > max(4, width * height * 0.00045)

    # Guard the control first so two equally broken recordings cannot pass.
    left, top, width, height = reference["arc"]
    origin = reference["origin"]
    if (
        obstruction(reference)
        or origin is None
        or abs(origin[0] - 0.50) > 0.035
        or abs(origin[1] - 0.86) > 0.035
        or not 0.10 <= top <= 0.16
        or not 0.10 <= left <= 0.20
        or not 0.65 <= width <= 0.76
        or not 0.18 <= height <= 0.27
    ):
        raise ValueError("The stock control lacks a complete and unobstructed scan")
    errors = []
    if obstruction(sample):
        errors.append("obstruction")
    if sample["origin"] is None or any(
        abs(a - b) > 0.025 for a, b in zip(origin, sample["origin"], strict=True)
    ):
        errors.append("origin")
    if any(
        abs(a - b) > tolerance
        for a, b, tolerance in zip(reference["arc"], sample["arc"], (0.035, 0.025, 0.04, 0.035), strict=True)
    ):
        errors.append("arc")
    return errors


def main():
    import cv2
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("frames", nargs="+", type=Path)
    args = parser.parse_args()
    outcomes = []
    for path in [args.control, *args.frames]:
        try:
            if path.suffix.lower() not in {".png", ".ppm"}:
                raise ValueError("Use lossless PNG or PPM frames")
            frame = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
            result = measure(frame)
            problems = issues(outcomes[0]["measurement"] if outcomes else result, result)
            outcomes.append({"path": str(path), "measurement": result, "errors": problems})
        except (ValueError, OSError, cv2.error) as error:
            if not outcomes:
                parser.error(f"Cannot use control {path} ({error})")
            outcomes.append({"path": str(path), "errors": [str(error)]})
    print(json.dumps(outcomes, indent=2))
    return int(any(row["errors"] for row in outcomes))


if __name__ == "__main__":
    raise SystemExit(main())
