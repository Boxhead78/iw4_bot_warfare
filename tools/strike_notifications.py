"""Build earned-reward notifications against the local IW4x splash settings.

Only local builds extend the table. Preserve every old ID in position.
Older installations without a splash table keep the GSC notification path.
"""
from pathlib import Path
import zipfile

import arsenal_menu as menu
import career
import strike_assets
import weapon_awards

TABLE = "mp/splashtable.csv"
STRINGS = "localizedstrings/bw_strikes.str"
FILES = {TABLE, STRINGS, weapon_awards.TABLE}


def read(archives: list[Path]) -> bytes | None:
    bases = []
    for path in archives:
        if not path.is_file():
            continue
        with zipfile.ZipFile(path) as archive:
            count = archive.namelist().count(TABLE)
            if not count:
                bases.append(None)
            elif count != 1 or archive.getinfo(TABLE).file_size > 1_000_000:
                raise ValueError("Invalid local notification settings")
            else:
                bases.append(archive.read(TABLE))
    return matching(bases)


def matching(bases: list[bytes | None]) -> bytes | None:
    if not bases or len(set(bases)) != 1:
        raise ValueError("Missing or inconsistent client/server notification settings")
    return bases[0]


def local(root: Path) -> bytes | None:
    return read([root / name for name in career.MOUNTS])


def sound(key: str) -> str:
    if key in ("overwatch", "osprey", "stealthhelo", "escort", "gunship", "strafe"):
        return "mp_killstreak_heli"
    if key in ("advanced", "recon", "guardian", "remote", "vest", "trap", "reconarmor", "ims", "sam"):
        return "mp_killstreak_radar"
    return "mp_killstreak_jet"


def files(base: bytes | None, *, recordings=False) -> dict[str, bytes]:
    if base is None:
        return {}
    rows = [line.split(b",") for line in base.splitlines()]
    names = {row[0].lower() for row in rows}
    if not {b"uav", b"nuke", b"helicopter_minigun"} <= names or any(
        len(row) != 12 or row[0].lower().startswith((b"bw_earned_", b"bw_used_", b"bw_destroyed_", b"bwgun_")) for row in rows
    ):
        raise ValueError("Unexpected or already extended IW4x notification settings")
    choices = menu.catalog()[4]
    lines = []
    strings = ['VERSION "1"', 'REFERENCE "BW_REWARD_N"', 'LANG_ENGLISH "&&1 POINT STREAK!"']
    for key, badge in strike_assets.ICONS.items():
        reward = choices[key]
        if reward.kind == "specialist":
            continue
        name = "bw_earned_" + key
        detail = name.upper()
        if any(c in reward.name for c in ('"', "\r", "\n", "\\")):
            raise ValueError("Invalid localized reward name " + key)
        strings.extend([f'REFERENCE "{detail}"', f'LANG_ENGLISH "{reward.name} ready."'])
        # The killstreak renderer looks up a stock reward ID for the icon.
        # The ordinary award renderer takes this material from the row.
        if recordings:
            from field_audio import issued

            cue = issued(key)
        else:
            cue = sound(key)
        lines.append([name, "BW_REWARD_N", detail, badge, 2.5, 0.25, 0.75, 0.25, 1, cue, "", "splash"])
    # The gun seat is shared. Only its tagged tiltrotor gets these cards.
    for ref, label in (("bw_used_osprey", choices["osprey"].name),
                       ("bw_destroyed_osprey", "Osprey Gunner destroyed!")):
        name = ref.upper()
        strings.extend([f'REFERENCE "{name}"', f'LANG_ENGLISH "{label}"'])
        lines.append([ref, name, name, "", 4, 1, 1, 1, 1, "null", "", "playercard_splash"])
    separator = b"" if base.endswith(b"\n") else b"\n"
    for part, title in weapon_awards.BONUS.items():
        strings.extend([f'REFERENCE "BW_TASK_{part.upper()}"', f'LANG_ENGLISH ": {title}"'])
    for part, (en, de) in weapon_awards.GOALS.items():
        strings.extend([f'REFERENCE "BW_GOAL_{part}"', f'LANG_ENGLISH "{en}"',
                        f'REFERENCE "BW_DE_{part}"', f'LANG_ENGLISH "{de}"'])
    strings.extend(['REFERENCE "BW_WEAPON_MASTERY"', 'LANG_ENGLISH ": Mastery"'])
    challenges = weapon_awards.extend(lines, rows)
    return {TABLE: base + separator + career.table(lines), weapon_awards.TABLE: challenges,
            STRINGS: ("\n".join([*strings, "ENDMARKER"]) + "\n").encode("ascii")}
