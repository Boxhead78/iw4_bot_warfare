"""Retarget the slide of a locked-open pistol during an empty reload."""

from math import isfinite

from field_feed import Motion


def slide_curve(source, source_seat, target_seat, frames, opened, closed):
    """Match the source release to the magazine seat and both IW4 end poses.

    The first frame of an empty reload already includes the locked-open
    displacement. Adding a distance measured from the closed idle doubles it.
    Map the two source stops to the local stops exactly once.
    """
    last = len(source) - 1
    if not (0 < source_seat < last and 0 < target_seat < frames):
        raise ValueError("Both seat markers must be inside the reload")
    if not all(isfinite(x) for x in (*source, opened, closed)):
        raise ValueError("Invalid slide position")
    span = source[-1] - source[0]
    if min(span, closed - opened) < 0.1:
        raise ValueError("Expected a locked slide that returns to battery")
    progress = [(v - source[0]) / span for v in source]
    if max(map(abs, progress[: source_seat + 1])) > 0.01:
        raise ValueError("Slide leaves its stop before the magazine is fitted")
    if any(a > b + 0.01 for a, b in zip(progress, progress[1:])):
        raise ValueError("Not a single slide release")
    if min(progress) < -0.01 or max(progress) > 1.01:
        raise ValueError("Slide exceeds either stop")
    result = [opened] * (target_seat + 1)
    for i in range(target_seat + 1, frames):
        at = source_seat + (i - target_seat) * (last - source_seat) / (frames - target_seat)
        index = int(at)
        part = progress[index] + (progress[index + 1] - progress[index]) * (at - index)
        result.append(opened + max(0.0, min(1.0, part)) * (closed - opened))
    result.append(closed)
    return result


def lock_open(zone, clip, source, source_seat, target_seat):
    """Keep the original IW4 duration, events, hands, rotations and other axes."""
    slide = "j_bolt"
    target = Motion(zone, clip)
    if slide not in source.names or slide not in target.names:
        raise ValueError("Missing pistol slide")
    points = [source.p(slide, i) for i in source.frames]
    if any(max(axis) - min(axis) > 0.01 for axis in zip(*[p[1:] for p in points])):
        raise ValueError("This slide needs multiple axes")
    poses = [target.p(slide, i) for i in target.frames]
    positions = slide_curve(
        [p[0] for p in points], source_seat, target_seat, clip.frames, poses[0][0], poses[-1][0]
    )
    for t, (x, _, _) in enumerate(poses):
        target.translate(slide, t, (positions[t] - x, 0, 0))
    return target.finish()
