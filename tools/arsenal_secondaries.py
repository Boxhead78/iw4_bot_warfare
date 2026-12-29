"""Class-menu metadata for locally mounted launchers and special equipment.

The default build contains no imported game data and does not advertise an
unavailable weapon. Duplicate references in different games have one slot.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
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
                           "Twin blades for melee. Fires one blade.", (52, 94, 29, 19, 100)),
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
    # Keep these IDs at the end of the optional ledger. Menu display order
    # is separately derived from the rank, including native launchers.
    "crossbow3": Secondary("bo2", "m79", "Repeating Crossbow", 68,
                           "Three explosive bolts. Semi-automatic.", (77, 89, 73, 33, 65)),
    "ashield": Secondary("bo2", "riotshield", "Assault Shield", 46,
                         "Portable cover. Strike enemies at close range.", (50, 40, 50, 50, 50)),
    "smaw2": Secondary("bo2", "at4", "SMAW", 62,
                       "Single shot. Free aim or lock on to aircraft.", (79, 94, 86, 9, 50)),
    "knife2": Secondary("bo2", "usp", "Ballistic Knife", 37,
                        "Twin blades for melee. Fires one blade.", (52, 94, 29, 19, 100)),
}
# Keep the release's original IDs in saved classes and on the progress
# sheet. These are separately modelled versions of the same weapons.
FORMS = {"smaw2": "smaw", "knife2": "ballistic"}
LEDGER = tuple(k for k in ITEMS if k not in FORMS)
# A single row equips one weapon. Saved IDs continue to select the
# matching model. A smaller package may offer only the base version.
PREFERRED = {"smaw": "smaw", "ballistic": "knife2"}
PRIMARY = frozenset(k for k, item in ITEMS.items() if item.platform == "riotshield")
SECONDARY = ITEMS.keys() - PRIMARY
SHIELD_MENU = "shield_primary"
SHIELD_SOURCE = "ui_mp/popup_cac_weapon_primary.menu"
SHIELD_SHA = "f35d7e86c9d63bb2149a1207f416dce70ebecb188197daebb89702eb00fc8c9f"
MENU = "rocket_secondary"
NATIVE = "at4 m79 stinger javelin rpg"


def offered(ids):
    """Keep the same order in every menu and in the server's preload."""
    requested = tuple(ids)
    if len(set(requested)) != len(requested) or set(requested) - ITEMS.keys():
        raise ValueError("Invalid secondary weapon selection")
    if any(key in requested and base not in requested for key, base in FORMS.items()):
        raise ValueError("A weapon design requires its original choice")
    return tuple(key for key in ITEMS if key in requested)


def choices(key, labels):
    return [key] + [k for k, base in FORMS.items() if base == key and k in labels]


def preferred(key, labels):
    choice = PREFERRED.get(key, key)
    return choice if choice in labels else key


def raw_name(key):
    return f"{ITEMS[key].platform}_none_none_bw{key}_mp"


def category_list(standard, labels):
    groups = dict(standard)
    for key, native, allowed in ((MENU, NATIVE, SECONDARY), (SHIELD_MENU, "riotshield", PRIMARY)):
        selected = [k for k in LEDGER if k in allowed and k in labels]
        if selected:
            groups[key] = (native, " ".join(selected))
    return groups


def shield_picker(front, supplied):
    """Retain the complete native shield action on the first row.

    The original class category is a direct equip button. Borrow its
    peers' existing tab handling for the new submenu. Never distribute
    the stock menu or silently replace a locally modified source.
    """
    target = b'open "bw_native_shield";'
    if front.count(target) != 1 or hashlib.sha256(supplied).hexdigest() != SHIELD_SHA:
        raise ValueError("Check local primary category and shield action")
    eol = b"\r\n" if b"\r\n" in supplied else b"\n"
    lines = supplied.splitlines(keepends=True)
    # Use the same action as the other weapon groups, keeping all focus
    # effects, the icon, navigation and popup depth of the original row.
    button = b"".join(lines[71:97]).replace(b"\\" + eol, eol)
    button = button.replace(b"textArg", b'"@MENU_RIOT_SHIELD_CAPS"')
    button = button.replace(b"menuArg", b'"popup_cac_shield_primary"')
    if not button.strip().endswith(b'open "popup_cac_shield_primary";'):
        raise ValueError("Invalid local weapon category")
    # The new row already plays the click once. Use lower case for
    # setplayerdata so it cannot expand the weapon reset macro twice.
    equip = b"".join(lines[155:276]).replace(b"setPlayerData", b"setplayerdata")
    parent = b"".join(lines[:154]) + button + b"".join(lines[276:])
    return front.replace(target, equip), parent


