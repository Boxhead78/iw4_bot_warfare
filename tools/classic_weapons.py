"""Assemble the classic armory from a local, complete release archive."""

import csv
from dataclasses import replace
from itertools import combinations
import re

import arsenal_menu
import arsenal_profiles
import classic_rules as rules
import weapon_awards

LIVE = set(rules.RANKS) | {"knife2"}  # retained second appearance of the same knife
PREFIX = "weapons/mp/"
OPTICS = {"reflex", "acog", "eotech"}
SILENCED = {"dragunov": "m21_silencer_none_bwm14ebr", "peacekeeper": "mp5k_silencer_none_bwmpl"}


def read_weapon(blob):
    fields = blob.decode("latin1").rstrip("\\").split("\\")
    if fields.pop(0) != "WEAPONFILE":
        raise ValueError("Invalid local weapon")
    if len(fields) % 2:
        fields.append("")
    return dict(zip(fields[::2], fields[1::2]))


def variant(weapons, gun, parts):
    key = "_".join((gun, *sorted(parts), "mp"))
    target = PREFIX + key
    base = PREFIX + gun + "_mp"
    if target in weapons and gun != "dragunov":
        return
    if gun == "ak47classic":
        raise ValueError("Missing mounted Classic configuration " + key)
    source = PREFIX + gun + ("_acog_mp" if "acog" in parts else "_mp")
    weapon = read_weapon(weapons[source])
    hidden = weapon["hideTags"].splitlines()
    for part in parts:
        if part == "fmj":
            weapon.update(penetrateMultiplier="2", impactType="bullet_explode", tracerType="fmj_tracer")
        elif part == "xmags":
            weapon["clipSize"] = str(int(read_weapon(weapons[base])["clipSize"]) * 3 // 2)
        elif part == "rof":
            weapon["fireTime"] = f'{float(weapon["fireTime"]) * .8:.4f}'
        elif part == "reflex":
            hidden.remove("tag_reflex_sight" if gun == "ak74u" else "tag_reflex")
            if gun == "ak74u":
                hidden.remove("tag_ak47_mount")
        elif part == "eotech":
            hidden.remove("tag_holo")
        elif part == "silencer":
            hidden.remove("tag_silencer")
            silent = read_weapon(weapons[PREFIX + SILENCED[gun] + "_mp"])
            for name in ("fireSound", "fireSoundPlayer", "fireSoundPlayerAkimbo",
                         "lastShotSound", "lastShotSoundPlayer", "viewFlashEffect", "worldFlashEffect"):
                if silent.get(name):
                    weapon[name] = silent[name]
            weapon["silenced"] = "1"
            for name in ("maxDamageRange", "minDamageRange"):
                weapon[name] = str(round(float(weapon[name]) * .75))
        elif part != "acog":
            raise ValueError(key)
    weapon["hideTags"] = "\n".join(hidden)
    if gun == "dragunov":
        for tag in ("gunModel", "worldModel"):
            for slot in range(2, 10):
                weapon[tag + str(slot)] = weapon[tag]
    weapons[target] = ("WEAPONFILE" + "".join("\\" + k + "\\" + v
                                             for k, v in weapon.items())).encode("latin1")


def weapons(data):
    pairs = []
    for key, options in rules.MOUNTS.items():
        attachments = options.split()
        variant(data, key, ())
        for part in attachments:
            variant(data, key, (part,))
        for a, b in combinations(attachments, 2):
            if a in OPTICS and b in OPTICS:
                continue
            variant(data, key, (a, b))
            pairs.extend([[f"{key}_{a}_{b}", 1], [f"{key}_{b}_{a}", 1]])
    for path in list(data):
        if not path.startswith(PREFIX):
            continue
        name = path[len(PREFIX):]
        if (name.startswith("bwfeed_") or name == "m40a3_mp" or
                "_bw" in name and name.split("_bw")[-1].split("_")[0] not in LIVE):
            del data[path]
    return pairs


def rows(data, path):
    return list(csv.reader(data[path].decode("ascii").splitlines()))


def retained(row):
    name = row[0] if row else ""
    if name.startswith(("bw_view_", "bw_skin_", "bwgun_")):
        return name.removeprefix("bw_view_").removeprefix("bw_skin_").removeprefix("bwgun_").split("_")[0] in LIVE
    return True


def milestones(data, path):
    # Shared splash layout, independent card/weapon key on every row.
    original = rows(data, path)
    for row in original:
        if not retained(row):
            continue
        if row and row[0].startswith("bw_view_") and path == "mp/bw_bling.csv":
            row[1] = rules.RANKS.get(row[0][8:], rules.RANKS["ballistic"])
        yield row
        if row and (row[0].startswith("bw_skin_famasauto_") or row[0] == "bw_view_famasauto"):
            for gun in rules.TIERS:
                copy = [str(x).replace("famasauto", gun) for x in row]
                if row[0] == "bw_view_famasauto" and path == "mp/bw_bling.csv":
                    copy[1] = rules.RANKS[gun]
                yield copy


def bling(data, additions):
    path = "mp/bw_bling.csv"
    records = []
    for row in milestones(data, path):
        if row[0].startswith("side_"):
            key = row[0][5:]
            if key not in LIVE:
                # Decode the old mastery page without offering this entry.
                row[5] = "0"
            else:
                row[2] = rules.RANKS["ballistic" if key == "knife2" else key]
        if len(row) == 2 and row[0].split("_")[0] in arsenal_profiles.PROFILES:
            if row[0].split("_")[0] not in LIVE:
                continue
        records.append(row)
    data[path] = rules.encoded(records + additions + [["play_" + k, 1] for k in sorted(LIVE)])


def awards(data):
    path = "mp/splashtable.csv"
    cards = list(milestones(data, path))
    stock = {r[0]: r[2] for r in cards if r and r[0].startswith("ch_")}
    table = [r for r in rows(data, weapon_awards.TABLE) if retained(r)]
    tasks = {"fmj": ("xmags", "FMJ"), "reflex": ("eotech", "REFLEX"),
             "acog": ("thermal", "ACOG"), "silencer": ("heartbeat", "SILENCER"),
             "rof": ("akimbo", "RAPIDFIRE")}
    for gun, host in rules.TIERS.items():
        options = rules.MOUNTS[gun].split()
        # Tier and prestige XP come from the corresponding MW2 class.
        source = replace(arsenal_profiles.PROFILES["famasauto"], platform=host)
        titles = [t for t in weapon_awards.titles(gun, source, stock) if t[0] not in tasks]
        for task, (unlock, word) in tasks.items():
            name = "ch_" + host + "_" + task
            if (task not in options or name not in stock or
                    task == "silencer" and host in ("mp5k", "ump45")):
                continue
            if unlock in options:
                titles.append((task, "CHALLENGE_ATTACHMENT_" + word + "_1", stock[name]))
            else:
                titles.append((task, "BW_TASK_" + task.upper(), "CHALLENGE_GET_N_KILLS_" + word))
        for task, title, goal in titles:
            ref = f"bwgun_{gun}_{task}"
            table.append([ref, title, "BW_WEAPON_" + gun.upper(), *weapon_awards.details(task, goal, host, ref)])
            cards.append([ref, "", "", "", 3.5, 0.25, 0.75, 0.25, 1, "mp_challenge_complete", "", "bw_marks"])
    data[weapon_awards.TABLE] = rules.encoded(table)
    data[path] = rules.encoded(cards)


def previews(data):
    path = "mp/statstable.csv"
    native = rows(data, path)
    extra = []
    text = ('REFERENCE "BW_TASK_ACOG"\nLANG_ENGLISH "ACOG Scope"\n'
            'REFERENCE "BW_GOAL_KILLS_ACOG"\nLANG_ENGLISH " aimed kills with the ACOG Scope."\n'
            'REFERENCE "BW_DE_KILLS_ACOG"\nLANG_ENGLISH " Gegner mit dem ACOG-Visier."\n')
    labels = arsenal_menu.catalog()[1]
    for row in native:
        if len(row) < 5 or row[4] not in rules.TIERS:
            continue
        key = row[4]
        mounts = rules.MOUNTS[key].split()
        row[11:21] = mounts + [""] * (10 - len(mounts))
        card = row.copy()
        card[0] = card[4] = "bw_view_" + key
        card[1:4] = ["", "preview", "BW_WEAPON_" + key.upper()]
        card[7:9] = ["specialty_locked", "specialty_new"]
        extra.append(card)
        text += f'REFERENCE "{card[3]}"\nLANG_ENGLISH "{labels[key]}"\n'
    if len(extra) != len(rules.TIERS):
        raise ValueError("Missing IW4x weapon")
    data[path] = rules.encoded(native + extra)
    path = "localizedstrings/bw_arms.str"
    data[path] = data[path].replace(b"ENDMARKER", text.encode("ascii") + b"ENDMARKER")


def assemble(data):
    # Build weapon variants before discarding lab-only sources.
    pairs = weapons(data)
    data["mp/unlocktable.csv"] = rules.unlocks(data["mp/unlocktable.csv"])
    bling(data, pairs)
    awards(data)
    previews(data)
