"""Dry voice performances mixed as local, non-spatial English dispatch traffic."""

from __future__ import annotations

import hashlib
import wave
from pathlib import Path

import field_audio

ROOT = Path(__file__).resolve().parents[1] / "assets/strike/radio"

REWARDS = (
    "advanced",
    "assaultdrone",
    "deathmachine",
    "dogs",
    "dragonfire",
    "escort",
    "guardian",
    "gunship",
    "hellstorm",
    "hunter",
    "ims",
    "jugger",
    "moab",
    "mortar",
    "napalm",
    "osprey",
    "overwatch",
    "rcxd",
    "reaper",
    "recon",
    "reconarmor",
    "remote",
    "sam",
    "stealthhelo",
    "strafe",
    "swarm",
    "trap",
    "valkyrie",
    "vest",
    "warmachine",
)
PRIVATE = frozenset({"ims", "stealthhelo", "trap", "vest"})
NAMES = tuple(
    f"bw_radio_{event}_{key}"
    for key in REWARDS
    for event in ("ready", "friendly", "enemy")
    if event != "enemy" or key not in PRIVATE
)
# Same non-positional bus as the reward cue. Radio traffic uses a fixed
# pitch and is kept out of the helicopter's world-space engine emitter.
MIX = {"channel": 10, "gain": 0.57, "flags": 24, "near": 120, "reach": 600, "rate": 22050}


def sample(name: str) -> bytes:
    if name not in NAMES:
        raise ValueError(f"Unknown radio cue {name}")
    path = ROOT / (name + ".wav")
    with wave.open(str(path), "rb") as wav:
        if (
            wav.getnchannels() != 1
            or wav.getsampwidth() != 2
            or wav.getframerate() != MIX["rate"]
            or not 11025 <= wav.getnframes() <= 2 * MIX["rate"]
        ):
            raise ValueError(f"Unexpected radio format or duration for {name}")
        pcm = wav.readframes(wav.getnframes())
        if len(pcm) != 2 * wav.getnframes():
            raise ValueError(f"Truncated radio clip {name}")
        return pcm


def manifest():
    return {"mix": MIX, "clips": {key: hashlib.sha256(sample(key)).hexdigest() for key in NAMES}}


def include(zone: list[str]):
    zone.extend("sound," + key for key in NAMES)


def link_input(folder: Path) -> Path:
    path = folder / "dispatch.ff"
    with path.open("xb") as destination:
        destination.write(field_audio.fixture({key: (sample(key), MIX) for key in NAMES}))
    return path
