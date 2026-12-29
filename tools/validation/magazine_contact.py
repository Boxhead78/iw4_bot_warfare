"""Check a rigid magazine against live finger poses in isolated IW4x traces.

Use the actual linked source mesh. A passing measurement still needs footage
showing the ejection, pickup, seating and release. A dropped magazine and a
held one have different contact requirements. All distances use game units.
"""

from __future__ import annotations

import argparse
import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np


def mesh_triangles(path: Path, part: str, joint: str):
    """Read the rigid triangles for one magazine, relative to its live joint.

    A rigid child can share a parent transform when its own bone has no
    animation. In that case select the actual child surface with part and
    pass the parent as joint. Check the binding in the loaded action first.
    """
    raw = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, size, kind) != (b"glTF", 2, len(raw), b"JSON"):
        raise ValueError("Expected a binary glTF 2 model")
    doc = json.loads(raw[20 : 20 + length])
    n, tag = struct.unpack_from("<I4s", raw, 20 + length)
    data = memoryview(raw)[28 + length :]
    if tag != b"BIN\0" or n != len(data) or len(doc["skins"]) != 1:
        raise ValueError("Expected one embedded skin and buffer")

    def read(index, shape):
        entry = doc["accessors"][index]
        view = doc["bufferViews"][entry["bufferView"]]
        if view.get("buffer", 0) != 0 or entry.get("sparse") or entry["type"] != shape:
            raise ValueError("Unsupported accessor")
        dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[entry["componentType"]])
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[shape]
        stride = view.get("byteStride", width * dtype.itemsize)
        pos = view.get("byteOffset", 0)
        if stride < width * dtype.itemsize or pos < 0 or pos + view["byteLength"] > n:
            raise ValueError("Invalid vertex range")
        return np.ndarray(
            shape=(entry["count"], width),
            dtype=dtype,
            buffer=data[pos : pos + view["byteLength"]],
            offset=entry.get("byteOffset", 0),
            strides=(stride, dtype.itemsize),
        )

    skin = doc["skins"][0]
    bones = [doc["nodes"][i] for i in skin["joints"]]
    names = [b["name"] for b in bones]
    if names.count(part) != 1 or names.count(joint) != 1:
        raise ValueError("Missing or ambiguous magazine bone")
    surface, parent = names.index(part), names.index(joint)
    if surface != parent and skin["joints"][surface] not in bones[parent].get("children", []):
        raise ValueError("Surface is not a direct child of the tracked joint")
    mat = read(skin["inverseBindMatrices"], "MAT4")[parent].reshape(4, 4).T
    triangles = []
    for mesh in doc["meshes"]:
        for face in mesh["primitives"]:
            attrs = face["attributes"]
            if "JOINTS_0" not in attrs:
                continue
            joints = read(attrs["JOINTS_0"], "VEC4")
            weights = read(attrs["WEIGHTS_0"], "VEC4")
            selected = ((joints == surface) & (weights > 0)).any(axis=1)
            if not selected.any():
                continue
            if (
                face.get("mode", 4) != 4
                or "JOINTS_1" in attrs
                or ((weights[selected] > 0).sum(axis=1) != 1).any()
            ):
                raise ValueError("Expected a rigid magazine surface")
            idx = read(face["indices"], "SCALAR").reshape(-1, 3)
            if idx.dtype.kind != "u":
                raise ValueError("Invalid triangle indices")
            if (selected[idx].any(axis=1) != selected[idx].all(axis=1)).any():
                raise ValueError("Triangles span different bodies")
            vertices = read(attrs["POSITION"], "VEC3")
            points = vertices @ mat[:3, :3].T + mat[:3, 3]
            triangles.append(points[idx[selected[idx].all(axis=1)]])
    if not triangles or not sum(map(len, triangles)):
        raise ValueError("Empty magazine surface")
    faces = np.concatenate(triangles).astype(float)
    if not np.isfinite(faces).all():
        raise ValueError("Non-finite magazine model")
    return faces


def nearest(points, triangles):
    """Minimum distance to faces and edges, including zero-area triangles."""
    a, b, c = np.asarray(triangles, dtype=float).transpose(1, 0, 2)[:, None, :, :]
    p = np.asarray(points, dtype=float)[:, None, :]

    def dot(u, v):
        return np.sum(u * v, axis=-1, keepdims=True)

    result = np.inf
    normal = np.cross(b - a, c - a)
    area = np.linalg.norm(normal, axis=-1, keepdims=True)
    normal /= np.maximum(area, 1e-14)
    inside = area > 1e-14
    for start, end in ((a, b), (b, c), (c, a)):
        d, diff = end - start, p - start
        along = np.clip(dot(diff, d) / np.maximum(dot(d, d), 1e-14), 0, 1)
        gap = diff - d * along
        result = np.minimum(result, dot(gap, gap))
        inside = inside & (dot(np.cross(d, diff), normal) >= 0.0)
    distance = np.where(inside, dot(normal, p - a) ** 2, np.inf)
    return np.sqrt(np.min(np.minimum(result, distance), axis=(1, 2)))


