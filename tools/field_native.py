"""Bind private sounds without duplicating an existing IW4x weapon slot."""

import hashlib
import re
import zipfile

WEAPONS = "main/iw4x/stage/iw4x_00.iwd"
WEAPONS_SHA = "6c352e53d0973b878b60fecfc4debae011545c3aab05b46987158d2c96d4f844"
PEACE = "mpl_patch.all.sabl"
PEACE_SHA = "c2c9fb395ee987426989eacd121eb8efe36106b8d6a7de7700b1c6df80ac894f"
NATIVE = {
    "ak47classic": ("ak47", "smg"),
    "ak74u": ("ak74", "smg"),
    "m40a3": ("m40a3sniper", "rifle"),
    "dragunov": ("dragunovsniper", "rifle"),
    "gl": ("gp25", "pistol"),
}
# Seconds from reload start to magazine engagement in the installed
# animations. Full and partial reloads share one IW4 transfer time.
ENGAGE = {"ak74u": "1.75", "dragunov": "1.92", "peacekeeper": "1.22"}
EXPECTED = {"ak47classic": 21, "ak74u": 4, "dragunov": 1, "m40a3": 1, "peacekeeper": 1, "gl": 1}


def checked(path, expected):
    if not path.is_file() or path.resolve() != path.absolute():
        raise ValueError(f"Unknown or redirected local input: {path.name}")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(b)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unrecognized local input: {path.name}")
    return path


def native_files(game):
    with zipfile.ZipFile(checked(game / WEAPONS, WEAPONS_SHA)) as archive:
        data = {
            k: archive.read(k)
            for k in archive.namelist()
            if re.fullmatch(
                r"weapons/mp/(?:ak47classic|ak74u|m40a3|dragunov|peacekeeper|gl_ak47classic)(?:_[a-z0-9]+)*_mp",
                k,
            )
        }
    if [k for k in data if k.startswith("weapons/mp/gl_")] != ["weapons/mp/gl_ak47classic_mp"]:
        raise ValueError("Unexpected alternate weapon")
    if {k: sum(q.startswith("weapons/mp/" + k + "_") for q in data) for k in EXPECTED} != EXPECTED:
        raise ValueError("Unexpected local weapons")
    return data


def apply(raw, changes):
    # Preserve duplicated stock keys, trailing separators and unknown bytes.
    words = raw.split(b"\\")
    if words[0] != b"WEAPONFILE":
        raise ValueError("Invalid local weapon")
    for field, value in changes.items():
        key = field.encode("ascii")
        if not (field == "notetrackSoundMap" or field == "reloadAddTime" or "Sound" in field):
            raise ValueError("Unexpected native weapon change")
        if words[1::2].count(key) != 1 or "\\" in value or "\0" in value:
            raise ValueError(f"Unrecognized local field {field}")
        words[2 + 2 * words[1::2].index(key)] = value.encode("ascii")
    return b"\\".join(words)


def files(game, recipe):
    stock = native_files(game)
    if set(recipe) != set(stock):
        raise ValueError("The reviewed sound list must cover every mounted variant")
    return {path: apply(raw, recipe[path]) for path, raw in stock.items()}


def shot_bo2(bo2):
    import field_recordings as frs
    from scipy import signal

    data = checked(bo2 / PEACE, PEACE_SHA).read_bytes()
    (row,) = frs.inspect_bank(data)
    if (row.key, row.length, row.frames, row.channels, row.rate, row.codec) != (
        0xE6EF8F9B,
        119040,
        29760,
        2,
        6,
        0,
    ):
        raise ValueError("Unrecognized Peacekeeper effect")
    x = frs.pcm(data[row.offset : row.offset + row.length], row.channels)
    return signal.resample_poly(x, 147, 160, axis=0, window=("kaiser", 10))