def register(games, labels, levels, selected):
    active = offered(selected)
    if "ashield" in active:
        # The BO2 catalogue replaces its former reference to the stock
        # shield. MW2's own row and the MW3 entry stay intact.
        games["bo2"].remove("riotshield")
    for key in active:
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
        required = ("idleAnim", "killIcon", "hudIcon")
        if key in PRIMARY:
            required += ("meleeAnim", "meleeChargeAnim", "meleeSwipeSound", "meleeSwipeSoundPlayer", "meleeHitSound")
            # IW4 handles the shield through melee. An enabled generic
            # shot instead drops the match with an unknown weapon type.
            shield = {"weaponType": "riotshield", "playerAnimType": "riotshield", "weaponClass": "rifle",
                      "adsFire": "1", "aimDownSight": "0", "clipOnly": "0", "fireTime": "0"}
            if any(cfg.get(k) != v for k, v in shield.items()) or int(cfg.get("meleeDamage", 0)) <= 0:
                raise ValueError(f"Missing shield action for {key}")
        else:
            required += ("fireAnim", "reloadAnim", "fireSound", "fireSoundPlayer")
        if key in FORMS:
            parent = ITEMS[FORMS[key]]
            if parent.platform != ITEMS[key].platform or parent.level != ITEMS[key].level:
                raise ValueError("A design must share its parent's unlock")
            if cfg.get("projectileModel") != "projectile_bw_" + key:
                raise ValueError("Missing projectile for weapon design")
        if key == "knife2" and cfg.get("rocketModel") != "cartridge_bw_knife2":
            raise ValueError("Missing loaded ballistic blade")
        if key == "crossbow3" and (cfg.get("clipSize") != "3" or cfg.get("weaponType") != "grenade"
                                     or cfg.get("projectileModel") != "projectile_bw_crossbow"):
            raise ValueError("Missing magazine or bolt for repeating crossbow")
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
    if key == "ashield":
        # The stock shield has one 2/5/15-kill sequence and no separate
        # prestige marksman challenge.
        tasks = [("m", "ch_shieldvet", "MARKSMAN", 3)]
    if FORMS.get(key, key) == "ballistic":
        tasks += [("e", "ch_expert_", "EXPERT", 8), ("x", "pr_expert_", "PRESTIGE_EXPERT", 3)]
    for code, stem, caption, tiers in tasks:
        for tier in range(1, tiers + 1):
            ref = f"bwgun_{key}_{code}{tier}"
            kind = "AIRCRAFT" if air else ("HEADSHOTS" if code in ("e", "x") else "KILLS")
            verb = "Shoot down " if air else "Get "
            de = "Vernichte " if air else ("Erziele " if kind == "HEADSHOTS" else "Eliminiere ")
            splash = f"{ref},,,,3.5,0.25,0.75,0.25,1,mp_challenge_complete,,bw_marks"
            native = stem if key == "ashield" else stem + item.platform
            details = [ref, f"CHALLENGE_{caption}_{tier}", "BW_WEAPON_" + key.upper(),
                       "mp/allChallengesTable.csv", native, str(4 + 2 * tier),
                       verb, de, "BW_GOAL_" + kind, "BW_DE_" + kind]
            yield splash, ",".join(details)


def profile_ranks(profiles):
    ranks = profiles.split("\nprofileLevel( id )\n", 1)[1].split("\n}", 1)[0]
    return {k: int(v) for k, v in re.findall(r'case "(\w+)": return (\d+);', ranks)}


