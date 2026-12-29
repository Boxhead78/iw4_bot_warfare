"""Build positional weapon, animal and vehicle cues from local recordings."""

from __future__ import annotations

import re
import struct
from types import SimpleNamespace


# Native typewriter dispatches these literal names on both spawn and game over.
# Keep the rest of the private bank namespaced, including the actual samples.
TEXT_CUES = ("ui_pulse_text_type", "ui_pulse_text_delete")


def stereo_map():
    """Equal-power mono fold-down, preserving stereo left/right routing."""
    out = bytearray(struct.pack("<ii", 1, -1))
    for inputs in (1, 2):
        matrix = bytearray(struct.pack("<I", 2))
        for channel in (0, 1):
            levels = (0.707107, 0) if inputs == 1 else (1 - channel, channel)
            matrix.extend(struct.pack("<ii2f", channel, inputs, *levels))
        out.extend((matrix + bytes(64)) * 2)
    return bytes(out) + b"default\0"


def alias(
    name,
    pcm,
    *,
    offset=0,
    loop=False,
    gain=0.7,
    pitch=(1, 1),
    near=280,
    reach=6400,
    channel=3,
    channels=1,
    flags=0,
    duck=1,
    lfe=0,
    rate=22050,
):
    """Emit an IW4 alias list with one or more inline local recordings."""
    if name not in TEXT_CUES and not re.fullmatch("bw_[a-z0-9_]{1,48}", name):
        raise ValueError(f"Unrecognized local sound name {name}")
    variants = pcm if isinstance(pcm, tuple) else (pcm,)
    if not (
        type(rate) is int and rate in (22050, 44100, 48000)
        and type(channels) is int and channels in (1, 2)
        and 1 <= len(variants) <= 8
        and all(isinstance(take, bytes) and 0 < len(take) <= rate * 2 * channels * 32
                and len(take) % (2 * channels) == 0 for take in variants)
    ):
        raise ValueError("Invalid signed 16-bit recording or sample rate")
    if isinstance(gain, tuple):
        if len(gain) != 2:
            raise ValueError("Invalid gain range")
        low, high = gain
    else:
        low = high = gain
    if not (
        0 < low <= high <= 1
        and 0.5 <= pitch[0] <= pitch[1] <= 2
        and 0 <= near < reach <= 2500000
        and 0 <= channel < 64
        and 0 <= flags < 128
        and not flags & 1
        and 0 <= lfe <= 1
        and 0 <= duck <= 1
    ):
        raise ValueError("Invalid sound mix")
    label = name.encode("ascii") + b"\0"
    top = struct.pack("<iii", -1, -1, len(variants)) + label
    fields = struct.pack(
        "<7i7fi4fii3fi",
        0x30000001 + offset,
        0,
        0,
        0,
        0,
        -1,
        0,
        low,
        high,
        *pitch,
        near,
        reach,
        0,
        (channel << 9) | 0x80 | int(loop) | flags,
        duck,
        1,
        lfe,
        0,
        0,
        -2,
        0,
        0,
        0,
        -1,
    )
    sound = struct.pack("<iii", 0x101, -2, 0)
    width = 2 * channels
    knots = (0.0, 1.0, 0.12, 0.84, 0.32, 0.52, 0.62, 0.22, 0.92, 0.026, 1.0, 0.0)
    curve = struct.pack("<ii12f", -1, 6, *knots) + bytes(80) + b"bw_field\0"
    children = []
    for i, take in enumerate(variants):
        sample = struct.pack("<11i", -1, 1, 0, len(take), rate, 16, channels, len(take) // width, width, 0, -2)
        children.extend((sound, sample, _sample_name(name, i), take, curve, stereo_map()))
    return top + fields * len(variants) + b"".join(children)


def _sample_name(name, index):
    if name in TEXT_CUES:
        name = "bw_" + name[3:]
    suffix = f"_{index}" if index else ""
    return (name + suffix + ".wav\0").encode("ascii")


def fixture(sounds):
    import field_local

    if not sounds:
        raise ValueError("An empty sound zone cannot be linked")

    # Reuse the list's label for every take. Virtual strings and
    # pointer fixups share block 3. Sample bodies reside in the temp block.
    def pad(n):
        return (n + 3) & ~3

    entries = []
    labels = set()
    cursor = 4 + len(sounds) * 8
    for name, (pcm, mix) in sounds.items():
        offset = cursor + 4
        entries.append((11, alias(name, pcm, offset=offset, **mix)))
        count = len(pcm) if isinstance(pcm, tuple) else 1
        cursor = pad(offset + len(name) + 1) + 100 * count
        for i in range(count):
            end = cursor + 12 + 4
            sample = _sample_name(name, i)
            if sample in labels:
                raise ValueError(f"Duplicate loaded sound for {name}")
            labels.add(sample)
            curve = pad(end + len(sample)) + 4 + 4
            cursor = pad(curve + 9) + 408 + 8
    # Samples are TEMP data in IW4. Include the largest uncompressed
    # recording and room for the alias header and curve in the test input.
    return field_local.native_fixture(
        SimpleNamespace(slots=[""]), entries, temp=max(len(block) for _, block in entries) + 1024
    )


# Only unambiguous owner cues. No global replacement of a mounted alias.
AWARD_MW = {
    "ims": "ims",
    "strafe": "straferun",
    "overwatch": "lbguard",
    "assaultdrone": "talon",
    "jugger": "juggernaut",
    "reconarmor": "juggernaut",
    "osprey": "osprey",
    "vest": "vest",
    "recon": "recondrone",
    "advanced": "advuav",
    "remote": "remoteturret",
    "reaper": "reaper",
}
AWARD_BO = {
    "rcxd": 47,
    "hunter": 42,
    "swarm": 51,
    "dogs": 39,
    "mortar": 45,
    "deathmachine": 44,
    "stealthhelo": 41,
}
SHARED = {
    "escort": "mp_killstreak_airdrop",
    "trap": "mp_killstreak_carepackage",
    "moab": "mp_killstreak_nuclearstrike",
    "sam": "mp_killstreak_sentrygun",
    "gunship": "mp_killstreak_choppergunner",
    "napalm": "mp_killstreak_jet",
    "guardian": "mp_killstreak_sentrygun",
    "warmachine": "mp_killstreak_hellfire",
    "hellstorm": "mp_killstreak_hellfire",
    "valkyrie": "mp_killstreak_hellfire",
    "dragonfire": "mp_killstreak_heli",
}


def issued(key):
    if key in AWARD_MW:
        return "bw_ready_" + AWARD_MW[key]
    if key in AWARD_BO:
        return "bw_ready_" + key
    return SHARED[key]


def replay_motor(pcm, mix):
    """Reuse the exact player cycle on a separate local channel."""
    if not mix.get("loop") or mix.get("channels") != 2 or not isinstance(pcm, bytes):
        raise ValueError("The replay needs the looped stereo motor")
    rate = mix.get("rate", 22050)
    if rate != 22050 or len(pcm) != round(rate * 32 * 0.052) * 4:
        raise ValueError("Unexpected stereo motor cycle")
    # The rifle channel stops its previous local voice on every shot.
    # Preserve the loop flag so a camera cut ends the sound automatically.
    return pcm, dict(mix, channel=17)


def apply_reward(w, rotary):
    """Use the exact compact-zone keys for first and third person events."""
    if rotary:
        w.update(
            loopFireSound="bw_roll_world",
            loopFireSoundPlayer="bw_roll_owner",
            stopFireSound="bw_tail_world",
            stopFireSoundPlayer="bw_tail_owner",
            raiseSound="bw_roll_lift_world",
            raiseSoundPlayer="bw_roll_up",
            firstRaiseSound="bw_roll_lift_world",
            firstRaiseSoundPlayer="bw_roll_up",
        )
        # Both first-person draws use the belt animation's time-zero
        # marker. The third-person character uses the fields above.
        lift = "weap_rpd_raise_plr"
        notes = w.get("notetrackSoundMap", "").splitlines()
        if notes.count(lift + " " + lift) != 1:
            raise ValueError("Unexpected belt draw marker")
        notes[notes.index(lift + " " + lift)] = lift + " bw_roll_up"
        w["notetrackSoundMap"] = "\n".join(notes)
        fire = "bw_shot"
    else:
        w.update(
            reloadSound="bw_drum_reload",
            reloadEmptySound="bw_drum_reload",
            notetrackSoundMap="\n".join(
                f"weap_m79_{source}_plr bw_drum_{cue}"
                for source, cue in (
                    ("open", "open"),
                    ("clipout", "eject"),
                    ("clipin", "load"),
                    ("chamber", "close"),
                )
            ),
        )
        fire = "bw_drum"
    w.update(
        fireSound=fire + "_world",
        fireSoundPlayer=fire + "_owner",
        lastShotSound=fire + "_world",
        lastShotSoundPlayer=fire + "_owner",
    )


# Exact supplied effects, keyed by the custom weapon identifier. Each entry
# names one fire event only, never a prerecorded burst. The weapon's fire
# type decides how many times the event is heard.
# Values are ordinary, suppressed and third-person unsuppressed indices in
# the pinned cmn_root.all.sabl directory. A missing event stays mounted.
FIRE = {
    "an94": (1385, None, None),
    "m27": (1409, 1408, None),
    "pdw57": (1410, None, None),
    "falauto": (1416, None, None),
    "smr": (1417, None, None),
    "scar30": (1418, None, None),
    "swat556": (1419, None, None),
    "tavorcqb": (1421, None, None),
    "type25": (1422, None, None),
    "m8a1": (1423, None, None),
    "hamr": (1599, None, None),
    "lsat": (1602, 1601, None),
    "mk48": (1642, None, None),
    "qbb": (1643, None, None),
    "b23r": (1702, None, None),
    "fiveseven": (1711, 1710, None),
    "tac45": (1712, None, None),
    "executioner": (1716, None, None),
    "r870": (1753, None, None),
    "ksg": (1764, None, None),
    "s12": (None, 1769, None),
    "m1216": (1774, None, None),
    "evo": (1778, None, None),
    "kap40": (1780, None, None),
    "mp7": (1794, None, None),
    "msmc": (1796, 1795, None),
    "chicom": (1797, None, None),
    "vectorfast": (1801, None, None),
    "as50": (1802, None, None),
    "ballista": (1804, 1803, None),
    "dsr50": (1811, None, 1808),
}


def firearm(key, slot):
    if FIRE[key][slot] is not None:
        return "bw_w_" + key + ("_player", "_quiet", "_world")[slot]
    return None


def apply_shot(fields, key, attachments):
    if key not in FIRE:
        return
    if key == "m1216":
        # The magazine clips keep their original note keys. Only the local
        # mix changes. The extra event can fire on the indexed clip alone.
        notes = fields["notetrackSoundMap"]
        for phase, alias in (("clipin", "in"), ("clipout", "out")):
            keyframe = "weap_aa12_" + phase + "_plr"
            notes = notes.replace(keyframe + " " + keyframe, keyframe + " bw_feed_" + alias)
        fields["notetrackSoundMap"] = notes + "\nweap_spas12_open_plr bw_feed_index"
    silenced = "silencer" in attachments
    player = firearm(key, int(silenced))
    if player:
        fields.update(fireSoundPlayer=player, lastShotSoundPlayer=player)
    outside = firearm(key, 2)
    if outside and not silenced:
        fields.update(fireSound=outside, lastShotSound=outside)