def peace(track, bo2, data):
    if data["reloadAnim"] != "viewmodel_peacekeeper_grip_fastmag_quick":
        raise ValueError("Unknown Peacekeeper motion")
    mix = track.mix
    wave = shot_bo2(bo2)
    result = {}
    for own in (True, False):
        name = mix.add(
            ("patch", "peacekeeper", own), wave, (0.993, 1.007), ["mpl_patch:e6ef8f9b"], "shot", plr=own
        )
        suffix = "Player" if own else ""
        for field in ("fireSound", "lastShotSound"):
            result[field + suffix] = name
        if own:
            result["fireSoundPlayerAkimbo"] = name
        result["meleeSwipeSound" + suffix] = track.swipe(own)
        result["emptyFireSound" + suffix] = track.effect(1777, "dry", own)
        result["raiseSound" + suffix] = track.effect(780, "lift", own)
        result["firstRaiseSound" + suffix] = result["raiseSound" + suffix]
        result["putawaySound" + suffix] = track.effect(784, "cloth", own)
    # This IW4x import does not carry the T6 event names. Keep the
    # installed hands and lay out both magazine performances explicitly.
    result["notetrackSoundMap"] = "melee_knife_stab melee_knife_stab"
    for action, out, enter, release in (("reload", 0.42, 1.22, None), ("reloadEmpty", 0.43, 1.22, 1.81)):
        seconds = float(data[action + "Time"])
        events = [
            (track.effect(782, "cloth"), 0.0),
            (track.effect(1415), out / seconds),
            (track.effect(1414), enter / seconds),
        ]
        if release:
            events.append((track.effect(1413), release / seconds))
        alias = mix.world("peacekeeper", action, events, round(seconds * 1000))
        result[action + "Sound"] = alias
        result[action + "SoundPlayer"] = alias
    return result


def issued(track, game, bo2):
    out = {}
    lib = track.mix
    for path, raw in sorted(native_files(game).items()):
        stem = path.split("/")[2].split("_")[0]
        words = raw.decode("latin1").split("\\")
        d = dict(zip(words[1::2], words[2::2]))
        if stem == "peacekeeper":
            fields = peace(track, bo2, d)
        else:
            group, dry = NATIVE[stem]
            report = "m4silenced" if "_silencer_" in path else group
            fields = {}
            for own in (True, False):
                channel = "plr" if own else "npc"
                end = "Player" if own else ""
                shot = lib.voice("mw", f"weap_{report}_fire_{channel}", "shot", own)
                fields["fireSound" + end] = fields["lastShotSound" + end] = shot
                fields["emptyFireSound" + end] = lib.voice("mw", f"weap_dryfire_{dry}_{channel}", "dry", own)
                if stem == "m40a3":
                    fields["rechamberSound" + end] = lib.voice(
                        "mw", f"weap_{group}_rechamber_{channel}", "note", own
                    )
                if own:
                    fields["fireSoundPlayerAkimbo"] = shot
                if d.get("raiseSound" + end):
                    fields["raiseSound" + end] = lib.voice("mw", d["raiseSound" + end], "lift", own)
                if d.get("firstRaiseSound" + end):
                    fields["firstRaiseSound" + end] = lib.voice("mw", d["firstRaiseSound" + end], "lift", own)
                swipe = d["meleeSwipeSound" + end]
                if stem == "ak74u":
                    swipe = "melee_ak74_swing_plr" if own else "melee_swing_large"
                fields["meleeSwipeSound" + end] = lib.voice("mw", swipe, "misc", own)
            if stem == "gl":
                # The supplied MW1 bank has no separate world reload for the
                # GP-25. Use its actual chamber sound at frame 53 of 94.
                chamber = lib.voice("mw", "weap_gp25_chamber_plr", "note")
                fields["reloadSound"] = lib.world("gp25", "reload", [(chamber, 53 / 94)], 3130)
            else:
                fields["reloadSound"] = fields["reloadEmptySound"] = lib.voice(
                    "mw", f"weap_{group}_reload_npc", "note", False
                )
            tags = []
            for line in d["notetrackSoundMap"].splitlines():
                cue, alias = line.split()
                if cue.startswith("weap_"):
                    alias = lib.voice("mw", alias, "note")
                tags.append(cue + " " + alias)
            fields["notetrackSoundMap"] = "\n".join(tags)
        if stem in ENGAGE:
            fields["reloadAddTime"] = ENGAGE[stem]
        apply(raw, fields)
        out[path] = fields
    return out
