"""Weapon challenge browsers for the Classic IW4x selection.

The six original category names stay in the Challenges tree. Native rows
use the original challenge tables and player stats. All other rows are
read-only views of the server's weapon ledger, never the host gun's stats.
"""

import csv
import io
import re

import arsenal_menu as menu
import arsenal_preview as preview
import arsenal_profiles as profiles
import arsenal_scroll as scroll
import arsenal_secondaries as special
import arsenal_style as ui
import classic_rules as rules
import weapon_awards as awards

PAGE = "ui_mp/bw_challenges.txt"
TABLE = "mp/bw_barracks.csv"
DETAIL = "bw_weapon_challenges"
GUN = 'localvarstring("bwDrill")'
HOST = 'localvarstring("bwDrillHost")'
TITLE = 'localvarstring("bwDrillName")'
STATS = "mp/statsTable.csv"
GOALS = "mp/allChallengesTable.csv"
PRESTIGE = menu.PRESTIGE
# Labels and task order follow the challenge cards in the installed IWD.
KINDS = ("m", "e", "reflex", "silencer", "acog", "fmj", "rof", "mastery", "v", "x")
STEMS = {"m": "ch_marksman_", "e": "ch_expert_", "v": "pr_marksman_", "x": "pr_expert_"}
VIEW = 'localvarstring("bwDrillView")'


def cell(column):
    return f'tablelookup("{TABLE}", 0, {GUN}, {column})'


def lookup(key, column):
    return f'tablelookup("{GOALS}", 0, {key}, {column})'


def stat(key, column):
    return f'tablelookup("{STATS}", 4, {key}, {column})'


def options(gun):
    if gun in rules.TIERS:
        return rules.MOUNTS[gun].split()
    if gun in special.ITEMS:
        return []
    return profiles.profile_options(profiles.PROFILES[gun])


def entry(gun, tasks):
    host = rules.TIERS.get(gun, menu.parent(gun))
    parts = options(gun)
    marks = [""] * 8
    captions = menu.catalog()[2]
    mask = 0
    for part in parts:
        bit = awards.PARTS.index("grip" if part == "gl" else part)
        mask |= 1 << bit
        task = menu.mount_task(gun, part)
        if task and task[0] == "marksman":
            marks[task[1] - 1] = captions[part]
    # Position absent tasks off the list. Native tier counts vary, even
    # between weapons of one family (notably the Stinger and Ranger).
    available = [re.sub(r"\d+$", "", task) for task in tasks]
    order = [k for k in KINDS if k in available]
    if "m" not in order or set(order) != set(available):
        raise ValueError(f"Unknown challenge in {gun}: {tasks}")
    slots = [order.index(k) if k in order else -1 for k in KINDS]
    unlocks = [f"{number}: {caption}" for number, caption in
               zip(("I", "II", "III", "IV", "V", "VI", "VII", "VIII"), marks) if caption]
    return [gun, host, mask, len(parts), *slots, *unlocks, *([""] * (8 - len(unlocks)))]


