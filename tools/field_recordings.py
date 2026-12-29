"""Local-only import of explicitly selected sound effects.

Builds run offline. Require all eight exact inputs, and decode only entries
in the fixed event map. Neither source material nor linked private zones
are release artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import io
import math
from pathlib import Path
import shutil
import struct
import subprocess
import wave
import zipfile

import numpy as np
from scipy import signal

from field_audio import AWARD_MW, AWARD_BO, issued, FIRE, firearm, replay_motor

RATE = 22050
FILES = (
    ("iw_14.iwd", "8176f31228cfa15012a79398aa4ed5807dab2b4a97da372c5c8649672f12a164"),
    ("iw_19.iwd", "2c644fca0c41d751c166c678b8dee682877092d11ccac14196eef618f445cb8a"),
    ("mpl_common.all.sabs", "c59016ce0e08db09512cf9084d55017896714bfdc9b3010b21f486ea658ee7dd"),
    ("mpl_common.all.sabl", "18f496eca9096f93ffbbf0811da136e3c3bae6b986831784c7750bc9d71655a3"),
    ("cmn_root.all.sabs", "1d6f839ecbf569e70ff6c83584899a1ccd515061ce0d8258850919ece634e45d"),
    ("cmn_root.all.sabl", "cb81a88ec2885b0efb2171fcee2ff5bd284d9e518494418033e2039c3b1e79dc"),
    ("iw_15.iwd", "b2bcd508f7dba405e708b0e26f8b360addf2653223fd55b25d90aac73820db6f"),
    ("iw_18.iwd", "905052d08d7e8eaffa8bf7a475ecda506b201548957ed11ed4941b8c156e050e"),
)


@dataclass(frozen=True)
class Track:
    key: int
    length: int
    offset: int
    frames: int
    rate: int
    channels: int
    loop: int
    codec: int


def inspect_bank(data):
    """Check all sizes before handing even a selected clip to the decoder."""
    if len(data) < 2048:
        raise ValueError("Missing BO2 bank header")
    magic, rev, width, digest, dep, count, _, _, size, offset, end = struct.unpack_from("<8I3Q", data, 0)
    if (magic, rev, width, digest, dep) != (0x23585532, 14, 20, 16, 64) or size != len(data):
        raise ValueError("Unexpected BO2 audio format")
    if not (
        0 < count <= 10000 and 2048 <= offset and offset + count * width <= end and end + count * digest <= size
    ):
        raise ValueError("Invalid sound bank directory")
    entries = []
    labels = set()
    span = memoryview(data)[offset : offset + count * width]
    for fields in struct.iter_unpack("<4I4B", span):
        track = Track(*fields)
        if track.key in labels or track.rate != 6 or track.channels not in (1, 2) or track.loop not in (0, 1):
            raise ValueError("Unexpected recording format")
        if not (
            track.frames and track.length and 2048 <= track.offset and track.offset + track.length <= offset
        ):
            raise ValueError("Invalid sample bounds")
        if track.codec == 0:
            if track.frames * track.channels * 2 != track.length:
                raise ValueError("Inconsistent PCM size")
        elif track.codec == 8:
            if track.length < 42 or data[track.offset : track.offset + 4] != b"fLaC":
                raise ValueError("Missing FLAC header")
            info = int.from_bytes(data[track.offset + 18 : track.offset + 26], "big")
            if (
                info >> 44 != 48000
                or ((info >> 41) & 7) + 1 != track.channels
                or (info & ((1 << 36) - 1)) != track.frames
            ):
                raise ValueError("Unexpected FLAC stream")
        else:
            raise ValueError("Only ordinary PCM and FLAC effects are supported")
        labels.add(track.key)
        entries.append(track)
    return entries


def pcm(data, channels):
    return np.frombuffer(data, dtype="<i2").reshape(-1, channels).astype(np.float64) / 32768


def resample(x, hz, loop):
    multiple = math.gcd(RATE, hz)
    if loop:
        # Keep the anti-aliasing filter periodic at the loop seam.
        pad = hz // multiple
        x = np.pad(x, ((pad, pad), (0, 0)), mode="wrap")
    y = signal.resample_poly(x, RATE // multiple, hz // multiple, axis=0, window=("kaiser", 10))
    if loop:
        y = y[RATE // multiple : -(RATE // multiple)]
    return y


class Sources:
    def __init__(self, mw3: Path, bo2: Path):
        self.banks = {}
        self.archives = {}
        self.ffmpeg = shutil.which("ffmpeg")
        if not self.ffmpeg:
            raise ValueError("Install ffmpeg to read local FLAC sound effects")
        for index, (name, expected) in enumerate(FILES):
            path = ((mw3 if index in (0, 1, 6, 7) else bo2) / name).absolute()
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Unknown or redirected local sound input: {name}")
            if index in (0, 1, 6, 7):
                with path.open("rb") as f:
                    check = hashlib.sha256()
                    for block in iter(lambda: f.read(1024 * 1024), b""):
                        check.update(block)
                    stamp = check.hexdigest()
                if stamp != expected:
                    raise ValueError(f"Unexpected audio release: {name}")
                self.archives[index] = path
            else:
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError(f"Unexpected audio release: {name}")
                self.banks[index] = (data, inspect_bank(data))

    def mw(self, tag):
        if tag == "blades":
            archive = 1
            name = "sound/shg/levels/so_river/osprey_blades_loop_01.wav"
        elif tag == "tracks":
            archive = 6
            name = "sound/vehicles/veh_talon_move_loop.wav"
        elif tag == "fly":
            archive = 7
            name = "sound/level/scn_ac130_osprey_flyin.wav"
        elif tag == "break":
            archive = 7
            name = "sound/level/scn_ac130_osprey_crash_blade_m.wav"
        elif tag == "crash":
            archive = 7
            name = "sound/level/scn_ac130_osprey_crash_m.wav"
        elif tag in AWARD_MW.values():
            archive = 0
            name = f"sound/mp/mp_killstrk_{tag}.wav"
        else:
            raise ValueError("Unknown award recording")
        with zipfile.ZipFile(self.archives[archive]) as z:
            (key,) = (k for k in z.namelist() if k.lower() == name)
            with wave.open(io.BytesIO(z.read(key))) as f:
                hz = f.getframerate()
                if (
                    hz not in (44100, 48000)
                    or f.getnchannels() != (1 if tag in ("tracks", "fly", "break") else 2)
                    or f.getsampwidth() != 2
                    or f.getnframes() > hz * 32
                ):
                    raise ValueError("Unexpected WAV recording")
                x = pcm(f.readframes(f.getnframes()), f.getnchannels())
        return resample(x, hz, tag in ("tracks", "blades"))

    def bo(self, index, i):
        data, rows = self.banks[index]
        t = rows[i]
        if t.frames > 48000 * 90:
            raise ValueError("Clip exceeds preview duration")
        packet = data[t.offset : t.offset + t.length]
        if t.codec == 8:
            result = subprocess.run(
                [
                    self.ffmpeg,
                    "-nostdin",
                    "-loglevel",
                    "error",
                    "-f",
                    "flac",
                    "-i",
                    "pipe:0",
                    "-c:a",
                    "pcm_s16le",
                    "-f",
                    "s16le",
                    "pipe:1",
                ],
                input=packet,
                capture_output=True,
                check=True,
                timeout=12,
            )
            packet = result.stdout
        if len(packet) != t.frames * t.channels * 2:
            raise ValueError("Incomplete audio")
        return resample(pcm(packet, t.channels), 48000, t.loop)


def mono(x):
    return x.mean(axis=1, keepdims=True)


def normalize(x):
    peak = np.max(abs(x))
    if not np.isfinite(peak) or peak < 0.0001:
        raise ValueError("Unexpected silent input")
    return x / peak


def clean(x, loop):
    # The first-person minigun recording in particular has a strong DC
    # component. Reduce only subsonic energy and preserve periodic edges.
    filt = signal.butter(2, 18, btype="high", fs=RATE, output="sos")
    if loop:
        return signal.sosfiltfilt(filt, np.tile(x, (3, 1)), axis=0)[len(x) : 2 * len(x)]
    y = signal.sosfiltfilt(filt, np.pad(x, ((96, 96), (0, 0))), axis=0)[96:-96]
    return edge(y, 0.0007, 0.008)


def edge(x, attack, tail):
    y = x.copy()
    for part, seconds in ((y, attack), (y[::-1], tail)):
        n = min(len(y) // 2, round(seconds * RATE))
        if n:
            part[:n] *= np.sin(np.linspace(0, np.pi / 2, n)[:, None]) ** 2
    return y


def layer(*clips):
    n = max(round(delay * RATE) + len(x) for delay, x, _ in clips)
    channels = max(x.shape[1] for _, x, _ in clips)
    out = np.zeros((n, channels))
    for delay, x, gain in clips:
        at = round(delay * RATE)
        out[at : at + len(x)] += normalize(x) * gain
    return out


def pack(x, loop, peak=0.83):
    y = normalize(clean(x, loop)) * peak
    if y.ndim != 2 or len(y) > 32 * RATE or not 1 <= y.shape[1] <= 2:
        raise ValueError("Invalid local effect")
    if np.max(abs(y.mean(0))) > 0.02 or not np.isfinite(y).all() or np.max(abs(y)) >= 0.999:
        raise ValueError("Check DC offset and clipping")
    return np.rint(y * 32767).astype("<i2").tobytes()


def recordings(source):
    sounds = {}

    def add(
        name,
        x,
        channel,
        gain,
        near,
        reach,
        *,
        loop=False,
        flags=0,
        pitch=(1, 1),
        duck=1.0,
        lfe=0.0,
        stereo=False,
        peak=0.83,
    ):
        if name in sounds:
            raise ValueError(f"Duplicate alias: {name}")
        if not stereo:
            x = mono(x)
        mix = dict(
            channel=channel,
            gain=gain,
            near=near,
            reach=reach,
            loop=loop,
            flags=flags,
            pitch=pitch,
            duck=duck,
            lfe=lfe,
            channels=x.shape[1],
        )
        sounds[name] = (pack(x, loop, peak), mix)

    @lru_cache(None)
    def clip(i, bank=5):
        return source.bo(bank, i)

    # The stock award bus is local, with no spatial attenuation or pitch variation.
    for name in dict.fromkeys(AWARD_MW.values()):
        add("bw_ready_" + name, source.mw(name), 10, 0.79, 120, 600, flags=24, stereo=True)
    for key, i in AWARD_BO.items():
        add(issued(key), clip(i, 2), 10, 0.69, 120, 600, flags=24, stereo=True)

    def plr(name, x, gain, loop=False):
        add(name, x, 25, gain, 500000, 2500000, flags=4, loop=loop, duck=0.9, stereo=True)

    def npc(name, x, gain, loop=False):
        add(name, x, 21, gain, 35, 4300, flags=4, loop=loop, duck=0.7)

    def hand(name, x, gain=0.46):
        add(name, x, 17, gain, 7, 500, flags=4, duck=0.9)

    # Firing cadence is defined in the weapon, not by the audio callback.
    # Align both continuous loops to an integer number of 52 ms shots.
    def rotary(pulses, parts):
        n = round(pulses * 0.052 * RATE)
        return layer(*[(0, signal.resample(clean(clip(i), True), n, axis=0), gain) for i, gain in parts])

    hand("bw_roll_up", clip(1619))
    # The belt lift shares its take with the owner, but is positional on
    # another soldier. Keep the local time-zero animation cue separate.
    add("bw_roll_lift_world", clip(1619), 16, 0.351, 12, 570, flags=4, duck=0.7)
    plr("bw_shot_owner", clip(1617), 0.45)
    plr("bw_roll_owner", rotary(32, [(1615, 1.0), (1616, 0.53), (1625, 0.13)]), 0.63, True)
    sounds["bw_roll_replay"] = replay_motor(*sounds["bw_roll_owner"])
    plr("bw_tail_owner", layer((0, clip(1618), 1.0), (0.005, clip(1624), 0.47)), 0.63)
    npc("bw_shot_world", clip(1628), 0.54)
    npc("bw_roll_world", rotary(28, [(1626, 1.0), (1623, 0.31)]), 0.68, True)
    npc("bw_tail_world", layer((0, clip(1629), 1.0), (0, clip(1627), 0.74)), 0.55)
    drum = layer((0, clip(1576), 1.0), (0.144, clip(1581), 0.29))
    plr("bw_drum_owner", drum, 0.76)
    npc("bw_drum_world", drum, 0.67)
    # View hands follow the four existing notetracks. The outside sound
    # follows that timeline through the reload and empty reload fields.
    stages = [("open", 1579, 5), ("eject", 1582, 28), ("load", 1578, 58), ("close", 1577, 80)]
    for name, sample, _ in stages:
        hand("bw_drum_" + name, clip(sample))
    add("bw_drum_reload", layer(*[(2.4 * t / 93, clip(i), 1) for _, i, t in stages]), 3, 0.39, 42, 580)
    # Use short independent calls. Hard-to-identify hits and death calls
    # should never double as an ordinary alert.
    for key, first, count, bank, volume, near, reach in [
        ("attack", 297, 6, 5, 0.75, 60, 780),
        ("bark", 303, 4, 5, 0.71, 85, 1570),
        ("growl", 312, 4, 5, 0.56, 55, 610),
        ("collar", 307, 5, 5, 0.16, 24, 370),
        ("run", 316, 7, 5, 0.34, 31, 415),
        ("down", 108, 3, 4, 0.52, 52, 840),
    ]:
        for index in range(count):
            add(
                "bw_pack_" + key + str(index),
                clip(first + index, bank),
                3,
                volume,
                near,
                reach,
                pitch=(0.974, 1.015),
            )

    # A looping voice is always attached to the entity that owns it.
    def motor(key, x, gain, near, reach):
        add("bw_m_" + key, x, 3, gain, near, reach, loop=True)

    def event(key, x, gain, near, reach):
        add("bw_f_" + key, x, 3, gain, near, reach)

    motor("rc_idle", clip(109, 3), 0.15, 30, 300)
    motor("rc_run", layer((0, clip(110, 3), 1), (0, clip(111, 3), 0.47)), 0.36, 38, 675)
    motor("dragon", clip(934), 0.37, 60, 1580)
    motor("flight", clip(938), 0.41, 80, 1700)
    motor("treads", clip(948), 0.18, 30, 560)
    motor("moving", source.mw("tracks"), 0.30, 50, 960)
    event("tank", clip(952), 0.61, 35, 800)
    event("sam", clip(118, 3), 0.64, 55, 1040)
    event("sentry", clip(120, 3), 0.59, 51, 950)
    motor("hunter", clip(84, 3), 0.44, 49, 945)
    event("launch", clip(82, 3), 0.58, 50, 1160)
    motor("cruise", clip(102, 2), 0.55, 75, 1330)
    event("incoming", clip(117, 3), 0.52, 88, 1490)
    motor("guardian", clip(126, 3), 0.34, 45, 652)
    event("pulse", clip(127, 3), 0.50, 39, 703)
    event("off", clip(128, 3), 0.44, 39, 550)
    add("bw_m_lift", source.mw("blades"), 11, 0.57, 450, 8000, flags=36, loop=True, duck=0.85, lfe=0.47)

    # Use the pass only as an arrival cue. Trim the scripted mission before
    # its non-aircraft Foley. A normal departure never plays a crash.
    def cut(key, begin, end, attack, tail):
        return edge(source.mw(key)[round(begin * RATE) : round(end * RATE)], attack, tail)

    ascent = cut("fly", 0, 6.42, 0.09, 0.19)
    rotor = cut("break", 0.002, 2.4, 0.001, 0.20)
    impact = mono(cut("crash", 4.63, 9.78, 0.013, 0.32))
    add("bw_lift_fly", ascent, 11, 0.40, 380, 6500, flags=36, duck=0.90, lfe=0.47)
    add(
        "bw_lift_down",
        layer((0, rotor, 0.43), (0.55, impact, 0.59)),
        11,
        0.69,
        545,
        8200,
        flags=36,
        duck=0.75,
        lfe=0.55,
    )
    for part, idx in (("in", 1770), ("out", 1771), ("index", 1772)):
        hand("bw_feed_" + part, clip(idx), 0.53)
    for key, slots in FIRE.items():
        for slot, index in enumerate(slots):
            if index is None:
                continue
            name = firearm(key, slot)
            track = clip(index)
            if slot == 2:
                npc(name, track, 0.68)
                continue
            if key == "m1216" and not slot:
                track = layer((0, track, 1), (0, clip(1773), 0.17))
            if key == "mk48" and not slot:
                track = layer((0, track, 1), (0.021, clip(1640), 0.21))
            if key == "dsr50" and not slot:
                track = layer((0, track, 1), (0, clip(1810), 0.22))
            weight = 0.55 if slot else 0.69
            if key in ("dsr50", "as50", "ballista") and not slot:
                weight = 0.83
            plr(name, track, weight)
    return sounds
