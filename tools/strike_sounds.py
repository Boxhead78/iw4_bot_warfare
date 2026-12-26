"""Short positional sound cues. Generate the motor beds in sample space, without game audio."""

from array import array
import math
from pathlib import Path
import random
import sys
import wave

RATE = 22050
BARK = Path(__file__).resolve().parents[1] / "assets/strike/sounds/bw_bark.wav"
EXTRAS = {f"bw_k9_{cue}": BARK.with_name(f"bw_k9_{cue}.wav") for cue in ("warn", "snap", "paws", "yip")}
STREAMS = {"bw_call_a": "elm_dog10.wav", "bw_call_b": "elm_dog11.wav", "bw_call_c": "elm_dog12.wav"}
# Loop flag, gain, pitch range and the full-volume / inaudible distances in inches.
CUES = {
    "bw_bark": (0, 0.81, 0.78, 0.99, 72, 1520),
    "bw_k9_warn": (0, 0.78, 0.87, 1.01, 70, 1280),
    "bw_k9_snap": (0, 0.81, 0.82, 0.97, 60, 780),
    "bw_k9_yip": (0, 0.54, 0.84, 0.99, 56, 860),
    "bw_k9_paws": (0, 0.24, 0.91, 1.09, 35, 510),
    **dict.fromkeys(STREAMS, (0, 0.6, 0.87, 1.02, 90, 1980)),
    "bw_rc_motor": (1, 0.44, 0.96, 1.05, 32, 620),
    "bw_rc_idle": (1, 0.18, 0.98, 1.02, 22, 290),
    "bw_rotors": (1, 0.50, 0.97, 1.02, 72, 1420),
    "bw_glide": (1, 0.51, 0.96, 1.04, 49, 840),
    "bw_pulse": (1, 0.32, 0.96, 1.03, 45, 535),
}
CURVE = b"SNDCURVE\n6\n0 1\n0.12 0.84\n0.32 0.52\n0.62 0.22\n0.92 0.026\n1 0\n"


def synth(name):
    """Integer cycle counts across the buffer prevent phase clicks at the loop point."""
    if name not in CUES or not CUES[name][0]:
        raise ValueError(name)
    count = 2 * RATE
    rng = random.Random(name)
    raw = [rng.uniform(-1, 1) for _ in range(count)]
    # Periodic low-passed air and rolling noise. Do not initialize a filter to zero at the seam.
    def dust(i, width):
        return sum(raw[(i+j) % count] for j in range(width)) / math.sqrt(width)

    s = math.sin
    samples = []
    for i in range(count):
        a = i * math.tau / count
        if name == "bw_rotors":
            value = 0.0
            for j, rate in enumerate((193, 199, 205, 196)):
                phase = a*rate + 0.8*s((j+2)*a) + 1.1*j
                blade = 3*phase
                value += 0.31*s(phase) + 0.41*s(blade) + 0.14*s(2*blade) + 0.105*s(3*blade+0.67)
                value += (0.25 + 0.14*s(blade)) * dust(i+213*j, 18)
            value += 0.12*dust(i, 3) + 0.16*s(119*a+1.1*s(4*a))
        elif name == "bw_rc_motor":
            shaft = 376*a + 3.9*s(5*a) + 0.11*s(21*a)
            drive = 93*a + 0.76*s(3*a)
            value = (0.22*s(shaft) + 0.19*s(shaft*4.5) + 0.14*s(shaft*9) + 0.14*s(shaft*13.5))
            value += (0.37 + 0.08*s(drive))*dust(i, 8) + 0.28*dust(i, 34)
            value += 0.34*s(2*drive) + 0.14*s(6*drive) + 0.14*raw[i]
        elif name == "bw_rc_idle":
            value = 0.4*s(168*a) + 0.19*s(334*a+0.18*s(13*a)) + 0.13*s(1178*a)
            value += 0.24*dust(i, 23)
        elif name == "bw_glide":
            phase = 688*a + 6*s(3*a)
            value = 0.2*s(phase) + 0.41*s(2*phase) + 0.11*s(5*phase) + 0.06*s(8*phase)
            value += 0.21*raw[i] + 0.27*dust(i, 7) + 0.35*dust(i, 21)
        else:
            burst = ((1+s(19*a))*0.5)**3
            value = (0.56*s(226*a) + 0.28*s(452*a) + 0.23*s(1678*a) + 0.1*raw[i])*(0.2+burst)
            value += (0.13*s(4526*a)+0.15*dust(i, 14)) * burst
        samples.append(value)
    gain = 27400 / max(map(abs, samples))
    out = array("h", (round(gain*x) for x in samples))
    if sys.byteorder != "little":
        out.byteswap()
    return out.tobytes()


def sample(name):
    if name in STREAMS:
        raise ValueError("Use a reference to the mounted audio")
    if name not in EXTRAS and name != "bw_bark":
        return synth(name)
    with wave.open(str(EXTRAS.get(name, BARK)), "rb") as wav:
        if ((wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2)
                or not 1 <= wav.getnframes() <= 2*RATE):
            raise ValueError("Invalid bark source")
        return wav.readframes(wav.getnframes())


def export(raw, zone, save):
    save(raw / "soundaliases/bw_field.vfcurve", CURVE)
    for name, cue in CUES.items():
        save(raw / "soundaliases" / (name + ".cue"), (" ".join(map(str, cue)) + "\n").encode("ascii"))
        if name not in STREAMS:
            save(raw / "sound" / (name + ".wav.pcm"), sample(name))
        zone.append("sound," + name)