def picker(family, original, extras, names):
    # Preserve the native popup path and the order used in Create a Class.
    order = sorted(original + extras, key=rules.RANKS.__getitem__)
    window = 15
    keys = ["weaponChallenge_" + gun for gun in order]
    body = []
    for i, gun in enumerate(order):
        added = gun in extras
        view = preview.preview_key(gun) if added else gun
        label = f'"@" + tablelookup("{STATS}", 4, "{view}", 3)'
        move, position = preview.row_window(i, window) if len(keys) > window else ("", "")
        gate = f'{menu.RANK} + 1 >= {rules.RANKS[gun]}' if added else f'isitemunlocked("{gun}")'
        focus = (f'setLocalVarString ui_selected_ref "{gun}"; setLocalVarBool ui_popupAButton 1; '
                 f'setLocalVarString bwDrill "{gun}"; setLocalVarString bwDrillView "{view}"; '
                 f'setLocalVarString bwDrillName ( locstring( {label} ) ); ')
        if added:
            note = menu.variant_note(gun, names)
            focus += f'setLocalVarString bwDrillNote "{note}"; '
            action = f'open "{DETAIL}";'
            fresh = f'dvarint("bwn_{gun}") == {PRESTIGE} + 1'
        else:
            focus += f'setLocalVarString bwDrillNote ( locstring("@" + {stat(VIEW, 7)}) ); '
            tier = f'tablelookup("mp/challengeTable.csv", 6, "{gun}", 4)'
            action = menu.branch(f'{tier} != ""',
                                 f'setLocalVarString ui_challengeTierTable ( {tier} ); open "menu_challenge_details";')
            fresh = f'getplayerdata("weaponNew", "{gun}")'
        y = 4 + 20 * i
        body.append(ui.row(keys[i], y, label, action, focus, expr=True, width=336, align=4, inset=68,
                           disabled=f'!( {gate} )', bar="popup_button_selection_bar_short", show=move,
                           extra='group "mw2_popup_button" ' + position, leave="setLocalVarBool ui_popupAButton 0;"))
        for show, icon in ((f'!( {gate} )', 'specialty_locked'), (f'( {gate} ) && {fresh}', 'specialty_new')):
            condition = f'( {move} ) && {show}' if move else show
            body.append(ui.art(162, y, 40, 20, icon, show=condition, extra=position))
    body.extend([
        ui.words(-340, 3, 300, TITLE, anchor=3, font=9, expr=True),
        ui.art(-340, 22, 200, 80, stat(VIEW, 6), anchor=3, expr=True),
        ui.words(-340, 106, 250, 'localvarstring("bwDrillNote")', anchor=3, h=60, wrap=True,
                 expr=True, extra="textstyle 3"),
    ])
    controls = menu.list_controls(keys, body, "bwGunTop", window, 4)
    if not controls:
        scroll.compact_navigation(body)
        controls = 'execKeyInt 205 { execNow "bwNextRow"; } execKeyInt 206 { execNow "bwPrevRow"; }'
    opening = scroll.RESET + scroll.SHORT_RESET + 'setLocalVarInt bwGunTop 0; '
    return menu.stacked("popup_challenge_" + family, body, max(9, min(len(order), window)),
                        opening, f'setFocus "{keys[0]}";', controls)


def metric(kind):
    if kind == "m":
        return 'int(localvarint("bwLedger") / 1024)'
    if kind == "e":
        return 'localvarint("bwHeads")'
    if kind in awards.TASKS:
        return f'( int(localvarint("bwTasks") / {64 ** awards.TASKS.index(kind)}) & 63 )'
    if kind == "rof":
        return '( localvarint("bwExpert") & 31 )'
    if kind == "mastery":
        return 'localvarint("bwParts")'
    if kind == "v":
        return 'int(localvarint("bwVeteran") / 1024)'
    if kind == "x":
        return '( localvarint("bwVeteran") & 1023 )'
    raise ValueError(kind)


def counters():
    commands = [
        f'setLocalVarString bwDrillHost ( {cell(1)} );',
        f'setLocalVarInt bwLedger ( dvarint("bwd_" + {GUN}) );',
        f'setLocalVarInt bwTasks ( dvarint("bwq_" + {GUN}) );',
        f'setLocalVarInt bwExpert ( dvarint("bwj_" + {GUN}) );',
        f'setLocalVarInt bwVeteran ( dvarint("bwz_" + {GUN}) );',
        'setLocalVarInt bwHeads ( int(localvarint("bwExpert") / 32) );',
        f'setLocalVarInt bwCounted ( localvarint("bwLedger") & int({cell(2)}) );',
        'setLocalVarInt bwParts 0;',
    ]
    for i in range(len(awards.PARTS)):
        commands.append(menu.branch(f'( localvarint("bwCounted") & {1 << i} ) != 0',
                                    'setLocalVarInt bwParts ( localvarint("bwParts") + 1 );'))
    # Older snapshots lack the secondary headshot and prestige counters.
    # An uncapped camo count is still exact and can be shown until sync.
    commands.extend([
        f'setLocalVarBool bwSaved ( dvarstring("bwd_" + {GUN}) != "" && '
        f'dvarstring("bwd_prestige") != "" && dvarint("bwd_prestige") == {PRESTIGE} );',
        f'setLocalVarBool bwDetailed ( localvarbool("bwSaved") && dvarstring("bwj_prestige") != "" && '
        f'dvarint("bwj_prestige") == {PRESTIGE} && dvarstring("bwj_" + {GUN}) != "" );',
        f'setLocalVarBool bwPaintSaved ( dvarstring("bwc_" + {GUN}) != "" && '
        f'dvarint("bwc_prestige") == {PRESTIGE} && dvarint("bwc_" + {GUN}) < 250 );',
        menu.branch('!localvarbool("bwDetailed") && localvarbool("bwPaintSaved")',
                    f'setLocalVarInt bwHeads ( dvarint("bwc_" + {GUN}) );'),
    ])
    return "\n".join(commands)


