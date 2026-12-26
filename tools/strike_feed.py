"""Connect the installed IW4x feed call to the original strike artwork.

The local mod gets a one-call edit to the matching IW4x rawfile. Do not
distribute the installed script. An unknown version keeps its entire normal
feed and never receives an old damage callback.
"""
from hashlib import sha256
from pathlib import Path
import zipfile

import arsenal_menu
import arsenal_profiles
import career
import strike_assets
import strike_weapons

SOURCE = "maps/mp/gametypes/_damage.gsc"
HOOK = "scripts/mp/bw_feed.gsc"
KNOWN = "f4ad53edb2b0e97fb8296af1b6cf387b4cee56765c69699627c600c478e67053"
CALL = b"obituary( victim, attacker, sWeapon, sMeansOfDeath );"
REPLACE = rb"maps\mp\bots\_bw_display::announce( victim, attacker, eInflictor, sWeapon, sMeansOfDeath );"
# These effects can kill with a device or an area effect. A shot by a
# Juggernaut still belongs to the actual weapon in the player's hands.
DEVICES = (
    "ims", "strafe", "overwatch", "reaper", "assaultdrone", "osprey", "trap", "remote",
    "escort", "moab", "rcxd", "napalm", "mortar", "valkyrie", "dogs", "gunship",
    "hunter", "guardian", "hellstorm", "dragonfire", "stealthhelo", "swarm",
)
HELD = {"deathmachine": strike_weapons.BELT, "warmachine": strike_weapons.LAUNCHER}


def visual(key: str) -> str:
    return HELD.get(key, "bwfeed_" + key + "_mp")


FILES = {SOURCE, HOOK, *("weapons/mp/" + visual(k) for k in DEVICES)}


def read(archives: list[Path]) -> bytes | None:
    result = []
    for path in archives:
        if not path.is_file():
            continue
        with zipfile.ZipFile(path) as archive:
            count = archive.namelist().count(SOURCE)
            if not count:
                result.append(None)
            elif count != 1 or archive.getinfo(SOURCE).file_size > 1_000_000:
                raise ValueError("Invalid local IW4x damage hook")
            else:
                result.append(archive.read(SOURCE))
    return matching(result)


def matching(bases: list[bytes | None]) -> bytes | None:
    if not bases or len(set(bases)) != 1:
        raise ValueError("Inconsistent local IW4x damage scripts")
    return bases[0]


def local(root: Path) -> bytes | None:
    return read([root / name for name in career.MOUNTS])


def definition(key: str, label: str) -> bytes:
    # Feed only. The descriptor has no view rig or usable inventory slot.
    # It never reaches giveWeapon, callbackPlayerDamage or the stat tables.
    icon = strike_assets.ICONS[key]
    values = dict(displayName=label, weaponType="bullet", weaponClass="non-player",
                  inventoryType="exclusive", playerAnimType="none", fireType="Single Shot",
                  killIcon=icon, killIconRatio="1:1", hudIcon=icon, hudIconRatio="1:1",
                  ammoCounterIcon=icon, ammoCounterIconRatio="1:1",
                  clipSize=1, startAmmo=0, maxAmmo=1, fireTime=1000, noAmmoPickup=1,
                  bulletExplDmgMult=1, bulletExplRadiusMult=1)
    if any(c in str(v) for v in values.values() for c in ("\\", "\n", "\r", "\0")):
        raise ValueError("Invalid feed label")
    return ("WEAPONFILE" + "".join(f"\\{k}\\{v}" for k, v in values.items())).encode("ascii")


def files(source: bytes | None) -> dict[str, bytes]:
    if source is None or sha256(source).hexdigest() != KNOWN:
        return {}
    if source.count(CALL) != 1:
        raise ValueError("Expected one native feed call")
    result = {SOURCE: source.replace(CALL, REPLACE)}
    choices = arsenal_menu.catalog()[4]
    lines = ["init()", "{", "\tlevel.bw_feed = [];"]
    for key in (*DEVICES, *HELD):
        name = visual(key)
        if key in DEVICES:
            result["weapons/mp/" + name] = definition(key, choices[key].name)
            lines.append(f'\tprecacheitem( "{name}" );')
        lines.append(f'\tlevel.bw_feed["{key}"] = "{name}";')
    for key, info in arsenal_profiles.PROFILES.items():
        if info.view.startswith("bw_"):
            name = arsenal_profiles.weapon_name(key, ())
            lines.append(f'\tlevel.bw_feed["{key}"] = "{name}";')
    lines.append("}")
    result[HOOK] = ("\n".join(lines) + "\n").encode("ascii")
    return result
