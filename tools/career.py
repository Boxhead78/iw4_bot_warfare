"""Build the shared 100-level progression from local IW4x configuration.

Public levels are one-based. The engine's unlock and rank indices are zero-based.
Only modify rank gates and their dependent challenges. Player data is never read.
"""
from __future__ import annotations

from pathlib import Path
import re
import zipfile

from arsenal_profiles import PROFILES

CAP = 100
PRESTIGES = 10
POINTS = (5, 7, 10, 11, 13, 15, 17, 19, 23, 25, 27, 29, 31, 33, 35, 37, 41, 43, 47, 49,
          51, 53, 55, 57, 59, 63, 65, 66, 68, 69, 71, 75, 77, 81, 83, 85, 89, 91, 95, 99)
STARTERS = "at4 sa80 rpd m4 famas mp5k ump45 cheytac barrett pp2000 spas12 usp".split()
REWARDS = """
famasauto scar mp5compact kriss m79 mg4 m4commando aa12 tavor glock p90 vectorfast
coltanaconda fal stinger aug striker scar30 wa2000 beretta393 m16 ranger uzi falauto
beretta masada ak74u javelin augrifle m240 m1014 scar556 peacekeeper m21 tmp tavorcqb
fn2000 m40a3 acr68 deserteagle dragunov mp932 rpg m14ebr model1887 deserteaglegold ak47classic ak47
""".split()
# Fill unoccupied steps without changing a previous player's earned levels.
ADDITIONS = {"m14classic": 39, "m21classic": 61, "m4classic": 14, "m16classic": 48, "fulluzi": 54, "service": 9, "m1216": 98, "ksg": 82, "hs10": 72, "olympia": 56, "s12": 40, "ksg12": 32, "usas12": 26, "hamr": 94, "stoner63": 86, "lsat": 76, "mk46": 70, "pkp": 58, "m60": 52, "mg36": 44, "qbb": 38, "mk48": 28, "rpk": 20, "hk21": 8, "xpr50": 96, "dsr50": 84, "rsass": 74, "msr": 60, "svuas": 48, "as50": 34, "ballista": 24, "psg1": 12, "g11": 99, "an94": 95, "m8a1": 91, "smr": 89, "cm901": 83, "galil": 77, "type95": 75, "fad": 71, "swat556": 53, "type25": 33, "enfield": 29, "m27": 7, "fmg9": 81, "kap40": 65, "b23r": 53, "executioner": 85, "mp412": 57, "python": 37, "tac45": 25, "fiveseven": 49, "p99": 17, "cz75": 63, "makarov": 13, "asp": 5, "chicom": 43, "pdw57": 31, "evo": 41, "pp90m1": 35, "spectre": 27, "kiparis": 19, "mpl": 11, "msmc": 69, "pm63": 59, "mac11": 51, "pm9": 73, "mp7": 93, "l96a1": 55, "r870": 47, "stakeout": 23, "l118a": 15, "r700": 87, "w1200": 67, "m249saw": 79, "m60e4": 61, "skorpion": 39, "mp44": 97, "g36c": 21, "g3": 45}
LEVELS = {**dict.fromkeys(STARTERS, 1), **{key: 6 + 2 * i for i, key in enumerate(REWARDS)}, **ADDITIONS}
NATIVE = {ref: level for ref, level in LEVELS.items() if ref not in PROFILES}
UNLOCK = "mp/unlocktable.csv"
RANK = "mp/ranktable.csv"
ICONS = "mp/rankicontable.csv"
LABELS = "localizedstrings/bw_career.str"
FILES = {UNLOCK, RANK, ICONS, LABELS}
MOUNTS = ("main/iw4x/x86/iw4x_00.iwd", "iw4x/iw4x_00.iwd")

# Reuse the installed insignia, short names, promotion formatting and prestige
# icons. Reserve Commander for the final level. The suffix is read by _rank.gsc.
BANDS = (
    ("pvt", "Private"), ("pfc", "Private First Class"), ("spc", "Specialist"),
    ("cpl", "Corporal"), ("sgt", "Sergeant"), ("ssgt", "Staff Sergeant"),
    ("sfc", "Sergeant First Class"), ("msgt", "Master Sergeant"),
    ("1stsgt", "First Sergeant"), ("sgtmaj", "Sergeant Major"),
    ("csm", "Command Sergeant Major"), ("2ndlt", "Second Lieutenant"),
    ("1stlt", "First Lieutenant"), ("capt", "Captain"), ("maj", "Major"),
    ("ltcol", "Lieutenant Colonel"), ("col", "Colonel"), ("bgen", "Brigadier General"),
    ("majgen", "Major General"), ("ltgen", "Lieutenant General"),
    ("gen", "General"), ("comm", "Commander"),
)


