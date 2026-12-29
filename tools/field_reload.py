"""Assemble private spatial reload effects from actual IW4 action markers.

Nearby players hear one event per action. IW4 stops the reload channel on
interruption. Place the original mechanical sounds on a shorter timeline
for Sleight of Hand instead of changing their pitch. Normal and fast reloads
use the same spatial falloff. No audio or game files are stored here.
"""

from __future__ import annotations

import math
import re
import struct
import zipfile
from dataclasses import dataclass

import field_audio
import numpy as np
from validation import weapon_sound_space

RATE = 22050
ACTIONS = {"": "r", "Empty": "e", "Start": "s", "End": "f"}
# The mounted M79 uses a separate owner-only lift over four drum notes.
LOCAL = {("viewmodel_m79_reload", "weap_m79_lift_plr", 0.0)}
# A shared world take can end before insertion or play the other model's
# bolt or magazine. Keep coherent normal-speed takes from the source pack.
RETIME = frozenset(
    {
        "viewmodel_ak47_reload",
        "viewmodel_ak47_reload_empty",
        "viewmodel_ak47_classic_grenadier_reload",
        "viewmodel_ak47_classic_grenadier_reload_empty",
        "viewmodel_ak74u_reload",
        "viewmodel_ak74u_reload_empty",
        "viewmodel_dragunov_reload",
        "viewmodel_dragunov_reload_empty",
        "viewmodel_m40a3_reload_loop",
        "viewmodel_m40a3_reload_intro",
        "viewmodel_m40a3_reload_out",
        "viewmodel_peacekeeper_grip_fastmag_quick",
        "viewmodel_peacekeeper_grip_fastmag_empty_quick",
        "viewmodel_bw_h_scar556_10",
        "viewmodel_bw_h_falauto_09",
    }
)


@dataclass(frozen=True)
class Sequence:
    original: str
    seconds: float
    markers: tuple[tuple[str, float], ...]


def alias(clip, phase, fast):
    if not re.fullmatch("viewmodel_[a-z0-9_]{1,43}", clip) or phase not in ACTIONS:
        raise ValueError(f"Unknown reload slot {clip} {phase}")
    prefix = "bw_qr_" if fast else "bw_nr_"
    return prefix + clip.removeprefix("viewmodel_") + "_" + ACTIONS[phase]


def actions(weapons, tables):
    """Match raw reload times to live fields and the resolved action slots."""
    plans = {}
    seen = set()
    for name, fields in weapons:
        if name in seen:
            raise ValueError(f"Duplicate weapon {name}")
        seen.add(name)
        for i, phase in enumerate(ACTIONS):
            key = "reload" + phase
            ref = fields.get(key + "Sound", "")
            if not ref.startswith("bw_"):
                continue
            if not re.fullmatch("bw_[a-z0-9_]{1,48}", ref) or tables["BWFIELD"][name][10 + 2 * i] != ref:
                raise ValueError(f"Different live effect on {name}.{key}")
            seconds = float(fields[key + "Time"])
            if not 0 < seconds <= 32:
                raise ValueError(f"Invalid action time on {name}.{key}")
            clip = tables["BWBIND"][name].get(str(i + 9))
            if not clip or not tables["BWCLIP"].get(clip):
                raise ValueError(f"Missing action or notes for {name}.{key}")
            mapping = tables["BWLOOK"][name]
            points = []
            for token, fraction in tables["BWCLIP"][clip]:
                sound = mapping.get(token, token)
                if (clip, sound, fraction) in LOCAL:
                    continue
                if not re.fullmatch("bw_[a-z0-9_]{1,48}", sound) or not 0 <= fraction <= 1:
                    raise ValueError(f"Unresolved sound or time in {clip}")
                points.append((sound, fraction))
            if not points:
                raise ValueError(f"Empty action {clip}")
            plan = Sequence(ref, seconds, tuple(sorted(points, key=lambda x: x[1])))
            clip = clip.lower()
            for fast in (True, False) if clip in RETIME else (True,):
                label = alias(clip, phase, fast)
                if plans.setdefault(label, plan) != plan:
                    raise ValueError(f"Conflicting timings for {label}")
    if not plans:
        raise ValueError("No extended reloads mounted")
    return plans


def weapons(path):
    with zipfile.ZipFile(path) as files:
        for record in files.infolist():
            if record.is_dir() or not record.filename.startswith("weapons/mp/"):
                continue
            name = record.filename.removeprefix("weapons/mp/")
            parts = files.read(record).decode("latin1").split("\\")
            if len(parts) % 2 == 0 and not parts[-1]:
                parts.pop()
            if parts[0] != "WEAPONFILE" or len(parts) % 2 == 0 or "/" in name:
                raise ValueError(f"Unexpected weapon {name}")
            row = {}
            for key, value in zip(parts[1::2], parts[2::2], strict=True):
                if not key or row.setdefault(key, value) != value:
                    raise ValueError(f"Conflicting field {name}.{key}")
            yield name, row