def known(kind):
    if kind == "e":
        return '( localvarbool("bwDetailed") || localvarbool("bwPaintSaved") )'
    return 'localvarbool("bwDetailed")' if kind in ("v", "x", "rof") else 'localvarbool("bwSaved")'


def task_row(kind, i):
    slot = f'int({cell(4 + i)})'
    visible = slot + ' >= 0'
    if kind in ("v", "x"):
        visible += f' && {PRESTIGE} > 0'
    count = metric(kind)
    stage = f'localvarint("bwTier{i}")'
    need = f'localvarint("bwNeed{i}")'
    target = f'"{STEMS[kind]}" + {HOST}' if kind in STEMS else f'"ch_" + {HOST} + "_{kind}"'
    tier = f'setLocalVarInt bwTier{i} 1; '
    if kind in STEMS:
        for index in range(2, 9 if kind in ("m", "e") else 5):
            prev = lookup(target, 6 + 2 * (index - 2))
            nxt = lookup(target, 6 + 2 * (index - 1))
            tier += menu.branch(f'{known(kind)} && {count} >= int({prev}) && int({nxt}) > 0',
                                f'setLocalVarInt bwTier{i} {index};') + "\n"
    column = f'4 + 2 * {stage}'
    goal = cell(3) if kind == "mastery" else lookup(target, column)
    tier += f'setLocalVarInt bwNeed{i} ( int({goal}) );'
    ref = f'"bwgun_" + {GUN} + "_{kind}"'
    if kind in STEMS:
        ref += ' + string(' + stage + ')'
    label = f'{TITLE} + locstring("@" + tablelookup("{awards.TABLE}", 0, {ref}, 1))'
    y = f'exp rect y ( 28 + 18 * {slot} )'
    focus = (f'setLocalVarString bwDrillTask "{kind}"; setLocalVarString bwDrillTitle ( {label} ); '
             f'setLocalVarInt bwDrillGoal ( {need} ); setLocalVarInt bwDrillCount ( {count} ); '
             f'setLocalVarBool bwDrillSynced ( {known(kind)} ); '
             f'setLocalVarInt bwDrillXP ( int({lookup(target, "5 + 2 * " + stage)}) ); ')
    key = "bw_ch_" + kind
    row = ui.row(key, 28, label, "", focus, width=304, height=18, inset=-44, expr=True, show=visible, extra=y)
    width = f'40 * min(1, float({count}) / max(1, {need}))'
    bar_y = f'exp rect y ( 33 + 18 * {slot} )'
    bar = [
        ui.art(262, 33, 40, 10, "white", show=visible, tint="0 0 0 .65", extra=bar_y),
        ui.art(262, 33, 40, 10, "white", show=f'{visible} && {known(kind)} && {count} > 0 && {need} > 0',
               tint="1 .85 .26 1", extra=bar_y + f' exp rect w ( {width} )'),
    ]
    return menu.branch(visible, tier), [row, *bar]


