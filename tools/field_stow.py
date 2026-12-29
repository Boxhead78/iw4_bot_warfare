"""Bind missing weapon stow sounds in a private, already prepared IW4 zone.

The mounted 'weap_putaway' points to silence. When a regular stow already
has a mechanical marker, patch only the silent quick animation. An owner
field there would also play over the original action. Positional cues for
other listeners belong on the weapon, not on the viewmodel.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import combinations

# The first alias is positional. The second is local to the person switching.
SOURCES = {
    "mw": ("bw_stow_mw", "bw_stow_mw_plr"),
    "bo": ("bw_stow_bo", "bw_stow_bo_plr"),
    "shoulder": ("bw_q8_025", "bw_q8_026"),
    "generic": ("bw_q8_073", "bw_q8_074"),
    "launcher": ("bw_q8_008", "bw_q8_004"),
}
# Existing prepared T6 and IW5 handling cues. The two reward weapons have
# owner markers on every drop, so only their world aliases are bound here.
SPECIAL = {
    "at4": {"law72": "bo", "smaw2": "shoulder"},
    "usp": {"ballistic": "bo"},
    "stinger": {"strela": "bo"},
    "rpg": {"valkyrie": "bo"},
    "m240": {"deathmachine": "generic"},
    "m79": {
        "crossbow": "bo",
        "chinalake": "bo",
        "crossbow3": "generic",
        "m320": "launcher",
        "xm25": "launcher",
        "warmachine": "shoulder",
    },
}
ANIMS = ("dropAnim", "quickDropAnim", "emptyDropAnim")
# Only these clips are shared by more than one type of stow with no owner
# marker. The LAW animation also handles lowering an empty launcher.
QUICK = {
    "m4classic": ("viewmodel_bw_h_m4classic_9", 8, "mw"),
    "law72": ("viewmodel_bw_sp_law72_07", 15, "bo"),
    "chinalake": ("viewmodel_bw_sp_chinalake_10", 12, "bo"),
}
MARKERS = {
    "m4classic": ("bw_cf_071", "", "bw_cf_071"),
    "law72": ("bw_sp_000", "", ""),
    "chinalake": ("bw_sp_029", "", "bw_sp_029"),
    "m60e4": ("bw_cf_138",) * 3,
    "deathmachine": ("weap_rpd_drop_plr",) * 3,
    "warmachine": ("weap_m79_putaway_plr",) * 3,
}


@lru_cache(maxsize=1)
def targets():
    import arsenal_profiles as profiles
    from field_classic_io import NAMES

    files = {
        "weapons/mp/" + profiles.weapon_name(uid, parts): (uid, source)
        for group, source in (("iw3multi", "mw"), ("t5multi", "bo"))
        for uid in NAMES[group]
        for parts in profiles.variants(profiles.PROFILES[uid])
    }
    for weapon in ("ak47classic", "ak74u", "m40a3", "dragunov", "gl_ak47classic"):
        attachments = {
            "ak47classic": ("acog", "fmj", "gl", "reflex", "silencer", "xmags"),
            "ak74u": ("acog", "xmags"),
        }.get(weapon, ())
        for size in range(3):
            for parts in combinations(attachments, size):
                if parts == ("acog", "reflex"):
                    continue
                files["weapons/mp/" + "_".join((weapon, *parts, "mp"))] = weapon, "mw"
    for base, names in SPECIAL.items():
        for uid, source in names.items():
            files[f"weapons/mp/{base}_none_none_bw{uid}_mp"] = uid, source
    return files


def _parse(raw, uid):
    # Keep original delimiters, key order and redundant legacy fields intact.
    trailing = uid == "ak74u" and raw.endswith(b"\\")
    parts = (raw[:-1] if trailing else raw).decode("ascii").split("\\")
    if parts[0] != "WEAPONFILE" or len(parts) % 2 == 0:
        raise ValueError(f"Malformed weapon file for {uid}")
    fields = {}
    for key, value in zip(parts[1::2], parts[2::2], strict=True):
        if (
            not key
            or key in fields
            and not (
                uid in ("ak47classic", "ak74u", "m40a3", "dragunov", "gl_ak47classic")
                and key == "guidedMissileType"
                and fields[key] == value == "None"
            )
        ):
            raise ValueError(f"Ambiguous field {uid}.{key}")
        fields[key] = value
    if not all(fields.get(k) for k in ANIMS):
        raise ValueError(f"Missing stow animation for {uid}")
    if uid in QUICK:
        clip = QUICK[uid][0]
        if any((fields[k] == clip) != (not event) for k, event in zip(ANIMS, MARKERS[uid], strict=True)):
            raise ValueError(f"Unexpected quick stow for {uid}")
    return parts, fields, trailing


def _notes(fields):
    notes = {}
    for line in fields.get("notetrackSoundMap", "").splitlines():
        key, value = line.split()
        if key in notes:
            raise ValueError(f"Duplicate sound marker {key}")
        notes[key] = value
    if len(notes) > 16:
        raise ValueError("Too many weapon sound markers")
    return notes


def update(path, data):
    """Update an unambiguous original file once. Reject incomplete edits."""
    target = targets().get(path)
    if target is None:
        return data
    uid, source = target
    parts, fields, trailing = _parse(data, uid)
    world, owner = SOURCES[source]
    field_owner = "" if uid in MARKERS else owner
    current = fields.get("putawaySound", ""), fields.get("putawaySoundPlayer", "")
    notes = _notes(fields) if uid in QUICK else {}
    if current == (world, field_owner):
        if uid in QUICK and notes.get(owner) != owner:
            raise ValueError(f"Missing quick marker for {uid}")
        return data
    if current not in (("weap_putaway", ""), ("", "")) or owner in notes:
        raise ValueError(f"Unexpected stow binding for {uid}")
    changes = {"putawaySound": world}
    if field_owner:
        changes["putawaySoundPlayer"] = field_owner
    if uid in QUICK:
        if len(notes) == 16 or not set(filter(None, MARKERS[uid])) <= set(notes.values()):
            raise ValueError(f"Unexpected sound map for {uid}")
        changes["notetrackSoundMap"] = fields["notetrackSoundMap"].rstrip("\n") + f"\n{owner} {owner}"
    for key, value in changes.items():
        if key in fields:
            parts[2 + 2 * parts[1::2].index(key)] = value
        else:
            parts.extend((key, value))
    return "\\".join(parts).encode("ascii") + (b"\\" if trailing else b"")


def verify(path, data, events, *, fitted):
    """Compare every loaded clip with the expected owner events for that view."""
    uid, source = targets()[path]
    _, fields, _ = _parse(data, uid)
    expected = MARKERS.get(uid, ("",) * 3)
    owner = SOURCES[source][1]
    if fitted and update(path, data) != data:
        raise ValueError(f"Unfitted stow for {uid}")
    for key, original in zip(ANIMS, expected, strict=True):
        clip = fields[key]
        event = owner if fitted and uid in QUICK and not original else original
        if clip not in events or tuple(events[clip]) != ((event,) if event else ()):
            raise ValueError(f"Unexpected owner event on {uid}.{key} ({clip})")


def add_markers(bank, zone, read):
    """Repack only three verified empty marker tracks and preserve their motion."""
    from field_bolt import Clip

    for name, frames, source in QUICK.values():
        clip = read(zone, name)
        if clip.frames != frames or [(zone.slots[k], t) for k, t in clip.notes] != [("end", 1.0)]:
            raise ValueError(f"Unexpected source clip {name}")

        def copy(tracks):
            return {bank.slot(zone.slots[k]): values for k, values in tracks.items()}

        notes = [(bank.slot(SOURCES[source][1]), 0.0), (bank.slot("end"), 1.0)]
        bank.store(name, Clip(clip.head, frames, notes, copy(clip.rotations), copy(clip.positions)))


def render(voices):
    """Use three short takes of handling foley from each supplied game."""
    import field_recordings as recordings

    paths = {
        "mw": [f"foley/foly_gear_rattle_walk{i}.wav" for i in (2, 3, 5)],
        "bo": [rf"sound\fly\gear\rattle\rattle_0{i}.wav" for i in (1, 2, 4)],
    }
    result = {}
    for source, files in paths.items():
        takes = []
        for path in files:
            x = recordings.mono(voices.wave(source, path, recordings.RATE))
            # Preserve the onset and the main rustle. Fade the tail before
            # the next weapon's draw to avoid a second apparent movement.
            size = round(recordings.RATE * 0.32)
            if len(x) < size:
                raise ValueError(f"Short handling source {path}")
            sample = recordings.edge(x[:size], 0.001, 0.100)
            takes.append(recordings.pack(sample, False, 0.86))
        if len(set(takes)) != len(files):
            raise ValueError("Repeated handling take")
        for index, name in enumerate(SOURCES[source]):
            mix = {"pitch": (0.975, 1.025), "flags": 4, "channels": 1, "rate": recordings.RATE}
            if index:
                mix.update(channel=17, near=7, reach=500, gain=0.116, duck=0.9)
            else:
                mix.update(channel=3, near=12, reach=570, gain=0.14, duck=0.7)
            result[name] = tuple(takes), mix
    return result
