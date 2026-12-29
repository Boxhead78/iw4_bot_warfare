"""Opt-in first equip and marker routing on the local sound build.

IW4 emits the direct player lift when switching between held weapons. Raising
from unarmed can enter the same first-raise animation without sending it.
A dedicated first-raise track is used for the owner's lift only, preserving
the carried weapon sounds and every shared quick, empty or regular raise.
"""

from __future__ import annotations

import re

import field_handling


# Existing IW3/T5 profiles with explicit native player lifts. Several also
# contain later chamber or cloth markers, which must stay in the derived track.
CLASSIC = frozenset({
    "asp", "augrifle", "cz75", "enfield", "famasauto", "fulluzi", "g11",
    "galil", "hk21", "hs10", "kiparis", "l96a1", "m16classic", "m4commando",
    "m60", "mac11", "makarov", "mpl", "olympia", "pm63", "psg1", "python",
    "rpk", "spectre", "stakeout", "stoner63",
})
PROFILES = field_handling.PLAIN_FIRST_DRAW | CLASSIC

# Matching source and mounted clip names. Frame counts verified independently
# on the two IW3 source tracks and in the mounted IW4x asset list.
NATIVE = {
    "dragunov": ("viewmodel_dragunov_pullout", 45),
    "m40a3": ("viewmodel_M40a3_pullout", 32),
}

# The mounted Peacekeeper already has timed animation markers. Use events
# for its owner so a cancelled reload never plays the rest of the montage.
# The shared IW4x audience columns remain positional and independent.
PEACEKEEPER = {
    "weap_hk416_bolt_back": "bw_cf_1006",
    "weap_m16_chamber_close_plr": "bw_cf_586",
    "weap_ak47_lift_plr": "bw_cf_572",
    "weap_ak47_clipout_plr": "bw_cf_8126",
    "weap_hk416_futz": "bw_cf_1005",
    "weap_ak47_clipin_plr": "bw_cf_8127",
    "weap_ak47_chamber_plr": "bw_cf_585",
}


# IW4 plays reloadStart when a single round is missing. The native
# M40A3 NPC composite only fires on the following loop, skipping that
# first insert and restarting the opener on every subsequent round.
# These positional tracks contain the original M40A3 start, loop and
# finish recordings at the timings shared with the IW3 R700.
M40_STAGES = {
    "reloadStartSound": "bw_cf_066",
    "reloadSound": "bw_cf_065",
    "reloadEmptySound": "bw_cf_065",
    "reloadEndSound": "bw_cf_067",
}


def _verify_m40(fields, *, ready):
    timings = {
        "segmentedReload": "1", "reloadStartAdd": "1", "reloadAmmoAdd": "1",
        "reloadTime": "0.43333", "reloadStartTime": "1.13", "reloadEndTime": "0.76666",
        "reloadStartAnim": "viewmodel_M40a3_reload_intro",
        "reloadAnim": "viewmodel_M40a3_reload_loop",
        "reloadEndAnim": "viewmodel_M40a3_reload_out",
    }
    original = {
        "reloadStartSound": "", "reloadSound": "bw_cf_993",
        "reloadEmptySound": "bw_cf_993", "reloadEndSound": "",
    }
    expected = {**timings, **(M40_STAGES if ready else original)}
    if any(fields.get(k) != v for k, v in expected.items()) or any(
        fields.get(k + "Player") for k in M40_STAGES
    ):
        raise ValueError("Unexpected M40A3 reload timeline")


def targets():
    import arsenal_profiles as profiles

    return {
        **{
            "weapons/mp/" + profiles.weapon_name(uid, parts): uid
            for uid in sorted(PROFILES)
            for parts in profiles.variants(profiles.PROFILES[uid])
        },
        **{f"weapons/mp/{uid}_mp": uid for uid in NATIVE},
        "weapons/mp/peacekeeper_mp": "peacekeeper",
    }


def label(uid):
    return f"viewmodel_bw_h_{uid}_97"


def _add(notes, extra):
    rows = notes.splitlines()
    current = dict(row.split() for row in rows)
    if len(current) != len(rows) or len(current) + len(extra) > 16:
        raise ValueError("Invalid owner cue inventory")
    if set(current).intersection(extra) or set(current.values()).intersection(extra.values()):
        raise ValueError("Ambiguous owner cue")
    return "\n".join([*rows, *(key + " " + value for key, value in extra.items())])