def details():
    body = [
        ui.art(0, 27, 640, 380, "white", anchor=4, tint=".8 .8 .8 .18"),
        ui.art(0, 26, 640, 2, "white", anchor=4, tint="1 1 1 .2"),
        ui.words(0, 0, 216, "@MPUI_CHALLENGES_CAPS", font=9, align=6, scale=".5", h=28),
        ui.words(0, 0, 302, TITLE, anchor=2, font=9, expr=True, scale=".5", h=28),
    ]
    commands = [counters()]
    for i, kind in enumerate(KINDS):
        opening, items = task_row(kind, i)
        commands.append(opening)
        body += items
    task, goal = 'localvarstring("bwDrillTask")', 'localvarint("bwDrillGoal")'
    have, synced = 'localvarint("bwDrillCount")', 'localvarbool("bwDrillSynced")'
    body += [
        ui.art(-10, 28, 640, 17, "white", anchor=2, tint="0 0 0 1"),
        ui.words(0, 28, 310, 'localvarstring("bwDrillTitle")', anchor=2, expr=True, h=18),
        ui.words(0, 108, 310, f'"Progress: " + string(int(min({have}, {goal}))) + "/" + string({goal})',
                 anchor=2, expr=True, show=synced),
        ui.words(0, 108, 312, "Join a match to update progress.", anchor=2, color=ui.DIM, show="!" + synced),
        ui.words(0, 168, 310, '"Reward XP: " + string(localvarint("bwDrillXP"))', anchor=2, expr=True),
        ui.words(0, 134, 312, "COMPLETE", anchor=2, font=9, color=ui.GOLD, show=f'{synced} && {have} >= {goal} && {goal} > 0'),
    ]
    for y in (106, 166, 226):
        body.append(ui.art(0, y, 300, 1, "white", anchor=2, tint="1 1 1 .15"))
    criteria = {
        "m": " kills with this weapon.", "v": " kills with this weapon.",
        "e": " headshots with this weapon.", "x": " headshots with this weapon.",
        "fmj": " bullet penetration kills with FMJ.", "reflex": " aimed kills with the Red Dot Sight.",
        "acog": " aimed kills with the ACOG Scope.", "silencer": " kills with a Silencer.",
        "rof": " kills with Rapid Fire.",
    }
    for kind, suffix in criteria.items():
        show = f'{task} == "{kind}"'
        if kind in ("m", "v"):
            show += f' && {HOST} != "stinger"'
        body.append(ui.words(0, 48, 302, f'"Get " + string({goal}) + "{suffix}"', anchor=2, expr=True,
                             show=show, wrap=True, h=60))
    body += [
        ui.words(0, 48, 302, f'"Shoot down " + string({goal}) + " aircraft."', anchor=2,
                 expr=True, show=f'{HOST} == "stinger"', wrap=True, h=60),
        ui.words(0, 48, 302, "@CHALLENGE_GET_ALL_ATTACHMENTS", anchor=2,
                 show=f'{task} == "mastery"', wrap=True, h=60),
    ]
    section = f'{task} == "m" && int({cell(3)}) > 0'
    body.append(ui.words(0, 226, 302, "UNLOCKS ATTACHMENTS", anchor=2, font=9, scale=".32", color=ui.DIM, show=section))
    for i in range(8):
        part = cell(14 + i)
        body.append(ui.words(0, 242 + 15 * i, 295, part, anchor=2, expr=True,
                             show=f'{section} && {part} != ""'))
    scroll.compact_navigation(body)
    return '\n'.join([
        '#include "ui/menudef.h"', '#include "ui_mp/main.inc"', '#include "ui_mp/barracks.inc"',
        f'#define MENU_NAME "{DETAIL}"', '#define MENU_MUSIC "music_mainmenu_mp"',
        '#undef TEXTSIZE_TITLE', '#define TEXTSIZE_TITLE FONTSCALE_BIG',
        '{ menuDef { name MENU_NAME fullscreen 1 rect 0 0 640 480 forecolor 1 1 1 1 focuscolor 1 1 1 1',
        'soundLoop MENU_MUSIC fadeCycle 1 fadeClamp 1 fadeAmount .1',
        'onOpen { ' + scroll.SHORT_RESET, *commands, 'setFocus "bw_ch_m"; }',
        'onEsc { close "self"; } execKeyInt 205 { execNow "bwNextRow"; } execKeyInt 206 { execNow "bwPrevRow"; }',
        '#define BACKGROUND_IW4', '#define HIDE_MOD', '#include "ui_mp/bg.inc"',
        *body, 'ITEM_BUTTON_BACK(close self;)', '} }', '',
    ])


def files(names, table):
    groups = {k: (base.split(), list(extra.split())) for k, (base, extra) in menu.CATEGORIES.items() if extra}
    groups["launcher_secondary"] = (special.NATIVE.split(), list(rules.SIDES))
    roster = [k for _, batch in groups.values() for k in batch]
    if sorted(roster) != sorted([*profiles.PROFILES, *rules.SIDES]):
        raise ValueError("Check challenge roster")
    tasks = {k: [] for k in roster}
    for row in csv.reader(io.StringIO(table.decode("ascii"))):
        if not row or not row[0].startswith("bwgun_"):
            continue
        _, gun, task = row[0].split("_")
        if gun in tasks:
            tasks[gun].append(task)
    metadata = rules.encoded(entry(gun, tasks[gun]) for gun in roster)
    text = ''.join(picker(family, base, extra, names) for family, (base, extra) in groups.items())
    return {PAGE: (menu.HEADER + text + details()).encode('ascii'), TABLE: metadata}