def cost(index: int) -> int:
    """XP needed to fill this rank. The final MW2 segment continues through 100."""
    if not 0 <= index < CAP:
        raise ValueError("Invalid rank index")
    return (500 + 700 * min(index, 9) + 1000 * min(max(index - 9, 0), 19)
            + 1200 * min(max(index - 28, 0), 20) + 1500 * max(index - 48, 0))


def thresholds() -> list[int]:
    xp = [0]
    for index in range(CAP):
        xp.append(xp[-1] + cost(index))
    return xp


def table(rows: list) -> bytes:
    return ("\n".join(",".join(map(str, row)) for row in rows) + "\n").encode("ascii")


def ranks() -> dict[str, bytes]:
    xp = thresholds()
    ranks = [["index", "short", "min", "amount", "name", "text", "image", "max",
              "", "", "", "", "", "level", "rank", "", "notification", "unlock"],
             ["maxrank", CAP - 1] + [""] * 16]
    icons = [["index", *range(PRESTIGES + 1)], ["maxprestige", PRESTIGES] + [""] * PRESTIGES]
    strings = ['VERSION "1"']
    prestige = ["rank_prestige" + str(i) for i in range(1, PRESTIGES + 1)]
    index = 0
    for band, (key, name) in enumerate(BANDS):
        icon = "rank_" + ("cmdsgtmaj" if key == "csm" else key) + "1"
        label = "RANK_" + key.upper()
        full = label + "_FULL"
        for stage in range(1, 1 + (4 if band < 6 else 5 if key != "comm" else 1)):
            level = index + 1
            title = name + ("", " I", " II", " III", " IV")[stage - 1]
            text = full if stage == 1 else full + str(stage)
            if stage > (3 if band < 15 else 4):
                text = "BW_" + text
                strings.extend([f'REFERENCE "{text}"', f'LANG_ENGLISH "{title}"'])
            gate = "BW_UNLOCK_LV" + str(level)
            strings.extend([f'REFERENCE "{gate}"', f'LANG_ENGLISH "Unlocked at {title} (Lv{level})."'])
            ranks.append([index, key + str(stage), xp[index], cost(index), label, text, icon, xp[level],
                          "", "", "", "", "", level, level, "", full if stage == 1 else full + "_N", gate])
            icons.append([index, icon, *prestige])
            index += 1
    if index != CAP:
        raise ValueError("Incomplete rank schedule")
    return {RANK: table(ranks), ICONS: table(icons),
            LABELS: ("\n".join([*strings, "ENDMARKER"]) + "\n").encode("ascii")}


def read_unlocks(archive: Path) -> bytes:
    """Use only the original local IW4x settings. A mod archive is not a source."""
    with zipfile.ZipFile(archive) as source:
        if source.namelist().count(UNLOCK) != 1 or source.getinfo(UNLOCK).file_size > 1_000_000:
            raise ValueError("Invalid IW4x unlock table")
        return source.read(UNLOCK)


def matching(bases: list[bytes]) -> bytes:
    if not bases or len(set(bases)) != 1:
        raise ValueError("Missing or inconsistent client/server unlock settings")
    return bases[0]


def local(root: Path) -> bytes:
    return matching([read_unlocks(root / name) for name in MOUNTS if (root / name).is_file()])


def parent(ref: str, kind: str) -> str | None:
    if kind == "weapon":
        return ref
    if kind == "attachment":
        return ref.partition(" ")[0]
    if kind == "challenge":
        match = re.fullmatch(r"(?:tier_\d+|ch_marksman|ch_expert)_([a-z0-9]+)", ref)
        if match:
            return match.group(1)
        if ref.startswith("ch_"):
            return ref.split("_")[1]
    return None


def unlocks(base: bytes) -> bytes:
    lines = base.decode("ascii").splitlines(keepends=True)
    records = [line.split(",", 3) for line in lines]
    if not records or any(len(row) != 4 for row in records):
        raise ValueError("Malformed IW4x unlock table")
    weapons = [(ref, rank) for ref, kind, rank, _ in records if kind == "weapon"]
    old = dict(weapons)
    if len(weapons) != len(old) or old.keys() != NATIVE.keys() or any(
            not value.isdigit() or int(value) >= CAP for value in old.values()):
        raise ValueError("Unsupported IW4x weapon schedule")
    for row in records:
        ref, kind, rank, _ = row
        key = parent(ref, kind)
        if kind == "attachment" and old.get(key) != rank:
            raise ValueError(f"Unexpected attachment gate for {ref}")
        # Preserve default challenge levels, prestige, camos, perks, token
        # milestones, disabled items and every non-rank field byte-for-byte.
        if key in old and old[key] == rank:
            row[2] = str(NATIVE[key] - 1)
    return "".join(",".join(row) for row in records).encode("ascii")


def files(base: bytes) -> dict[str, bytes]:
    return {**ranks(), UNLOCK: unlocks(base)}
