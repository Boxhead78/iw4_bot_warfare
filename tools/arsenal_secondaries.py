"""Class-menu metadata for complete, locally mounted secondary weapons.

The default build contains no imported game data and does not advertise an
unavailable weapon. Duplicate references in different games have one slot.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Secondary:
    game: str
    platform: str
    label: str
    level: int
    note: str
    # Accuracy, damage, range, rate of fire, mobility on the IW4 card.
    bars: tuple[int, int, int, int, int]


ITEMS = {
    "law72": Secondary("bo1", "at4", "M72 LAW", 16,
                       "Single shot. Free aim or lock on to aircraft.", (76, 91, 83, 9, 56)),
    "chinalake": Secondary("bo1", "m79", "China Lake", 27,
                           "Pump action. Holds two explosive grenades.", (64, 86, 51, 24, 58)),
    "ballistic": Secondary("bo1", "usp", "Ballistic Knife", 37,
                           "Launches a blade. Fast melee attacks.", (52, 94, 29, 19, 100)),
    "strela": Secondary("bo1", "stinger", "Strela-3", 44,
                        "Surface-to-air missile. Requires a lock.", (97, 98, 97, 8, 45)),
    "crossbow": Secondary("bo1", "m79", "Crossbow", 53,
                          "Quiet launch. Stuck bolts explode after a delay.", (77, 91, 73, 12, 72)),
    "smaw": Secondary("mw3", "at4", "SMAW", 62,
                      "Single shot. Free aim or lock on to aircraft.", (79, 94, 86, 9, 50)),
    "fhj18": Secondary("bo2", "stinger", "FHJ-18 AA", 74,
                       "Guided anti-air missile. Requires a lock.", (98, 98, 100, 8, 44)),
    "m320": Secondary("mw3", "m79", "M320 GLM", 84,
                      "Single shot. Break-action grenade launcher.", (72, 88, 59, 14, 66)),
    "xm25": Secondary("mw3", "m79", "XM25", 94,
                      "Semi-automatic. Fires airburst grenades.", (74, 73, 77, 38, 49)),
}
MENU = "rocket_secondary"
NATIVE = "at4 m79 stinger javelin rpg"


def offered(ids):
    """Keep the same order in every menu and in the server's preload."""
    requested = tuple(ids)
    if len(set(requested)) != len(requested) or set(requested) - ITEMS.keys():
        raise ValueError("Invalid secondary weapon selection")
    return tuple(key for key in ITEMS if key in requested)


def raw_name(key):
    return f"{ITEMS[key].platform}_none_none_bw{key}_mp"


def category_list(standard, labels):
    selected = tuple(k for k in ITEMS if k in labels)
    if not selected:
        return standard
    return {**standard, MENU: (NATIVE, " ".join(selected))}


def register(games, labels, levels, selected):
    for key in offered(selected):
        item = ITEMS[key]
        if key in labels or key in levels or item.game not in games:
            raise ValueError(f"Duplicate or unknown weapon entry {key}")
        games[item.game].append(key)
        labels[key] = item.label
        levels[key] = item.level


def card(key):
    item = ITEMS[key]
    name = "bw_view_" + key
    row = [""] * 27
    row[0], row[2:5] = name, ["preview", "BW_WEAPON_" + key.upper(), name]
    row[6:9] = ["card_bw_" + key, "specialty_locked", "specialty_new"]
    row[22:] = list(map(str, item.bars))
    return ",".join(row)


def validate(data, selected):
    """Refuse a placeholder, a missing variant or an aliased world model."""
    for key in selected:
        path = "weapons/mp/" + raw_name(key)
        fields = data[path].decode("ascii").split("\\")
        if fields[0] != "WEAPONFILE" or len(fields) % 2 == 0:
            raise ValueError(f"Bad definition for {key}")
        cfg = dict(zip(fields[1::2], fields[2::2], strict=True))
        expected = {"displayName": ITEMS[key].label,
                    "gunModel": "viewmodel_bw_" + key, "worldModel": "weapon_bw_" + key}
        if len(cfg) != len(fields) // 2 or any(cfg.get(k) != v for k, v in expected.items()):
            raise ValueError(f"Mismatched model for {key}")
        required = ("idleAnim", "fireAnim", "reloadAnim", "fireSound", "fireSoundPlayer", "killIcon", "hudIcon")
        if not all(cfg.get(k) for k in required) or int(cfg["clipSize"]) < 1:
            raise ValueError(f"Missing weapon action for {key}")
        if ITEMS[key].platform in ("at4", "stinger"):
            locked = ITEMS[key].platform == "stinger"
            if (cfg.get("guidedMissileType") != "Sidewinder" or cfg.get("lockonSupported") != "1"
                    or cfg.get("requireLockonToFire") != str(int(locked))
                    or not 0 < float(cfg.get("maxSteeringAccel", 0)) < float("inf")):
                raise ValueError(f"Missing missile guidance for {key}")
        if key == "chinalake":
            cycle = float(cfg.get("fireTime", 0)) + float(cfg.get("rechamberTime", 0))
            if cfg.get("boltAction") != "1" or round(cycle * 1000) != 3050:
                raise ValueError("China Lake pump timing does not match the bot trigger")


