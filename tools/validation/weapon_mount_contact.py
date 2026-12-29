"""Check selectable attachments against the geometry in the final IW4 zone.

Use the same single-LOD 32-bit layout and visibility rules as
weapon_surface_visibility. The largest surface of an attachment is treated
as its housing. It must reach the visible weapon, directly or through its
own mount. A plate touching the receiver alone does not establish that the
sight above it fits. Small floating reticles and lens effects are allowed.

This is a rest-pose check. Moving parts still need a playback test.
"""

from __future__ import annotations

import argparse
import struct
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from validation import weapon_surface_visibility as visibility

MOUNTS = frozenset({
    "tag_red_dot", "tag_eotech", "tag_acog_2", "tag_thermal_scope",
    "tag_silencer", "tag_foregrip", "tag_motion_tracker", "tag_heartbeat",
})
EPSILON = 1e-5


def _faces(faces):
    f = np.asarray(faces, dtype=np.float64)
    if f.ndim != 3 or f.shape[1:] != (3, 3) or not np.isfinite(f).all():
        raise ValueError("Invalid triangle coordinates")
    normals = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    return f[np.linalg.norm(normals, axis=1) > 1e-7]


def _overlap(a, b):
    """Test aligned pairs of triangles on every possible separating axis."""
    def edges(t):
        return [t[:, (i + 1) % 3] - t[:, i] for i in range(3)]

    ea, eb = edges(a), edges(b)
    na, nb = np.cross(ea[0], ea[1]), np.cross(eb[0], eb[1])
    axes = [na, nb]
    axes.extend(np.cross(x, y) for x in ea for y in eb)
    # Coplanar pairs also need the in-plane edge normals.
    axes.extend(np.cross(na, edge) for edge in ea)
    axes.extend(np.cross(nb, edge) for edge in eb)
    possible = np.ones(len(a), dtype=bool)
    for axis in axes:
        length = np.linalg.norm(axis, axis=1)
        pa = np.einsum("ijk,ik->ij", a, axis)
        pb = np.einsum("ijk,ik->ij", b, axis)
        gap = np.maximum(pa.min(1) - pb.max(1), pb.min(1) - pa.max(1))
        possible &= (length <= 1e-10) | (gap <= EPSILON * length)
        if not possible.any():
            break
    return possible


def _boxes(f):
    lo, hi = f.min(axis=1), f.max(axis=1)
    return (lo + hi) / 2, (hi - lo) / 2


def touches(first, second):
    """Reject disjoint boxes, then compare the remaining triangles."""
    a, b = _faces(first), _faces(second)
    if not len(a) or not len(b):
        return False
    if len(a) > len(b):
        a, b = b, a
    ca, ra = _boxes(a)
    cb, rb = _boxes(b)
    # Group by box size so a long receiver does not inflate every search.
    buckets = np.ceil(np.log2(np.maximum(0.0625, rb.max(axis=1))))
    for power in np.unique(buckets):
        group = np.flatnonzero(buckets == power)
        tree = cKDTree(cb[group])
        radius = ra.max(axis=1) + 2.0**power + EPSILON
        for offset in range(0, len(a), 128):
            batch = slice(offset, offset + 128)
            near = tree.query_ball_point(ca[batch], radius[batch], p=np.inf)
            counts = [len(q) for q in near]
            if not any(counts):
                continue
            left = np.repeat(np.arange(offset, offset + len(near)), counts)
            right = group[np.fromiter((i for q in near for i in q), dtype=np.intp)]
            overlap = (np.abs(ca[left] - cb[right]) <= ra[left] + rb[right] + EPSILON).all(axis=1)
            left, right = left[overlap], right[overlap]
            for i in range(0, len(left), 512):
                pair = slice(i, i + 512)
                if _overlap(a[left[pair]], b[right[pair]]).any():
                    return True
    return False


