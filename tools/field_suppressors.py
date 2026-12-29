"""Optional local T5 shot bindings for suppressors without separate weapon defs.

The standard motion plan is immutable. Append the additional aliases after the
numbered bank has been generated, then bind only the matching suppressed rows.
No recordings, source paths or private packages are needed for validation.
"""

from __future__ import annotations

from field_bindings import SHOT


# These two weapons have named owner and world lists in the T5 sound table,
# even though the game does not export a standalone suppressed definition.
# Shared source layers are selected by those lists, never by weapon family.
_PLAN = {"asp": ("usp45sd", 5), "pm63": ("skorpionsd", 4)}


def aliases(uid):
    return dict(zip(SHOT, (f"bw_w_{uid}_sd_world", f"bw_w_{uid}_sd_owner"), strict=True))


def targets():
    import arsenal_profiles as profiles

    return {
        "weapons/mp/" + profiles.weapon_name(uid, parts): uid
        for uid in _PLAN
        for parts in profiles.variants(profiles.PROFILES[uid])
        if "silencer" in parts
    }


def bind(uid, fields):
    """Update an isolated weapon row, rejecting stale or partially applied upgrades."""
    fallback, _ = _PLAN[uid]
    previous = dict(zip(SHOT, (f"weap_{fallback}_fire_npc", f"weap_{fallback}_fire_plr"), strict=True))
    current = {key: fields.get(key) for key in SHOT}
    changed = aliases(uid)
    if (
        str(fields.get("silenced")) != "1"
        or current not in (previous, changed)
        or any(fields.get(k) for k in ("lastShotSound", "lastShotSoundPlayer", "fireSoundPlayerAkimbo"))
    ):
        raise ValueError(f"Check both suppressed perspectives and the final shot for {uid}")
    fields.update(changed)


def update(path, raw):
    """Preserve byte order, blank values, notes and every other weapon field."""
    uid = targets().get(path)
    if uid is None:
        return raw
    parts = raw.decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) != 1 + 2 * len(set(parts[1::2])):
        raise ValueError(f"Malformed local weapon definition {path}")
    fields = dict(zip(parts[1::2], parts[2::2], strict=True))
    bind(uid, fields)
    parts[2::2] = fields.values()
    return "\\".join(parts).encode("ascii")


def render(voices):
    """Build an isolated four-alias supplement without shifting numbered cues."""
    from field_classic_mix import Bank

    bank = Bank(voices)
    sounds, review = {}, {}
    for uid, (_, count) in _PLAN.items():
        for field, name in aliases(uid).items():
            owner = field.endswith("Player")
            source = f"wpn_{uid}_silencer_fire_" + ("plr" if owner else "npc")
            if len(voices.samples("bo", source)) != count:
                raise ValueError(f"Unexpected original shot inventory for {name}")
            key = bank.voice("bo", source, "shot", owner)
            pcm, mix = bank.streams[key]
            if (
                not isinstance(pcm, tuple) or len(set(pcm)) != count or len(pcm) != count
                or (mix["channel"], mix["rate"], mix["channels"])
                != ((25, 44100, 2) if owner else (21, 22050, 1))
            ):
                raise ValueError(f"Incomplete local mix for {name}")
            sounds[name] = (pcm, mix)
            review[name] = bank.meta[key]
    return sounds, review