def lift(uid, fields):
    source = fields["firstRaiseAnim"]
    owner = fields["firstRaiseSoundPlayer"]
    if uid in NATIVE:
        if source != NATIVE[uid][0] or owner != "bw_cf_014":
            raise ValueError(f"Different mounted raise for {uid}")
    elif uid not in PROFILES or not re.fullmatch(rf"viewmodel_bw_h_{uid}_[0-9]+", source):
        raise ValueError(f"Unexpected first raise for {uid}")
    if source == label(uid) or not re.fullmatch(r"bw_cf_[0-9]{3,4}", owner):
        raise ValueError(f"Unverified first lift for {uid}")
    distant = fields.get("firstRaiseSound") or (fields.get("raiseSound") if uid in NATIVE else None)
    if not distant or not re.fullmatch(r"bw_cf_[0-9]{3,4}", distant):
        raise ValueError(f"No independent world lift for {uid}")
    return source, owner, distant


def apply(uid, fields):
    if uid == "peacekeeper":
        if any(fields.get(k) != v for k, v in (
            ("reloadAnim", "viewmodel_peacekeeper_grip_fastmag_quick"),
            ("reloadEmptyAnim", "viewmodel_peacekeeper_grip_fastmag_empty_quick"),
            ("firstRaiseAnim", "viewmodel_peacekeeper_grip_first_raise"),
            ("reloadSound", "bw_cf_999"), ("reloadEmptySound", "bw_cf_1000"),
            ("reloadSoundPlayer", "bw_cf_999"), ("reloadEmptySoundPlayer", "bw_cf_1000"),
            ("reloadTime", "2"), ("reloadEmptyTime", "2.5"), ("reloadAddTime", "1.22"),
        )):
            raise ValueError("Unexpected mounted Peacekeeper reload plan")
        notes = _add(fields["notetrackSoundMap"], PEACEKEEPER)
        # 28/54 of 2.0 s and 28/69 of 2.5 s. IW4 has one transfer time.
        fields.update(notetrackSoundMap=notes, reloadSoundPlayer="", reloadEmptySoundPlayer="",
                      reloadAddTime="1.026")
        return
    _, owner, distant = lift(uid, fields)
    if uid == "m40a3":
        _verify_m40(fields, ready=False)
        fields.update(M40_STAGES)
    notes = _add(fields["notetrackSoundMap"], {owner: owner})
    fields.update(firstRaiseAnim=label(uid), firstRaiseSoundPlayer="",
                  firstRaiseSound=distant, notetrackSoundMap=notes)


def unpack(raw, uid):
    """The shipped overlays repeat a harmless, identical missile option."""
    parts = raw.decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) % 2 == 0:
        raise ValueError(f"Malformed local weapon definition {uid}")
    fields = {}
    for key, value in zip(parts[1::2], parts[2::2], strict=True):
        if not key or key in fields and not (
            (uid in NATIVE or uid == "peacekeeper")
            and key == "guidedMissileType"
            and fields[key] == value == "None"
        ):
            raise ValueError(f"Ambiguous local key {uid}.{key}")
        fields[key] = value
    return parts, fields


def update(uid, raw):
    parts, fields = unpack(raw, uid)
    if uid == "peacekeeper" and fields.get("reloadAddTime") == "1.026":
        notes = dict(row.split() for row in fields["notetrackSoundMap"].splitlines())
        if PEACEKEEPER.items() <= notes.items() and not fields.get("reloadSoundPlayer") and not fields.get(
            "reloadEmptySoundPlayer"
        ):
            return raw
        raise ValueError("Partial Peacekeeper update")
    if uid in PROFILES or uid in NATIVE:
        if fields.get("firstRaiseAnim") == label(uid):
            if uid == "m40a3":
                _verify_m40(fields, ready=True)
            if fields.get("firstRaiseSoundPlayer") or not fields.get("firstRaiseSound"):
                raise ValueError("Partial first-raise update")
            return raw
    apply(uid, fields)
    if set(fields) != set(parts[1::2]):
        raise ValueError(f"Missing field in mounted definition {uid}")
    parts[2::2] = [fields[key] for key in parts[1::2]]
    return "\\".join(parts).encode("ascii")
