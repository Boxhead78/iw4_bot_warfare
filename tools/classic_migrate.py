"""Migrate only the class overlay, reward selection and local preview.

Never change binary stats. The installer backs up the old files first.
"""

import re

import arsenal_menu as menu
import arsenal_profiles
import arsenal_secondaries
import classic_rules as rules
from classic_weapons import LIVE


def replace_gun(key):
    if key in LIVE or key == "none":
        return key
    direct = {"m40a3": "cheytac", "evo": "kriss", "stakeout": "spas12",
              "mp5compact": "mp5k", "scar30": "scar", "fiveseven": "usp",
              "python": "coltanaconda", "p99": "usp", "l118a": "cheytac",
              "ashield": "riotshield", "law72": "rpg", "smaw": "stinger",
              "smaw2": "stinger", "xm25": "rpg", "m320": "rpg"}
    if key not in direct and key not in arsenal_profiles.PROFILES:
        raise ValueError("Unrecognized class weapon")
    target = direct.get(key, menu.parent(key))
    if target not in rules.RANKS or menu.is_secondary(key) != menu.is_secondary(target):
        raise ValueError("Cannot match weapon slot")
    return target


def trio(ids):
    if len(ids) != 3:
        raise ValueError("Invalid reward selection")
    # Keep any still valid picks. Fill only missing or colliding slots.
    result = []
    used = set()
    for key in [*ids, *rules.FREE]:
        key = "uav" if key == "radar" else key
        if key in rules.KILLS and rules.KILLS[key] not in used:
            used.add(rules.KILLS[key])
            result.append(key)
        if len(result) == 3:
            return result
    raise ValueError("Missing starting rewards")


def selection(fields):
    result = list(fields)
    for i in (0, 3):
        old = result[i]
        gun = replace_gun(old)
        if gun != old:
            # Drop mounts and finishes belonging to the former weapon only.
            result[i:i + 3] = [gun, "none", "none"]
            if i == 0:
                result[6] = "none"
    return result


def record(blob):
    fields = blob.decode("ascii").split(",")
    if fields[0] == "pack1" and len(fields) == 5:
        fields[2:] = trio(fields[2:])
    elif fields[0] == "points1" and len(fields) >= 2:
        fields[2:] = [k for k in fields[2:] if k in rules.PAID]
    elif (fields[0], len(fields)) in (("bw1", 12), ("bw2", 13)):
        changed = selection(fields[1:7] + [fields[12] if len(fields) == 13 else "none"])
        if changed[:6] != fields[1:7]:
            fields[1:7] = changed[:6]
            if changed[6] == "none":
                fields = ["bw1", *fields[1:12]]
            fields[7:10] = ["none"] * 3
    else:
        raise ValueError("Unrecognized class record")
    return ",".join(fields).encode("ascii")


def preview(blob):
    header, *lines = blob.decode("ascii").splitlines()
    items = dict(line.split("=", 1) for line in lines)
    if header != "IW4X-LOBBY-1" or len(lines) != len(items):
        raise ValueError("Unrecognized lobby preview")
    for group in ("bwh_", "bwg_"):
        if group + "tier" in items:
            keys = [group + s for s in "xyz"]
            items.update(zip(keys, trio([items[k] for k in keys])))
    for group in ("bwh_", "bwa_"):
        for i in range(15):
            keys = [group + s + str(i) for s in "pabscdv"]
            if keys[0] in items:
                items.update(zip(keys, selection([items[k] for k in keys])))
    progress = ((set(arsenal_profiles.PROFILES) & LIVE) | set(rules.TIERS) | set(rules.SIDES))
    allowed = {"bwk": set(rules.PAID), "bwd": progress, "bwq": progress,
               "bwc": progress - menu.SECONDARY - set(arsenal_secondaries.SECONDARY)}
    for name in list(items):
        prefix, _, key = name.partition("_")
        if prefix in allowed and key not in ("prestige", "invalid") and key not in allowed[prefix]:
            del items[name]
    if "bwh_tier" in items:
        for gun in rules.TIERS:
            items.setdefault("bwc_" + gun, "0")
            if "bwd_prestige" in items:
                for prefix in ("bwd_", "bwq_"):
                    items.setdefault(prefix + gun, "0")
    return (header + "\n" + "".join(k + "=" + v + "\n" for k, v in sorted(items.items()))).encode("ascii")


def project(path, data):
    if path.name == "loadouts.dat":
        return preview(data)
    if re.fullmatch(r"v1_[0-9a-fA-F]+_(?:[0-9]{1,2}|(?:points|package)_[0-9]{1,2})\.txt", path.name):
        return record(data)
    return data