def awards(key):
    """Use the native XP thresholds with a separate weapon name and count."""
    item = ITEMS[key]
    air = item.platform == "stinger"
    tasks = [("m", "ch_marksman_", "MARKSMAN", 8), ("v", "pr_marksman_", "PRESTIGE_MARKSMAN", 4 if air else 3)]
    if key == "ballistic":
        tasks += [("e", "ch_expert_", "EXPERT", 8), ("x", "pr_expert_", "PRESTIGE_EXPERT", 3)]
    for code, stem, caption, tiers in tasks:
        for tier in range(1, tiers + 1):
            ref = f"bwgun_{key}_{code}{tier}"
            kind = "AIRCRAFT" if air else ("HEADSHOTS" if code in ("e", "x") else "KILLS")
            verb = "Shoot down " if air else "Get "
            de = "Vernichte " if air else ("Erziele " if kind == "HEADSHOTS" else "Eliminiere ")
            splash = f"{ref},,,,3.5,0.25,0.75,0.25,1,mp_challenge_complete,,bw_marks"
            details = [ref, f"CHALLENGE_{caption}_{tier}", "BW_WEAPON_" + key.upper(),
                       "mp/allChallengesTable.csv", stem + item.platform, str(4 + 2 * tier),
                       verb, de, "BW_GOAL_" + kind, "BW_DE_" + kind]
            yield splash, ",".join(details)


def augment(data, keys):
    """Build only the additive rows after verifying all supplied weapons.

    Input is a loaded local menu archive. The caller owns the renderer,
    material and native tracking checks for the corresponding fastfile.
    Leave the base archive dictionary unchanged on failure.
    """
    selected = offered(keys)
    if not selected:
        return {}
    validate(data, selected)
    feed = "scripts/mp/bw_feed.gsc"
    text = "localizedstrings/bw_arms.str"
    paths = ("mp/bw_bling.csv", "mp/statstable.csv", "mp/splashtable.csv", "mp/bw_awards.csv")
    rows = {path: [] for path in paths}
    pairs, stats, messages, tasks = paths
    # The progress sheet has a stable schema even during a staged local
    # rollout. Only enabled rows get class cards or an inventory slot.
    rows[pairs].append("secondary," + "|".join(ITEMS))
    for key, item in ITEMS.items():
        rows[pairs].append(f"side_{key},{item.platform},{item.level},{item.label},{item.game},{int(key in selected)}")
    strings = ['REFERENCE "BW_SEC_KILLS"', 'LANG_ENGLISH "Kills"',
               'REFERENCE "BW_SEC_PLANES"', 'LANG_ENGLISH "Aircraft destroyed"',
               'REFERENCE "BW_GOAL_AIRCRAFT"', 'LANG_ENGLISH " enemy aircraft."',
               'REFERENCE "BW_DE_AIRCRAFT"', 'LANG_ENGLISH " feindliche Flugzeuge."']
    routes = []
    for key in selected:
        item = ITEMS[key]
        if not re.fullmatch(r"[a-z0-9]+", key) or not re.fullmatch(r"[A-Za-z0-9. -]+", item.label):
            raise ValueError(f"Unsafe secondary key or label {key}")
        rows[stats].append(card(key))
        strings += [f'REFERENCE "BW_WEAPON_{key.upper()}"', f'LANG_ENGLISH "{item.label}"']
        routes.append(f'\tlevel.bw_feed["{key}"] = "{raw_name(key)}";')
        for notification, detail in awards(key):
            rows[messages].append(notification)
            rows[tasks].append(detail)

    result = {}
    for path, additions in rows.items():
        old = data[path]
        used = {row.partition(b",")[0] for row in old.splitlines()}
        names = [row.partition(",")[0].encode("ascii") for row in additions]
        if used.intersection(names) or len(set(names)) != len(names):
            raise ValueError(f"Duplicate key in {path}")
        eol = b"\r\n" if b"\r\n" in old else b"\n"
        tail = [row.encode("ascii") for row in additions]
        result[path] = old + (b"" if old.endswith(b"\n") else eol) + eol.join(tail) + eol
    for path, suffix, lines in ((feed, b"}", routes), (text, b"ENDMARKER", strings)):
        old = data[path].rstrip()
        if not old.endswith(suffix):
            raise ValueError(f"Unknown end of {path}")
        result[path] = old[:-len(suffix)] + ("\n".join(lines) + "\n").encode("ascii") + suffix + b"\n"
    return result