def promotion_menu():
    """Let the stock splash slot draw a weapon or camouflage unlock.

    A splash widget may remain mounted while the current slot displays a
    different event. Hide each item as soon as the slot ceases to be ours.
    """
    lookup = 'tablelookupbyrow("mp/splashTable.csv", splashrownum(0), {})'
    active = f'visible when ( {lookup.format(11)} == "bw_weaponlevel" )'

    def field(column):
        return f'tablelookup("mp/bw_bling.csv", 0, {lookup.format(0)}, {column})'

    de = '( ( dvarint("loc_language") == 2 ) && !dvarint("loc_forceEnglish") )'
    name = f'tablelookup("mp/statstable.csv", 0, {field(2)}, 3)'
    icon = f'tablelookup("mp/statstable.csv", 0, {field(2)}, 6)'
    # For paint, resolve the localized finish from the same table and slot
    # as Create-a-Class. Its identifier stays independent of unlock order.
    title = f'locstring("@BW_ARM_UNLOCK_" + string({de} + 2 * ({field(3)} == "mp/camoTable.csv")))'
    label = f'locstring("@" + tablelookup({field(3)}, 0, {field("4 + " + de)}, 2))'
    return (
        '{ menuDef { name "bw_weaponlevel" rect 0 0 640 1 1 0 decoration '
        f'itemDef {{ rect -42 -177 84 42 2 2 style 3 decoration {active} forecolor 1 1 1 1 '
        f'exp material ( {icon} ) }} '
        f'itemDef {{ rect 0 -105 0 0 2 2 decoration {active} textfont 6 textalign 1 textscale .7 '
        'textstyle 3 glowColor .32 .42 .12 1 decodeEffect 100 3000 500 '
        f'exp text ( {title} ) }} '
        f'itemDef {{ rect 0 -85 0 0 2 2 decoration {active} textfont 0 textalign 1 textscale .375 '
        'textstyle 3 decodeEffect 50 3000 500 '
        f'exp text ( locstring("@" + {name}) + "   /   " + {label} + " " + {field(1)} ) }} }} }}\n'
    )


def promotion_rows(levels):
    """Provide one row per real unlock. Alternate designs share a level."""
    import arsenal_finishes as finish

    levels = dict(levels)
    if not levels or any(not re.fullmatch(r"[a-z0-9]+", k) or type(v) is not int or
                         not 1 <= v <= 100 for k, v in levels.items()):
        raise ValueError("Invalid promotion levels")
    # Keep the six columns of the mounted weapon table. The first two
    # rows supply localized labels to the same lookup as camoTable.
    ranks = ["bw_grade_0,,BW_ARM_LEVEL_0", "bw_grade_1,,BW_ARM_LEVEL_1"]
    messages = []

    def add(ref, level, name, source, english, german):
        ranks.append(f"{ref},{level},{name},{source},{english},{german}")
        # The triggering award has already sounded. This row provides
        # only the presentation without a second level-up cue.
        messages.append(f"{ref},,,,3.5,0.32,0.42,0.12,1,,,bw_weaponlevel")

    for key, level in levels.items():
        if key in FORMS:
            if levels.get(FORMS[key]) != level:
                raise ValueError("Alternate design has a different unlock")
            continue
        row = "bw_view_" + key
        add(row, level, row, "mp/bw_bling.csv", "bw_grade_0", "bw_grade_1")
        if "bw_" + key in finish.COAT:
            for slot in finish.ORDER:
                if finish.TARGETS[slot]:
                    add(f"bw_skin_{key}_{slot}", "", row, "mp/camoTable.csv", slot, slot)
    strings = ['REFERENCE "BW_ARM_UNLOCK_0"', 'LANG_ENGLISH "Weapon Unlocked"',
               'REFERENCE "BW_ARM_UNLOCK_1"', 'LANG_ENGLISH "Waffe freigeschaltet"',
               'REFERENCE "BW_ARM_UNLOCK_2"', 'LANG_ENGLISH "Camo Unlocked"',
               'REFERENCE "BW_ARM_UNLOCK_3"', 'LANG_ENGLISH "Tarnung freigeschaltet"',
               'REFERENCE "BW_ARM_LEVEL_0"', 'LANG_ENGLISH "Level"',
               'REFERENCE "BW_ARM_LEVEL_1"', 'LANG_ENGLISH "Stufe"']
    return ranks, messages, strings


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
    registered = LEDGER + tuple(k for k in FORMS if k in selected)
    rows[pairs].append("secondary," + "|".join(registered))
    for key in registered:
        item = ITEMS[key]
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

    profiles = Path(__file__).resolve().parents[1] / "maps/mp/bots/_bw_profiles.gsc"
    levels = profile_ranks(profiles.read_text(encoding="ascii"))
    levels.update({k: ITEMS[k].level for k in selected})
    unlocks, awards_list, words = promotion_rows(levels)
    rows[pairs].extend(unlocks)
    rows[messages].extend(awards_list)
    strings.extend(words)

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
