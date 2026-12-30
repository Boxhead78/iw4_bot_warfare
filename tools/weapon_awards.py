"""Native in-game challenge cards and attachment previews for the added guns.

The stock award renderer indexes challengeState with the weapon reference.
That reference must never be extended in-place in an existing player save.
Use the game's queue, text effects, language keys, sound and XP schedule.
"""

import re

import arsenal_profiles as profiles
import career

TABLE = "mp/bw_awards.csv"
PARTS = ("reflex", "silencer", "fmj", "xmags", "eotech", "acog", "thermal", "heartbeat", "grip", "rof")
TASKS = ("fmj", "reflex", "silencer", "acog")
BONUS = {"reflex": "Red Dot Sight", "fmj": "FMJ", "silencer": "Silencer", "rof": "Rapid Fire"}


# IW4 may keep the generic splash widget open after First Blood or
# Headshot. Giving it either text field leaves an undecorated second
# caption over the next challenge. Only the challenge widget owns text.
# Reuse the stock criteria, and read the actual number in the local
# challenge table just as the Create-a-Class screen does.
GOALS = {
    "KILLS": (" kills with this weapon.", " Gegner mit dieser Waffe."),
    "HEADSHOTS": (" headshots with this weapon.", " Kopftreffer mit dieser Waffe."),
    "KILLS_ACOG": (" aimed kills with the ACOG Scope.", " Gegner mit dem ACOG-Visier."),
    "KILLS_REFLEX": (" kills with the Red Dot Sight.", " Gegner mit dem Rotpunktvisier."),
    "KILLS_SILENCER": (" kills with a Silencer.", " Gegner mit diesem Aufsatz."),
    "KILLS_RAPIDFIRE": (" kills with Rapid Fire.", " Gegner mit Schnellfeuer."),
    "KILLS_FMJ": (" bullet penetration kills with FMJ.", " Gegner mit Vollmantelgeschossen durch Deckung."),
}


def details(task, goal, platform, ref):
    if goal.startswith("SPLASHES_UNLOCKED_") or goal == "CHALLENGE_GET_ALL_ATTACHMENTS":
        # Localized stock unlock messages have no number. Column 1 is
        # empty on this row in splashTable, including on private builds.
        return ["mp/splashtable.csv", ref, 1, "", "", goal, goal]
    stem = {"m": "ch_marksman_", "e": "ch_expert_", "v": "pr_marksman_", "x": "pr_expert_"}
    if task[0] in stem and task[1:].isdigit():
        code = stem[task[0]] + platform
        column = 6 + 2 * (int(task[1:]) - 1)
    else:
        code = "ch_" + platform + "_" + task
        column = 6
    route = goal.removeprefix("CHALLENGE_GET_N_")
    if route not in GOALS:
        raise ValueError(f"Unknown weapon requirement {goal}")
    action = "Erziele " if route == "HEADSHOTS" else "Eliminiere "
    return ["mp/allChallengesTable.csv", code, column, "Get ", action,
            "BW_GOAL_" + route, "BW_DE_" + route]


def menu():
    # Keep the native glow, duration and fade. A queued First Blood can take
    # over after two seconds, before the stock per-letter effect has written
    # a full weapon name and challenge. Finish both lines early enough to read.
    ref = 'tablelookupbyrow("mp/splashTable.csv", splashrownum(0), 0)'
    role = f'tablelookup("{TABLE}", 0, {ref}, 1)'
    weapon = f'tablelookup("{TABLE}", 0, {ref}, 2)'
    title = f'locstring("@" + {weapon}) + locstring("@" + {role})'

    def cell(col):
        return f'tablelookup("{TABLE}", 0, {ref}, {col})'

    de = '( ( dvarint("loc_language") == 2 ) && !dvarint("loc_forceEnglish") )'
    count = f'tablelookup({cell(3)}, 0, {cell(4)}, int({cell(5)}))'
    detail = f'{cell("6 + " + de)} + {count} + locstring("@" + {cell("8 + " + de)})'
    return (
        '{ menuDef { name "bw_marks" rect 0 0 640 1 1 0 decoration '
        'itemDef { rect 0 -110 0 0 2 2 decoration visible 1 textfont 6 textalign 1 textscale .7 '
        'textstyle 3 glowColor .25 .75 .25 1 decodeEffect 40 3000 500 '
        f'exp text ( {title} ) }} '
        'itemDef { rect 0 -90 0 0 2 2 decoration visible 1 textfont 0 textalign 1 textscale .375 '
        f'textstyle 3 decodeEffect 20 3000 500 exp text ( {detail} ) }} }} }}\n'
    )


def titles(identifier, weapon, stock):
    for task, caption, tiers, goal in (
        ("m", "MARKSMAN", {"coltanaconda": 6, "ranger": 5}.get(weapon.platform, 8), "KILLS"),
        ("e", "EXPERT", 8, "HEADSHOTS"),
        ("v", "PRESTIGE_MARKSMAN", 3, "KILLS"),
        ("x", "PRESTIGE_EXPERT", 3, "HEADSHOTS"),
    ):
        for index in range(1, tiers + 1):
            yield task + str(index), f"CHALLENGE_{caption}_{index}", "CHALLENGE_GET_N_" + goal

    options = profiles.profile_options(weapon)
    if options and "ch_" + weapon.platform + "_mastery" in stock:
        yield "mastery", "BW_WEAPON_MASTERY", "CHALLENGE_GET_ALL_ATTACHMENTS"
    for task, unlock, word in (
        ("fmj", "xmags", "FMJ"),
        ("reflex", "eotech", "REFLEX"),
        ("silencer", "heartbeat", "SILENCER"),
        ("acog", "thermal", "ACOG"),
        ("rof", "akimbo", "RAPIDFIRE"),
    ):
        if task not in options and not (task == "acog" and identifier == "m14ebr"):
            continue
        # MW2 retains unused heartbeat splash rows for SMGs, but
        # neither unlockTable nor the mission callback enables them.
        if task == "silencer" and weapon.platform in {"kriss", "mp5k", "p90", "uzi", "ump45"}:
            continue
        native = stock.get("ch_" + weapon.platform + "_" + task)
        if not native:
            continue
        detail = native if unlock in options else "CHALLENGE_GET_N_KILLS_" + word
        caption = "CHALLENGE_ATTACHMENT_" + word + "_1"
        if unlock not in options:
            caption = "BW_TASK_" + task.upper()
        yield task, caption, detail


def extend(lines, stock_rows):
    stock = {row[0].decode('ascii'): row[2].decode('ascii') for row in stock_rows if row[0].startswith(b'ch_')}
    titles_by_ref = []
    for identifier, weapon in profiles.PROFILES.items():
        if not re.fullmatch(r"[a-z0-9]+", identifier):
            raise ValueError(f"Unknown weapon key {identifier}")
        for task, title, goal in titles(identifier, weapon, stock):
            ref = f"bwgun_{identifier}_{task}"
            lines.append([ref, "", "", "", 3.5, 0.25, 0.75, 0.25, 1,
                          "mp_challenge_complete", "", "bw_marks"])
            titles_by_ref.append([ref, title, "BW_WEAPON_" + identifier.upper(),
                                  *details(task, goal, weapon.platform, ref)])
    return career.table(titles_by_ref)