@dataclass(frozen=True)
class Sample:
    pcm: np.ndarray
    gain: float
    channel: int
    near: float
    reach: float
    flags: int
    duck: float


def samples(data, wanted):
    """Read only the verified mono cues referenced by this build."""
    aliases = weapon_sound_space.records(data, wanted)
    offsets = {}
    for match in re.finditer(rb"bw_[a-z0-9_]{1,48}\.wav\0", data):
        key = match[0][:-5].decode("ascii")
        if key in aliases:
            if key in offsets:
                raise ValueError(f"Ambiguous sample {key}")
            offsets[key] = match.start()
    result = {}
    for name, rows in aliases.items():
        if len(rows) != 1 or name not in offsets:
            raise ValueError(f"Expected a single mechanical effect for {name}")
        start, row = rows[0]
        # Use the original pitch for a note with slight random variation.
        if (
            row[7] != row[8]
            or not 0.94 <= row[9] <= 1 <= row[10] <= 1.06
            or row[14] & 1
            or row[13] != 0
            or row[14] >> 9 not in (3, 16, 17, 27)
        ):
            raise ValueError(f"Variable, looping or unexpected sound {name}")
        offset = offsets[name]
        if offset < 44:
            raise ValueError(f"Unexpected sample layout for {name}")
        head = struct.unpack_from("<11i", data, offset - 44)
        if (
            head[:3] != (-1, 1, 0)
            or head[4:7] != (RATE, 16, 1)
            or head[8:] != (2, 0, -2)
            or head[7] * 2 != head[3]
            or not 0 < head[7] <= RATE * 32
        ):
            raise ValueError(f"Expected a mono recording for {name}")
        pos = offset + len(field_audio._sample_name(name, 0))
        # OAT emits the loaded sound immediately before its list. Refuse
        # an unrelated recording with a similar name in another asset.
        if pos + head[3] + 12 + len(name) + 1 != start:
            raise ValueError(f"Unmatched sample {name}")
        pcm = np.frombuffer(data, dtype="<i2", offset=pos, count=head[7]).astype(float) / 32768
        result[name] = Sample(pcm, row[7], row[14] >> 9, row[11], row[12], row[14] & 127, row[15])
    return result


def power(pcm):
    """Loudest 40 ms, independent of initial silence or the length of the clip."""
    size = min(round(RATE * 0.040), len(pcm))
    square = np.empty(len(pcm) + 1)
    square[0] = 0
    np.cumsum(pcm * pcm, out=square[1:])
    value = math.sqrt(float(np.max(square[size:] - square[:-size])) / size)
    if not math.isfinite(value) or value < 1 / 32768:
        raise ValueError("Silent reload effect")
    return value


def render(plan, sounds, fast):
    ref = sounds[plan.original]
    if ref.channel != 16 and (ref.channel, plan.original) != (3, "bw_drum_reload"):
        raise ValueError(f"Unexpected spatial channel {plan.original}")
    scale = plan.seconds * (0.5 if fast else 1)
    parts = []
    for key, fraction in plan.markers:
        src = sounds[key]
        parts.append((round(RATE * scale * fraction), src.pcm * src.gain))
    length = max(at + len(part) for at, part in parts)
    # Let the release of the final clack decay. The engine can interrupt
    # this channel earlier if the next shell, switch or death starts first.
    cap = round(RATE * (scale + 0.08))
    out = np.zeros(min(length, cap))
    for at, part in parts:
        end = min(at + len(part), len(out))
        out[at:end] += part[: end - at]
    if length > cap:
        fade = min(round(RATE * 0.012), len(out))
        out[-fade:] *= np.linspace(1.0, 0.0, fade)
    target = power(ref.pcm) * ref.gain
    normalized = out * (0.86 / np.max(np.abs(out))) if np.any(out) else out
    gain = target / power(normalized)
    if not 0 < gain <= 1:
        raise ValueError(f"Insufficient headroom for {plan.original}")
    pcm = np.rint(normalized * 32768).astype("<i2").tobytes()
    mix = {
        "channel": ref.channel,
        "gain": gain,
        "near": ref.near,
        "reach": ref.reach,
        "flags": ref.flags,
        "duck": ref.duck,
        "channels": 1,
        "rate": RATE,
    }
    return (pcm,), mix


def build(arsenal, data, tables):
    plans = actions(weapons(arsenal), tables)
    needed = {p.original for p in plans.values()}
    needed.update(k for p in plans.values() for k, _ in p.markers)
    source = samples(data, needed)
    sounds = {name: render(plan, source, name.startswith("bw_qr_")) for name, plan in sorted(plans.items())}
    return sounds, plans
