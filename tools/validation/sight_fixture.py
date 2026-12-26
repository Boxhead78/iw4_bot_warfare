"""Blender-only markers for checking a first-person animation.

Invoke a separate background Blender with this script, followed by -- and
an empty test folder. These markers stand in for the G3 mesh in the lab.
The reference surfaces intentionally share the G3 texture signature for
comparison against that rig in the same scene. Never install these files.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arsenal_longarms import Rifle, FINISH  # noqa: E402
from validation.sight_projection import MARKS  # noqa: E402


def measure(path):
    if path.resolve() != path or not path.is_dir() or any(
            p.name != "build.log" or not p.is_file() for p in path.iterdir()):
        raise ValueError("Choose an unused directory for the sight fixture")
    p = Rifle()
    p.hands((29, 0, 1.31), (3, -1, 1.9), (5, 0, 0), "j_bolt", (9, 0, 1), (3, 0, 4))
    tints = {
        "laser": (1, 0.0001, 0.0001),
        "meas": (0.001, 1, 0.007),
        "blue": (0.001, 0.08, 1),
        "rose": (1, 0.001, 0.666),
        "cyan": (0.001, 1, 0.954),
    }
    for key, tint in tints.items():
        FINISH[key] = (tint, 0.02, 0.92)
    for x, half, z, radius, key in MARKS:
        for sign in (-1, 1):
            p.tube((x, half*sign, z), (x+0.127, half*sign, z), radius, key, 24)
    for i in range(13):
        p.box((i*0.9, 0, -0.77), (0.777, 0.84, 0.683),
              ["panel", "blued", "brass", "mark", "machined"][i % 5], 0.08)
    p.skin(path, "bw_g3", 1, (0, 0, 0), ratio=4)


if __name__ == "__main__":
    measure(Path(sys.argv[sys.argv.index("--")+1]))
