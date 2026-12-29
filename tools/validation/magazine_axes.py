"""Verify the live magazine transform including IW4's animation weight.

Use magazine_contact.inspect(trace(path), ...) for diagnostic recordings with
BWAXIS92. Use magazine_contact.trace for recordings of the raw quaternion only.
A weighted recording must have one matching transform per sampled visible
magazine. There is no fallback to another frame or an estimated weight.

The axes come from the engine's animation matrix. They are not independent
measurements of the rendered vertices. Check the visible motion too.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import zip_longest

import numpy as np

if __package__:
    from . import magazine_contact as contact
else:
    import magazine_contact as contact


@dataclass(frozen=True)
class Pose:
    position: np.ndarray
    quaternion: np.ndarray
    hidden: bool
    weight: float
    axes: np.ndarray

    def local(self, points):
        # The rows are the camera-space basis vectors. A transpose inverts
        # only a rigid rotation, which checked_pose verifies before use.
        return (points - self.position) @ self.axes.T


def checked_pose(joint, weight, axes):
    """Cross-check a recorded transform against both original input fields."""
    a = np.asarray(axes, dtype=float)
    q = joint.quaternion
    if a.shape != (3, 3) or not np.isfinite(a).all() or not np.isfinite(weight) or weight <= 0:
        raise ValueError("Invalid live axes or weight")
    if q.shape != (4,) or not np.isfinite(q).all() or not np.isfinite(joint.position).all():
        raise ValueError("Invalid live joint")

    # BWJOINT77 gives five decimals. Allow its rounding error without
    # relaxing the existing distance, timing or raw quaternion checks.
    if abs(weight * float(q @ q) - 2.0) > 0.0002:
        raise ValueError("Inconsistent animation weight")
    x, y, z, w = q
    expected = np.eye(3) + weight * np.array(
        [
            [-y * y - z * z, x * y + w * z, x * z - w * y],
            [x * y - w * z, -x * x - z * z, y * z + w * x],
            [x * z + w * y, y * z - w * x, -x * x - y * y],
        ]
    )
    if np.max(np.abs(a - expected)) > 0.00015:
        raise ValueError("Axes disagree with logged inputs")
    if np.max(np.abs(a @ a.T - np.eye(3))) > 0.00015 or abs(np.linalg.det(a) - 1.0) > 0.00016:
        raise ValueError("Non-rigid magazine transform")
    return Pose(joint.position, q, joint.hidden, weight, a)


def _records(path, joint):
    joints, axes = [], []
    with path.open(encoding="latin1") as source:
        for line in source:
            if line.startswith("BWPLAY "):
                row = line.split()
                yield (int(row[1]), row[8], int(row[9]), int(row[10])), joints, axes
                joints, axes = [], []
            elif line.startswith(("BWJOINT77 ", "BWAXIS92 ")):
                fields = line.split()
                if len(fields) < 5:
                    raise ValueError("Truncated joint record")
                if fields[4] != joint:
                    continue
                if fields[0] == "BWJOINT77":
                    joints.append(fields[1:4])
                else:
                    axes.append(fields[1:])


def _pose(raw, time, stamps, records):
    if not raw or raw.hidden or len(stamps) != 1 or len(records) != 1:
        return None
    record = records[0]
    # Require the same clock, object handle and model slot. The existing
    # trace reader separately verifies all fingers belong to this object.
    if len(record) != 14 or record[:3] != stamps[0] or record[0] != str(time):
        return None
    try:
        return checked_pose(raw, float(record[4]), np.asarray(record[5:], float).reshape(3, 3))
    except ValueError:
        return None


def trace(path, joint="tag_clip"):
    """Read weighted samples without changing any raw measurement."""
    for sample, record in zip_longest(contact.trace(path), _records(path, joint)):
        if sample is None or record is None or sample[:4] != record[0]:
            raise ValueError("Diagnostic streams differ")
        time, weapon, state, left, raw = sample
        pose = dict(raw)
        pose[joint] = _pose(raw.get(joint), time, record[1], record[2])
        yield time, weapon, state, left, pose
