"""Map T6 empty triggers and pistol swings onto a prepared local IW4 bank.

The common weapon defaults name a generic empty event. The multiplayer
alias table resolves separate recordings for these weapon names. Keep the
existing numbers stable and supplement only the two missing swing lists.
The source bank and rendered effects never belong in the repository.
"""

from __future__ import annotations

from fractions import Fraction
from hashlib import sha256
from itertools import product


PISTOLS = ("b23r", "fiveseven", "kap40", "tac45", "executioner")
# Owner first, adjacent world alias second. The revolver already matches.
DRY = {
    "ksg": (566, 655),
    "pdw57": (593, 566),
    **{uid: (716, 593) for uid in PISTOLS if uid != "executioner"},
}
SWING = ("bw_w_t6_sidearm_owner", "bw_w_t6_sidearm_world")
# Limit local decoding to the two lists bound by these five definitions.
# Index, sample ID and frame count refer to the reviewed common bank only.
SAMPLES = {
    828: (723946519, 23914),
    829: (4155418904, 19716),
    830: (3291923993, 24000),
    976: (2853723094, 33400),
    977: (1990228183, 29725),
}


def targets():
    import arsenal_profiles as profiles

    return {
        "weapons/mp/" + profiles.weapon_name(uid, parts): uid
        for uid in sorted(set(PISTOLS) | DRY.keys())
        for parts in profiles.variants(profiles.PROFILES[uid])
    }


def bindings(uid, *, fitted):
    if uid not in DRY and uid not in PISTOLS:
        raise ValueError(f"No reviewed action cues for {uid}")
    dry = DRY.get(uid, (716, 716))[int(fitted)]
    pair = SWING if fitted and uid in PISTOLS else ("bw_cf_564", "bw_cf_565")
    return dict(
        emptyFireSoundPlayer=f"bw_cf_{dry}",
        emptyFireSound=f"bw_cf_{dry + 1}",
        meleeSwipeSoundPlayer=pair[0],
        meleeSwipeSound=pair[1],
    )


def update(path, data):
    """Refuse a partial update or an incompatible base in either perspective."""
    uid = targets().get(path)
    if uid is None:
        return data
    values = data.decode("ascii").split("\\")
    if values[0] != "WEAPONFILE" or len(values) != 1 + 2 * len(set(values[1::2])):
        raise ValueError("Malformed weapon definition")
    fields = dict(zip(values[1::2], values[2::2], strict=True))
    after = bindings(uid, fitted=True)
    pair = {k: fields.get(k) for k in after}
    if pair == after:
        return data
    if pair != bindings(uid, fitted=False):
        raise ValueError(f"Unexpected dry fire or melee binding for {uid}")
    fields.update(after)
    values[2::2] = fields.values()
    return "\\".join(values).encode("ascii")


def _samples(data):
    import field_recordings as recordings

    if sha256(data).hexdigest() != dict(recordings.FILES)["cmn_root.all.sabl"]:
        raise ValueError("Expected the reviewed T6 common effects bank")
    table = recordings.inspect_bank(data)
    clips = {}
    for index, (identity, count) in SAMPLES.items():
        row = table[index]
        if (
            (row.key, row.frames, row.rate, row.channels, row.codec, row.loop)
            != (identity, count, 6, 2, 0, 0) or row.length != 4 * count
        ):
            raise ValueError(f"Unexpected T6 action at {index}")
        clips[index] = recordings.pcm(data[row.offset:row.offset + row.length], 2)
    return clips


def _pitch(clip, cents):
    from scipy import signal

    ratio = Fraction(44100 / (48000 * 2 ** (cents / 1200))).limit_denominator(2048)
    return signal.resample_poly(clip, ratio.numerator, ratio.denominator, axis=0, window=("kaiser", 10))


def _layer(swing, cloth):
    """Equal source levels. Only the owner's sound list adds the cloth take."""
    import numpy as np

    delay = 2205  # 50 ms at 44.1 kHz
    value = np.zeros((max(len(swing), len(cloth) + delay), 2))
    value[:len(swing)] += swing
    value[delay:delay + len(cloth)] += cloth
    return value


def _match_envelope(pcm, gain, owner):
    """Match the existing handling bus without increasing quieter takes."""
    import numpy as np

    # Peak power over a 50 ms transient and a 200 ms motion. These were
    # measured after the same bank conversion on the replaced T6 swing.
    targets = (-21.62, -26.21) if owner else (-19.96, -24.55)
    values = np.frombuffer(pcm, dtype="<i2")
    samples = values.astype(np.float64) * (gain / 32768)
    sums = np.concatenate(([0.0], np.cumsum(samples ** 2)))
    level = 1.0
    for width, target in zip((1102, 4410), targets, strict=True):
        if len(samples) < width:
            raise ValueError("Incomplete swing")
        power = np.max(sums[width:] - sums[:-width]) / width
        if not np.isfinite(power) or power <= 0:
            raise ValueError("Silent swing")
        level = min(level, 10 ** (target / 20) / np.sqrt(power))
    return np.rint(values * level).astype("<i2").tobytes()


def render(data):
    """Emit six owner and three remote takes through the IW4 handling mix."""
    from field_classic_mix import Bank

    clips = _samples(data)
    bank = Bank(None)
    sounds, manifest = {}, {}
    for owner, name in zip((True, False), SWING, strict=True):
        variants, notes = [], []
        # An IW4 alias pitches the entire sample. For the owner bake a
        # spread of source pitches into the takes, so the secondary event
        # keeps its independent pitch and starts exactly 50 ms later.
        layers = (976, 977) if owner else (None,)
        for i, (primary, secondary) in enumerate(product((828, 829, 830), layers)):
            if owner:
                pitch = (150, 210, 170, 230, 190, 250)[i]
                fabric = (-33, -60, -88, 50, 22, -5)[i]
                audio = _layer(_pitch(clips[primary], pitch), _pitch(clips[secondary], fabric))
                rate = (1, 1)
                info = [(primary, pitch, 0), (secondary, fabric, 50)]
            else:
                audio = _pitch(clips[primary], 0)
                rate = (2 ** (100 / 1200), 2 ** (200 / 1200))
                info = [(primary, 0, 0)]
            key = bank.add(
                ("t6_sidearm", primary, secondary), audio, rate,
                [f"cmn_root:{source}" for source, _, _ in info], "misc", plr=owner,
            )
            pcm, mix = bank.streams[key]
            if (
                not isinstance(pcm, bytes) or pcm in variants
                or (mix["channel"], mix["rate"], mix["channels"]) != (17 if owner else 16, 22050, 1)
                or (notes and mix != notes[0]["mix"])
            ):
                raise ValueError(f"Unexpected handling mix for {name}")
            pcm = _match_envelope(pcm, mix["gain"], owner)
            if pcm in variants:
                raise ValueError(f"Duplicate normalized take for {name}")
            variants.append(pcm)
            notes.append(dict(events=info, samples=len(pcm) // 2, mix=mix))
        sounds[name] = (tuple(variants), notes[0]["mix"])
        manifest[name] = notes
    return sounds, manifest