def _geometry(raw, offset, header):
    """Read inline XSurface triangles in asset order, including rigid collision data."""
    bones, roots, count = header[4:7]
    surf = offset + 35 * bones + 21 * (bones - roots) + 4 * count
    start = raw.index(0, surf + 36) + 1
    pos = start + count * visibility.SURFACE_SIZE

    def take(size):
        nonlocal pos
        old = pos
        pos += size
        if pos > len(raw):
            raise ValueError("Truncated surface data")
        return old

    for index in range(count):
        h = start + index * visibility.SURFACE_SIZE
        vertices, triangles = struct.unpack_from("<HH", raw, h + 2)
        if not vertices or not triangles:
            raise ValueError(f"Empty surface at {index}")
        blend = sum((2 * i + 1) * n for i, n in enumerate(struct.unpack_from("<4H", raw, h + 16)))
        rigid = struct.unpack_from("<I", raw, h + 32)[0]
        if (
            struct.unpack_from("<i", raw, h + 12)[0] != -1
            or struct.unpack_from("<ii", raw, h + 24) != (-int(bool(blend)), -1)
            or struct.unpack_from("<i", raw, h + 36)[0] != -int(bool(rigid))
        ):
            raise ValueError(f"Unsupported surface references at {index}")
        take(2 * blend)
        data = np.ndarray((vertices, 3), "<f4", raw, take(32 * vertices), (32, 4))
        groups = take(12 * rigid)
        for i in range(rigid):
            tree = struct.unpack_from("<i", raw, groups + 12 * i + 8)[0]
            if tree == 0:
                continue
            if tree != -1:
                raise ValueError("Unsupported shared collision tree")
            nodes, a, leaves, b = struct.unpack_from("<IiIi", raw, take(40) + 24)
            if a != -1 or b != -1:
                raise ValueError("Unsupported collision tree arrays")
            take(16 * nodes + 2 * leaves)
        ids = np.frombuffer(raw, "<u2", triangles * 3, take(6 * triangles)).reshape(-1, 3)
        if ids.max() >= vertices:
            raise ValueError("Triangle index outside the surface")
        if not np.isfinite(data).all():
            raise ValueError(f"Invalid vertex at {index}")
        yield data[ids]


def inspect(parts, geometry, masks, targets=MOUNTS):
    """Check each active mount with only the support available in that variant."""
    if len(parts) != len(geometry):
        raise ValueError("Surface count mismatch")
    tags = [joints for _, joints in parts]
    relevant = sorted(set().union(*tags) & targets)

    @lru_cache(maxsize=None)
    def adjacent(a, b):
        return touches(geometry[a], geometry[b])

    @lru_cache(maxsize=None)
    def supported(housing, own, frame):
        seen = {housing}
        queue = [housing]
        while queue:
            i = queue.pop()
            if any(adjacent(i, fixed) for fixed in frame):
                return True
            for other in own:
                if other not in seen and adjacent(i, other):
                    seen.add(other)
                    queue.append(other)
        return False

    count, errors = 0, []
    for hidden, variant in masks.items():
        problem = next(iter(visibility.conflicts(parts, hidden)), None)
        if problem:
            raise ValueError(f"{variant} has an inconsistent surface mask {problem}")
        visible = tuple(i for i, group in enumerate(tags) if group.isdisjoint(hidden))
        for joint in relevant:
            own = tuple(i for i in visible if joint in tags[i])
            if not own:
                continue
            # The tracker's moving display is a child of the rail-mounted bracket.
            # Both must exist in the active mask. Unrelated optics are never supports.
            if joint == "tag_motion_tracker" and "tag_heartbeat" in relevant:
                frame = tuple(i for i in visible if "tag_heartbeat" in tags[i] and i not in own)
            else:
                frame = tuple(i for i in visible if tags[i].isdisjoint(targets))
            housing = max(own, key=lambda i: len(geometry[i]))
            count += 1
            if not supported(housing, own, frame):
                errors.append((variant, joint, housing))
    return count, errors


def audit(zone: Path, arsenal: Path):
    masks = {
        name: states
        for name, states in visibility.choices(arsenal, all_models=True).items()
        if name.startswith(("viewmodel_bw_", "weapon_bw_"))
    }
    if not masks:
        raise ValueError("No matching weapon models")
    raw = visibility.field_local.payload(zone.read_bytes())
    parts, physical = visibility.models(raw, set(masks))
    found, count, problems = set(), 0, []
    for match in visibility.MODEL.finditer(raw):
        name = match[1].decode("ascii")
        if name not in masks or match.start() < visibility.MODEL_SIZE:
            continue
        header = raw[match.start() - visibility.MODEL_SIZE : match.start()]
        if header[:4] != visibility.INLINE or header[36:40] != visibility.INLINE:
            continue
        found.add(name)
        states = dict(masks[name])
        if name.endswith("_woodland"):
            for sibling, choices in masks.items():
                if visibility.FINISH.sub("_woodland", sibling) == name:
                    states.update(choices)
        if not any(joints & MOUNTS for _, joints in parts[name]):
            continue
        try:
            geometry = list(_geometry(raw, match.end(), header))
            n, errors = inspect(parts[name], geometry, states)
        except (ValueError, struct.error) as error:
            raise ValueError(f"{name} has invalid geometry ({error})") from error
        count += n
        problems.extend((name, *error) for error in errors)
    if len(found) != physical or not count:
        raise ValueError("Incomplete model or mount inventory")
    return physical, count, problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zone", type=Path)
    parser.add_argument("arsenal", type=Path)
    args = parser.parse_args()
    models, checks, failures = audit(args.zone, args.arsenal)
    print(f"{models} explicit models, {checks} mount checks, {len(failures)} failures")
    for model, weapon, tag, surface in failures:
        print(model, weapon, tag, "surface", surface)
    raise SystemExit(int(bool(failures)))