@dataclass(frozen=True)
class Joint:
    position: np.ndarray
    quaternion: np.ndarray
    hidden: bool = False

    def local(self, points):
        q = self.quaternion
        length = np.linalg.norm(q)
        if not 0.99 <= length <= 1.01:
            raise ValueError("Invalid live rotation")
        v = points - self.position
        xyz = -q[:3] / length
        return v + 2.0 * np.cross(xyz, np.cross(xyz, v) + v * q[3] / length)


def trace(path):
    """Pair every sample with its own view model and weapon state."""
    joints = {}
    stamp = None
    handles = set()
    with path.open(encoding="latin1") as source:
        for line in source:
            if line.startswith("BWJOINT77 "):
                _, clock, handle, _model, key, hidden, *fields = line.split()
                if clock != stamp:
                    stamp, joints = clock, {}
                    handles.clear()
                handles.add(handle)
                values = np.asarray(fields, dtype=float)
                if values.shape != (7,) or not np.isfinite(values).all():
                    raise ValueError("Malformed joint in trace")
                if key in joints:
                    # Multiple meshes may carry a socket with the same name.
                    joints[key] = None
                else:
                    joints[key] = Joint(values[:3], values[3:], bool(int(hidden)))
            elif line.startswith("BWPLAY "):
                row = line.split()
                bound = stamp == row[1] and len(handles) == 1
                yield int(row[1]), row[8], int(row[9]), int(row[10]), joints if bound else {}
                stamp, joints = None, {}


def recording(path, joint="tag_clip", *, axes=False):
    """Use a single measurement method for a whole recording."""
    if not axes:
        return trace(path)
    if __package__:
        from . import magazine_axes
    else:
        import magazine_axes
    return magazine_axes.trace(path, joint)


def fingers(hand):
    if hand not in ("le", "ri"):
        raise ValueError("Specify the hand that actually carries the magazine")
    return [f"j_{name}_{hand}_{i}" for name in ("index", "mid", "thumb") for i in range(3)]


def distance(joints, surface, joint="tag_clip", hand="le"):
    names = fingers(hand)
    if any(not joints.get(k) or joints[k].hidden for k in [joint, *names]):
        return None
    points = np.array([joints[k].position for k in names])
    try:
        local = joints[joint].local(points)
    except ValueError:
        # A bad live transform is a missing sample. Do not repair it by
        # widening the rotation tolerance or by copying an adjacent pose.
        return None
    return nearest(local, surface).reshape(3, 3).min(axis=1)


def inspect(
    samples,
    weapon,
    start,
    end,
    surface,
    joint="tag_clip",
    hand="le",
    *,
    tolerance=1.0,
    max_step=55,
    states=(8,),
    finish=None,
):
    """Inspect an explicitly identified carry interval, inclusive in game ms.

    Require an opposed thumb and at least one of the two measured fingers.
    Never pass incomplete evidence, interrupted loads or a spectated weapon
    switch. When the nominal end of the animation is known, check its
    countdown as well. A stalled client can show the previous pose at a
    fresh timestamp even though the next pose skips part of the motion.
    """
    if start < 0 or end <= start or not np.isfinite(tolerance) or tolerance <= 0 or max_step <= 0:
        raise ValueError("Invalid contact window")
    if finish is not None and (not isinstance(finish, int) or finish < end):
        raise ValueError("Invalid expected finish")
    rows = []
    missing = []
    jumps = []
    remaining = None
    for t, name, state, left, pose in samples:
        if start <= t <= end:
            same = name == weapon and state in states and left >= 0
            if remaining is not None and not 0 <= remaining - left <= max_step:
                jumps.append(t)
            if finish is not None and abs(t + left - finish) > max_step:
                same = False
            remaining = left
            gap = distance(pose, surface, joint, hand) if same else None
            if gap is None:
                missing.append(t)
            else:
                rows.append((t, *map(float, gap)))
    times = [start, *(r[0] for r in rows), end]
    steps = np.diff(times)
    incomplete = len(rows) < 3 or missing or jumps or np.any(steps > max_step) or np.any(steps[1:-1] <= 0)
    gaps = [max(min(a, b), c) for _, a, b, c in rows]
    lost = [t for (t, *_), v in zip(rows, gaps, strict=True) if v > tolerance]
    return {
        "status": "incomplete" if incomplete else "detached" if lost else "contact",
        "samples": len(rows),
        "missing": missing,
        "clock_jumps": jumps,
        "lost": lost,
        "peak": round(max(gaps), 4) if gaps else None,
        "step": int(max(steps)),
        "window": [start, end],
        "weapon": weapon,
        "hand": hand,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("weapon")
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    parser.add_argument("--finish", type=int, help="nominal end of this action in game ms")
    parser.add_argument("--joint", default="tag_clip")
    parser.add_argument("--part")
    parser.add_argument(
        "--axes", action="store_true", help="require the live BWAXIS92 transform on every sample"
    )
    parser.add_argument("--hand", choices=["le", "ri"], default="le")
    args = parser.parse_args()
    mesh = mesh_triangles(args.model, args.part or args.joint, args.joint)
    result = inspect(
        recording(args.log, args.joint, axes=args.axes),
        args.weapon,
        args.start,
        args.end,
        mesh,
        args.joint,
        args.hand,
        finish=args.finish,
    )
    print(json.dumps(result, sort_keys=True))
    return {"contact": 0, "detached": 1, "incomplete": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
