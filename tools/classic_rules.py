"""Shared release policy for the optional classic MW2 build. No player data."""

import csv
import io
import re

import career

# One gun per listed level. Gaps are filled by equipment, perks or a token.
RANKS = {
    **dict.fromkeys([*career.STARTERS, "riotshield"], 1),
    "famasauto": 6, "scar": 8, "mpl": 11, "kriss": 12, "m4classic": 14,
    "m79": 16, "mg4": 18, "m4commando": 20, "aa12": 22, "g36c": 24,
    "tavor": 26, "glock": 27, "usas12": 28, "p90": 30, "chinalake": 32,
    "ak74u": 34, "wa2000": 35, "enfield": 36, "coltanaconda": 38, "ksg12": 40,
    "fal": 42, "stinger": 43, "aug": 44, "m16": 46, "m16classic": 48,
    "striker": 49, "m14classic": 50, "s12": 51, "r870": 52, "ranger": 53,
    "strela": 54, "beretta393": 56, "g3": 57, "ballistic": 58, "mk48": 59,
    "peacekeeper": 60, "mg36": 61, "uzi": 62, "crossbow": 64, "fulluzi": 65,
    "beretta": 66, "dragunov": 67, "masada": 68, "spectre": 69, "pkp": 70,
    "javelin": 72, "augrifle": 73, "m240": 74, "m1014": 75, "crossbow3": 76,
    "scar556": 77, "qbb": 78, "mk46": 80, "fad": 81, "m21": 82,
    "fhj18": 83, "tmp": 84, "type95": 85, "ak47classic": 86, "fn2000": 87,
    "acr68": 88, "ksg": 90, "cm901": 91, "deserteagle": 92, "olympia": 93,
    "rpg": 94, "m14ebr": 95, "model1887": 96, "deserteaglegold": 97, "galil": 98,
    "ak47": 100,
}
TOKENS = (10, 15, 23, 31, 39, 47, 55, 63, 71, 79, 89, 99)
KILLS = {
    "uav": 3, "airdrop": 4, "counter": 4, "predator": 5, "sentry": 5,
    "precision": 6, "harrier": 7, "heli": 7, "emergency": 8, "pave": 9,
    "bomber": 9, "chopper": 11, "ac130": 11, "emp": 15, "nuke": 25,
}
FREE = ("uav", "airdrop", "predator")
PAID = tuple(k for k in KILLS if k not in FREE)

# Only borrow the tier thresholds and XP. Progress is always keyed by the
# weapon the player used. Only offer optics actually present on the model.
TIERS = {"ak47classic": "ak47", "ak74u": "mp5k", "peacekeeper": "ump45", "dragunov": "m21"}
MOUNTS = {
    "ak47classic": "gl reflex silencer acog fmj xmags",
    "ak74u": "rof reflex acog fmj xmags",
    "peacekeeper": "rof reflex silencer fmj eotech xmags",
    "dragunov": "silencer fmj xmags",
}
SIDES = ("chinalake", "ballistic", "strela", "crossbow", "fhj18", "crossbow3")


def encoded(rows):
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode("ascii")


def unlocks(data):
    rows = list(csv.reader(data.decode("ascii").splitlines()))
    native = {r[0]: r[2] for r in rows if r[1] == "weapon"}
    if native.keys() - RANKS.keys() != {"m40a3"}:
        raise ValueError("Wrong unlock table")
    seen = set()
    for row in rows:
        key, kind, value = row[:3]
        parent = career.parent(key, kind)
        if parent in native and native[parent] == value:
            # Keep existing stat indices intact. Out-of-career entries have
            # no button and are rejected by the same server-side policy.
            row[2] = str(RANKS.get(parent, 101) - 1)
        if re.fullmatch(r"token_[0-9]+", key):
            i = int(key[6:])
            seen.add(i)
            row[2] = str(TOKENS[i - 1] - 1)
    if len(seen) != len(TOKENS):
        raise ValueError("Incomplete token schedule")
    return encoded(rows)


LEGACY = {"ak47classic": MOUNTS["ak47classic"].split(), "ak74u": ["acog", "xmags"]}
NOTES = {
    "ak47classic": "Fully automatic. High damage at medium range.",
    "ak74u": "Fully automatic. Compact and effective at close range.",
    "peacekeeper": "Fully automatic. Accurate at medium range.",
    "dragunov": "Semi-automatic. Effective at long range.",
}
