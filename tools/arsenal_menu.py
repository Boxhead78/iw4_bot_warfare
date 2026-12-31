"""Build the native IW4 class editor and a bounded menu-response protocol.

The game supplies stock menu files and button macros. The installer adapts
class badges in the local archive only. Keep choices symbolic so that
adding or reordering a weapon never changes an existing preset.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

import arsenal_profiles
import arsenal_secondaries as special
import arsenal_finishes
import arsenal_preview
import arsenal_scroll
import arsenal_style as mw
import match_menu
import career
import strike_assets
import weapon_awards

ROOT = Path(__file__).resolve().parents[1]
# Optional, scoped release policy. The complete lab remains the default.
CLASSIC = None
FRONT = "ui_mp/bw_loadouts.txt"
MATCH = "ui_mp/bw_ingame.txt"
SYNC = "ui_mp/scriptmenus/bw_sync.menu"
PACKET = "ui_mp/scriptmenus/bw_packet.menu"
LIVE = "ui_mp/scriptmenus/bw_live.menu"
HEADER = "// Bot Warfare | class editor v1\n"
CLASS_FIELDS = "pabscdv"
ORDER = CLASS_FIELDS + "xyz"
PAID = ("counter sentry precision harrier heli emergency pave bomber chopper ac130 emp nuke "
        "ims strafe overwatch reaper assaultdrone jugger osprey trap recon advanced remote escort reconarmor "
        "rcxd hunter napalm hellstorm valkyrie guardian mortar deathmachine "
        "dragonfire warmachine stealthhelo dogs gunship swarm moab").split()
STOCK = {
    "counter": "counter_uav", "sentry": "airdrop_sentry_minigun", "precision": "precision_airstrike",
    "harrier": "harrier_airstrike", "heli": "helicopter", "emergency": "airdrop_mega",
    "pave": "helicopter_flares", "bomber": "stealth_airstrike", "chopper": "helicopter_minigun",
    "ac130": "ac130", "emp": "emp", "nuke": "nuke",
}
PRESTIGE = 'getplayerdata("prestige")'
CLASSES = (0, 0, 0, 0, 0, 1, 3, 5, 7, 9, 10, 10, 10, 10, 10)
TITLES = {"mw1": "Modern Warfare", "bo1": "Black Ops", "bo2": "Black Ops II", "mw3": "Modern Warfare 3"}
# Reuse installed CAC actions for every native weapon. Only add the
# profiles missing from IW4x, inline, sorted with the native unlocks.
CATEGORIES = {
    "assault_primary": ("m4 famas scar tavor fal m16 masada fn2000 ak47 ak47classic",
                        "famasauto m4commando m4classic m16classic scar30 scar556 falauto tavorcqb augrifle acr68 g3 m14classic m14ebr mp44 g36c g11 an94 m8a1 smr cm901 galil type95 fad swat556 type25 enfield m27"),
    "smg_primary": ("mp5k ump45 kriss p90 uzi ak74u peacekeeper", "mp5compact vectorfast fulluzi skorpion chicom pdw57 evo pp90m1 spectre kiparis mpl msmc pm63 mac11 pm9 mp7"),
    "lmg_primary": ("sa80 rpd mg4 aug m240", "m60e4 m249saw hamr stoner63 lsat mk46 pkp m60 mg36 qbb mk48 rpk hk21"),
    "shotgun_secondary": ("spas12 aa12 striker ranger m1014 model1887", "w1200 r870 stakeout m1216 ksg hs10 olympia s12 ksg12 usas12"),
    "sniper_primary": ("cheytac barrett wa2000 m21 m40a3 dragunov", "m21classic r700 l96a1 l118a xpr50 dsr50 rsass msr svuas as50 ballista psg1"),
    "machinepistols_secondary": ("pp2000 glock beretta393 tmp", "mp932 fmg9 kap40 b23r"),
    "handgun_secondary": ("usp coltanaconda beretta deserteagle deserteaglegold", "service executioner mp412 python tac45 fiveseven p99 cz75 makarov asp"),
}
SECONDARY = set("asp makarov cz75 p99 fiveseven tac45 python mp412 executioner b23r kap40 fmg9 "
                "glock tmp mp932 service beretta393 beretta usp deserteagle coltanaconda deserteaglegold rpg stinger javelin "
                "model1887 striker aa12 m1014 spas12 w1200 stakeout r870 ".split() +
                "olympia hs10 s12 ksg12 usas12 ksg m1216".split())
BADGES = {
    "uav": "uav radar", "carepackage": "airdrop", "predator_missile": "predator",
    "airdrop_sentry_minigun": "sentry", "precision_airstrike": "precision", "helicopter_support": "heli",
    "ac130": "ac130", "helicopter_flares": "pave", "counter_uav": "counter", "stealth_bomber": "bomber",
    "emp": "emp", "cobra_gunner": "chopper", "airdrop_emergency": "emergency",
    "nuke": "nuke", "harrier_strike": "harrier",
}
SLOT = 'localvarint("bwSlot")'
PLAYER = 'getplayerdata("customClasses", ' + SLOT
PERK = PLAYER + ', "perks", 1)'
RANK = 'levelforexperience(getplayerdata("experience"))'
MATCHED = ('dvarint("bwa_connected") && dvarstring("fs_game") == "mods/mp_bots"'
           ' && ( dvarbool("cl_ingame") || dvarbool("sv_running") )')
KEYS = {f: f'dvarstring("bwe_{f}")' for f in ORDER}


@dataclass(frozen=True)
class Reward:
    kind: str
    cost: int
    name: str
    description: str
    art: str
    unlock: int


PERK_DESCRIPTIONS = {
    "fastreload": "Reload weapons faster.", "coldblooded": "Avoid detection by enemy support.",
    "bulletaccuracy": "Improve accuracy from the hip.", "marathon": "Sprint without tiring.",
    "lightweight": "Move faster.", "scavenger": "Resupply from fallen players.",
    "detectexplosive": "Spot enemy explosives.", "heartbreaker": "Stay off heartbeat sensors.",
    "bulletdamage": "Increase bullet damage.", "extendedmelee": "Increase melee range.",
    "paint": "Explosive hits mark the last known enemy position for your team.",
    "marksman": "Identify distant enemies while aiming down sights.",
}


def catalog(*, secondaries=()):
    """Use exactly the offer, labels and progression offered by server scripts."""
    arsenal = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
    profiles = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text(encoding="ascii")
    lists = dict(re.findall(r'case "(\w+)": return strtok\( "([^"]+)", "," \);', arsenal))
    guns = {}
    for key in TITLES:
        guns[key] = lists[key].split(",")
    labels = dict(re.findall(r'case "(\w+)": return "([^"]+)";', arsenal.split("\ngunName( gun )")[1].split("\nattachmentName(")[0]))
    attachments = dict(re.findall(r'case "(\w+)": return "([^"]+)";', arsenal.split("\nattachmentName( att )")[1].split("\nicon(")[0]))
    levels = special.profile_ranks(profiles)
    strikes = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
    schedule = strikes.split("\npackageLevel( id )")[1].split("\nunlocked( id )")[0]
    required = {k: int(v) for k, v in re.findall(r'case "(\w+)": return (\d+);', schedule)}
    sources = strikes + "\n" + "\n".join((ROOT / f"maps/mp/bots/_bw_{n}.gsc").read_text(encoding="ascii")
                                         for n in ("air", "field", "intel", "remote", "operations", "hounds", "ordnance"))
    icons = {k: "specialty_" + asset for asset, names in BADGES.items() for k in names.split()}
    icons.update({k: name for k, name in strike_assets.ICONS.items() if k in required})
    choices = {}
    for k, kind, cost, name, desc in re.findall(r'register\( "(\w+)", "(\w+)", (\d+), "([^"]+)", "([^"]+)"', sources):
        choices[k] = Reward(kind, int(cost), name, desc, '"' + icons[k] + '"', required[k])
    for k, name in re.findall(r'perk\( "(\w+)", "([^"]+)" \);', strikes):
        badge = f'"{icons[k]}"' if k in icons else f'tablelookup("mp/perkTable.csv", 1, "specialty_{k}", 3)'
        choices[k] = Reward("specialist", 0, name, PERK_DESCRIPTIONS[k], badge, required[k])
    defaults = {k: s.split(",") for k, s in zip(("assault", "support", "specialist"),
                 re.findall(r'return strtok\( "([a-z0-9_,]+)", "," \);', strikes)[:3])}
    if set(levels) != set(arsenal_profiles.PROFILES) or set(labels) != {k for group in guns.values() for k in group}:
        raise ValueError("Arsenal profile or label mismatch")
    if not SECONDARY <= set(labels) or set(icons) - set(choices) or set(choices) != set(required):
        raise ValueError("Class slot or reward mismatch")
    special.register(guns, labels, levels, secondaries)
    return guns, labels, attachments, levels, choices, defaults


def starter_lists():
    strikes = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
    starter = strikes.split("\nstarterList( kind )")[1].split("\nsuggested( kind )")[0]
    return {k: s.split(",") for k, s in zip(("assault", "support", "specialist"),
            re.findall(r'return strtok\( "([a-z0-9_,]+)", "," \);', starter))}


def is_secondary(gun):
    return gun in SECONDARY or gun in special.SECONDARY


def parent(gun):
    if gun in special.ITEMS:
        return special.ITEMS[gun].platform
    return arsenal_profiles.PROFILES[gun].platform if gun in arsenal_profiles.PROFILES else gun


def art(gun):
    if gun in special.ITEMS:
        return f'"card_bw_{gun}"'
    info = arsenal_profiles.PROFILES.get(gun)
    if info and info.view.startswith("bw_"):
        return f'"card_{info.view}"'
    return f'tablelookup("mp/statstable.csv", 4, "{parent(gun)}", 6)'


def visible(test):
    return f"visible when ( {test} )" if test else "visible 1"


def saved(f, slot=SLOT):
    return f'dvarstring("bwa_{f}" + string({slot}))'


def put(f, value):
    return f'setDvar "bwe_{f}" "{value}"; '


def copy_field(dest, source):
    return f'execNow "setfromdvar {dest} {source}"; '


def branch(condition, contents, otherwise=""):
    tail = (" else { " + otherwise + " }") if otherwise else ""
    return f"if ( {condition} ) {{ {contents} }}{tail} "


def blocked(field, slot=SLOT):
    """The native perk can change between a lobby edit and a server pull."""
    perk = PERK.replace(SLOT, slot)
    if field in ("s", "c"):
        return f'{perk} == "specialty_onemanarmy"'
    if field in ("b", "d"):
        condition = f'{perk} != "specialty_bling"'
        if field == "d":
            condition += ' || !isitemunlocked("specialty_secondarybling")'
        return condition
    return ""


def stage(save):
    """Stage only the weapon and camouflage fields of the explicitly selected custom class."""
    # Normalize only the editor's scratch values. Cancel keeps both the
    # pending lobby draft and the last accepted snapshot intact.
    normalize = "".join(branch(blocked(f), put(f, "none")) for f in "bscd")
    result = normalize if save else ""
    if not save:
        result += "".join(put(f, "none") for f in CLASS_FIELDS)
    for n in range(len(CLASSES)):
        commands = ""
        for f in CLASS_FIELDS:
            name = f"bwa_{f}{n}"
            if save:
                commands += copy_field(name, "bwe_" + f)
            else:
                commands += copy_field("bwe_" + f, name)
        if save:
            commands += f'setDvar "bwa_dirty{n}" 1; '
        condition = f"{SLOT} == {n}"
        if not save:
            condition += f' && dvarstring("bwa_p{n}") != ""'
        result += branch(condition, commands)
        if not save:
            stored = f'{SLOT} == {n} && !dvarint("bwa_dirty{n}") && dvarstring("bwh_p{n}") != ""'
            result += branch(stored, "".join(copy_field("bwe_" + f, f"bwh_{f}{n}") for f in CLASS_FIELDS))
    return result if save else result + normalize


def open_editor(n):
    return f'setLocalVarInt bwSlot ( {n} ); open "bw_editor";'


def preview(f, keys, fallback=False):
    """Read the currently highlighted class without changing the open editor.

    Pending pre-join selections take precedence. After acknowledgement the
    server's accepted selection also reflects changes from the quick menu.
    """
    dirty = f'dvarint("bwa_dirty" + string({SLOT}))'
    source = f'dvarstring("bwh_p" + string({SLOT}))'
    cached = f'dvarstring("bwh_{f}" + string({SLOT}))'
    use_server = f'( !{dirty} && {source} != "" )'
    if fallback:
        keys = [*keys, ""]
    test = (f"( ( {use_server} && {member(cached, keys)} ) || "
            f"( !{use_server} && {member(saved(f), keys)} ) )")
    return f"!( {blocked(f)} ) && {test}" if f == "s" else test


def card_rows(field, labels, editing, slot=SLOT):
    """Share a pair of table lookups across short, slot-specific groups.

    The native stat table already has preview-only rows for additions.
    Never write the focused class into the editor to obtain its picture.
    Short groups protect IW4's expression and item limits independently.
    """
    secondary = field == "s"
    allowed = [key for key in labels if is_secondary(key) == secondary]
    additions = [key for key in allowed if key in arsenal_profiles.PROFILES or key in special.ITEMS]
    native = [key for key in allowed if key not in additions]

    def guarded(test):
        if secondary:
            return f'!( {blocked(field, slot)} ) && ( {test} )'
        return test

    for key in native:
        check = guarded(member(KEYS[field], [key])) if editing else preview(field, [key]).replace(SLOT, slot)
        yield check, art(key), labels[key], False

    sources = [(KEYS[field], "1")]
    if not editing:
        dirty = f'dvarint("bwa_dirty" + string({slot}))'
        ready = f'dvarstring("bwh_p" + string({slot}))'
        valid = f'( !{dirty} && {ready} != "" )'
        sources = [(f'dvarstring("bwh_{field}" + string({slot}))', valid), (saved(field, slot), "!" + valid)]
    for value, active in sources:
        picture = f'tablelookup("mp/statstable.csv", 4, "bw_view_" + {value}, 6)'
        label = f'"@" + tablelookup("mp/statstable.csv", 4, "bw_view_" + {value}, 3)'
        for start in range(0, len(additions), 8):
            test = member(value, additions[start:start+8])
            yield guarded(f"{active} && {test}"), picture, label, True


def loadout_preview(labels, choices, editing):
    """Use one class preview for staged edits, server snapshots and pending slots."""
    body = [mw.words(-250, 6, 236, arsenal_preview.class_name(SLOT), anchor=3, font=9, expr=True)]

    def selected(f, keys, fallback=False):
        if not editing:
            return preview(f, keys, fallback)
        condition = member(KEYS[f], keys)
        return f'!( {blocked(f)} ) && {condition}' if f == "s" else condition

    for n, f in enumerate("ps"):
        x = -254 + 126*n
        base = PLAYER + f', "weaponSetups", {n}, "weapon")'
        fallback = selected(f, ["none"], True)
        body += [
            mw.art(x, 32, 122, 85, "gradient_inset_rect", anchor=3, tint="0 0 0 .66"),
            mw.art(x+2, 33, 118, 59, f'tablelookup("mp/statstable.csv", 4, {base}, 6)',
                   anchor=3, show=fallback, expr=True),
            mw.words(x, 93, 122, f'"@" + tablelookup("mp/statstable.csv", 4, {base}, 3)',
                     anchor=3, align=5, show=fallback, expr=True, scale=".33"),
        ]
        if n:
            body.append(mw.words(x, 66, 122, "One Man Army", anchor=3, align=5, show=blocked(f)))
        for check, image, caption, dynamic in card_rows(f, labels, editing):
            body += [mw.art(x+2, 33, 118, 59, image, anchor=3, expr=True, show=check),
                     mw.words(x, 93, 122, caption, anchor=3, align=5, scale=".33", show=check, expr=dynamic)]
    return body


def above_weapons(*menus, labels=()):
    # A non-visible menu drops out of menuIsOpen. Exclude every descendant
    # so the class list cannot bleed through an attachment or weapon picker.
    fits = sorted(set(map(category_fit, arsenal_profiles.PROFILES)))
    lists = ["bw_list_" + key for key in MATCH_FAMILIES]
    lists.extend("bw_list_" + k for k in special.category_list({}, labels))
    return " && ".join(f'!menuisopen("{name}")' for name in (
        *menus, "bw_primary", "bw_secondary", *lists, "bw_paint", *fits))


def class_picker(labels, choices):
    body = mw.section("@MENU_YOUR_CLASSES_CAPS", 0)
    for n, prestige in enumerate(CLASSES):
        body.append(mw.row(f"bw_class_{n}", 24 + n*20, arsenal_preview.class_name(n),
                           open_editor(n), f'setLocalVarInt bwSlot {n};', width=336, inset=-60,
                           show=f'getplayerdata("prestige") >= {prestige}', expr=True))
    pending = f'dvarint("bwa_dirty" + string({SLOT}))'
    body += loadout_preview(labels, choices, False)
    body += [
        mw.words(-254, 152, 248, "Choose a class to edit its weapons.", anchor=3, wrap=True,
                 h=44, color=mw.DIM, show="!" + pending),
        mw.words(-254, 152, 248, "Join the server to save this class.", anchor=3, wrap=True,
                 h=44, color=mw.GOLD, show=pending + f" && !( {MATCHED} ) && !( {match_menu.EDITING} )"),
        mw.words(-254, 152, 248, match_menu.NEXT, anchor=3, expr=True, wrap=True,
                 h=44, color=mw.GOLD, show=pending + " && " + match_menu.EDITING),
        mw.words(-254, 152, 248, "Awaiting confirmation.", anchor=3, wrap=True, h=44, color=mw.DIM,
                 show=pending + f" && ( {MATCHED} )"),
        mw.back(324),
    ]
    return mw.panel("bw_class_editor", body, 17, arsenal_preview.class_defaults(), top=36,
                    focus='setFocus "bw_class_0";',
                    hidden=above_weapons("bw_editor", labels=labels), wallpaper=True, closing=match_menu.LEAVE)


def member(expr, names):
    return "( " + " || ".join(f'{expr} == "{k}"' for k in names) + " )"


def original_support():
    """Match the server's one-way import of an old equipped MW2 trio."""
    source = [f'getplayerdata("killstreaks", {i})' for i in range(3)]
    groups = [member(p, ["counter_uav", "stealth_airstrike", "emp", "airdrop_mega"]) for p in source]
    no_nuke = " && ".join(f'{p} != "nuke"' for p in source)
    return "( " + no_nuke + " && ( " + " + ".join(groups) + " ) >= 2 )"


def inherited(choices):
    # Never write the original killstreaks array. Track used costs while
    # importing to resolve collisions such as Harrier and Attack Helicopter.
    native = {"uav": "uav", "airdrop": "airdrop", "predator": "predator_missile", "radar": "uav", **STOCK}

    if CLASSIC:
        native.pop("radar")

    def assign(key):
        cost = choices[key].cost
        action = ""
        for f in reversed("xyz"):
            action = branch(KEYS[f] + ' == "none"', put(f, key), action)
        return branch(f'!localvarbool("bwUsed{cost}")', f'setLocalVarBool bwUsed{cost} 1; ' + action)

    def convert(kind):
        actions = ""
        options = [(k, tag) for k, tag in native.items() if choices[k].kind == kind]
        for i in range(3):
            for k, tag in options:
                check = f'getplayerdata("killstreaks", {i}) == "{tag}" && getplayerdata("killstreakUnlocked", "{tag}")'
                actions += branch(check, assign(k))
        for k in starter_lists()[kind]:
            actions += assign(k)
        return actions

    costs = sorted({choices[k].cost for k in native.keys() | (set() if CLASSIC else set(starter_lists()["support"]))})
    reset = "".join(f'setLocalVarBool bwUsed{cost} 0; ' for cost in costs)
    reset += "".join(put(f, "none") for f in "xyz")
    empty = KEYS["x"] + ' == "none" || ' + KEYS["x"] + ' == ""'
    if CLASSIC:
        # A draft can predate the change of price or contain a retired ID.
        # Keep each IW4x expression short, including the first load from
        # a legacy preview that has not yet been confirmed by the server.
        validate = ""
        for f in "xyz":
            validate += f'setLocalVarInt bwPrice_{f} 0; '
            for key, reward in choices.items():
                validate += branch(f'{KEYS[f]} == "{key}"', f'setLocalVarInt bwPrice_{f} {reward.cost}; ')
        prices = [f'localvarint("bwPrice_{f}")' for f in "xyz"]
        checks = [f"{price} == 0" for price in prices]
        checks.extend(f"{a} == {b}" for a, b in ((prices[0], prices[1]), (prices[0], prices[2]), (prices[1], prices[2])))
        return child("bw_inherit", validate + branch(" || ".join(checks), reset + convert("assault")))
    return child("bw_inherit", branch(empty, reset + branch(original_support(), convert("support"), convert("assault"))))


def preview_badges(choices):
    actions = ""
    for key, choice in choices.items():
        actions += branch(f'{KEYS["x"]} == "{key}"', f'setLocalVarString bwCardKind "{choice.kind.title()}"; ')
    for i, f in enumerate("xyz"):
        for key, choice in choices.items():
            badge = f'setLocalVarString bwIcon_{f} ( {choice.art} ); '
            badge += f'setLocalVarInt bwPrice_{f} {choice.cost or (i+1)*2}; '
            actions += branch(f'{KEYS[f]} == "{key}"', badge)
    return actions


def package_draft():
    return f'dvarint("bwg_dirty") && dvarint("bwg_tier") == {PRESTIGE}'


def purchased_slots(fields):
    """Use only the current menu balance, including this session's explicit confirmations."""
    return " && ".join(f'localvarbool("bwOwn_" + {field})' for field in fields)


def ready_package():
    return purchased_slots(f'dvarstring("bwg_{key}")' for key in "xyz")


def package_actions():
    """Never use the class staging area or its selected slot for a package."""
    load = "".join(put(f, "none") for f in "xyz")
    for group, test in (
        ("bwh", f'dvarint("bwh_tier") == {PRESTIGE} && dvarstring("bwh_x") != ""'),
        ("bwg", package_draft()),
    ):
        load += branch(test, "".join(copy_field("bwe_" + f, group + "_" + f) for f in "xyz"))
    load += 'open "bw_inherit"; open "bw_badges"; open "bw_balance"; ' + card_icons()
    save = "".join(copy_field("bwg_" + f, "bwe_" + f) for f in "xyz")
    for tier in range(11):
        save += branch(f'{PRESTIGE} == {tier}', f'setDvar "bwg_tier" {tier}; ')
    save += 'setDvar "bwg_dirty" 1; open "bw_badges"; ' + card_icons()
    save += branch(MATCHED, put("global", 1) + 'open "bw_sync";')
    return child("bw_read_package", load) + child("bw_store_package", save)


def package_picker(choices):
    body = [
        mw.art(0, 0, 640, 184, "white", anchor=4, tint=".15 .15 .15 .43"),
        mw.words(0, -31, 365, "KILLSTREAK REWARDS", font=9, scale=".45", h=27),
        mw.words(-308, -31, 305, 'string(' + POINTS + ') + " unlock points"', anchor=3,
                 expr=True, color=mw.GOLD, align=6),
        mw.art(-319, 0, 400, 184, "white", anchor=3, tint=".185 .185 .185 .97"),
        mw.art(-319, 0, -140, 184, "gradient_fadein", anchor=3, tint=".18 .18 .18 .95"),
        mw.words(-303, 9, 285, 'localvarstring("bwCardKind")', anchor=3, font=9,
                 scale=".46", expr=True, color=mw.GOLD, align=5),
    ]
    body += mw.section("STRIKE PACKAGE", 0)
    for i, kind in enumerate(("assault", "support", "specialist")):
        selected = member(KEYS["x"], [k for k, v in choices.items() if v.kind == kind])
        y = 24 + i*20
        body.append(mw.row("bw_set_" + kind, y, kind.title(), f'open "bw_{kind}";', width=336, inset=-60))
        body.append(mw.art(4, y, 18, 18, "ks_button_check_fg", show=selected))
    for i, f in enumerate("xyz"):
        x = -282 + 84*i
        body += [
            mw.art(x, 41, 74, 74, "gradient_inset_rect", anchor=3, tint="0 0 0 .89"),
            mw.art(x+13, 46, 48, 48, f'localvarstring("bwIcon_{f}")', anchor=3, expr=True),
            mw.words(x, 93, 74, f'string(localvarint("bwPrice_{f}")) + " Pts"', anchor=3,
                     align=5, expr=True, color=mw.DIM),
        ]
    pending = package_draft()
    ready = ready_package()
    body += [
        mw.words(-306, 130, 290, "All classes", anchor=3, align=5, color=mw.DIM, show=f"!( {pending} )"),
        mw.words(-306, 130, 290, "Applies on next spawn", anchor=3, align=5, color=mw.DIM,
                 show=f"{pending} && ( {ready} ) && ( {MATCHED} )"),
        mw.words(-306, 130, 290, "Join the server to save", anchor=3, align=5,
                 color=mw.GOLD, show=f"{pending} && ( {ready} ) && !( {MATCHED} ) && !( {match_menu.EDITING} )"),
        mw.words(-306, 130, 290, match_menu.NEXT, anchor=3, align=5, expr=True,
                 color=mw.GOLD, show=f"{pending} && ( {ready} ) && ( {match_menu.EDITING} )"),
        mw.words(-306, 130, 290, "Unlock selected rewards to apply", anchor=3, align=5,
                 color=mw.GOLD, show=f"{pending} && !( {ready} )"),
        mw.back(188),
    ]
    children = " && ".join(f'!menuisopen("bw_{page}")' for page in ("assault", "support", "specialist", "unlock"))
    return mw.panel("bw_loadouts", body, 9, 'open "bw_read_package";', top=116,
                    focus='setFocus "bw_set_assault";', hidden=children, bounds=False, wallpaper=True,
                    closing=match_menu.LEAVE)


def accept_class():
    """Publish a complete choice, leaving the active class alone."""
    return put("select", 0) + 'open "bw_write";'


def editor(labels, choices):
    body = mw.section("WEAPONS", 0)
    body += [
        mw.row("bw_primary", 24, "Primary Weapon", 'open "bw_primary";', width=336, inset=-60),
        mw.row("bw_secondary", 44, "Secondary Weapon", 'open "bw_secondary";', width=336, inset=-60,
               disabled=blocked("s")),
        mw.row("bw_original", 64, "Restore Class Weapons", "".join(put(f, "none") for f in "pabscdv") + accept_class(),
               width=336, inset=-60),
    ]
    body += loadout_preview(labels, choices, True)
    body += [
        mw.row("bw_equip", 102, "Select Class", put("select", 1) + 'open "bw_write"; close "self";',
               show=MATCHED, width=336, inset=-60),
        mw.back(144),
    ]
    return mw.panel("bw_editor", body, 8, arsenal_preview.class_defaults() + ' open "bw_stage";',
                    top=100, focus='setFocus "bw_primary";', hidden=above_weapons(labels=labels))


MATCH_FAMILIES = {
    "assault_primary": "@MENU_ASSAULT_RIFLES_CAPS",
    "smg_primary": "@MENU_SMGS_CAPS",
    "lmg_primary": "@MENU_LMGS_CAPS",
    "sniper_primary": "@MENU_SNIPER_RIFLES_CAPS",
    "machinepistols_secondary": "@MENU_MACHINE_PISTOLS_CAPS",
    "shotgun_secondary": "@MENU_SHOTGUNS_CAPS",
    "handgun_secondary": "@MENU_HANDGUNS_CAPS",
}


def match_families(field, levels=()):
    suffix = "_secondary" if field == "s" else "_primary"
    result = {key: title for key, title in MATCH_FAMILIES.items() if key.endswith(suffix)}
    if CLASSIC:
        result = {k: v for k, v in result.items() if CATEGORIES[k][1]}
    if field == "s" and special.SECONDARY.intersection(levels):
        result[special.MENU] = "@MENU_LAUNCHERS_CAPS"
    if field == "p" and special.PRIMARY.intersection(levels):
        result[special.SHIELD_MENU] = "@MENU_RIOT_SHIELD_CAPS"
    return result


def finish_slot(field, levels=()):
    """Only close the editing path when accepting a weapon, never on Back."""
    close = "".join(f'close "bw_list_{key}"; ' for key in match_families(field, levels))
    return accept_class() + close + ('close "bw_secondary";' if field == "s" else 'close "bw_primary";')


def variants(field, labels, levels):
    """Use the same weapon families as Create-a-Class when editing in play."""
    fields = "pabv" if field == "p" else "scd"
    name = "bw_primary" if field == "p" else "bw_secondary"
    restore = "".join(put(f, "none") for f in fields) + accept_class() + 'close "self";'
    row = dict(width=336, align=4, inset=68, bar="popup_button_selection_bar_short")
    body = [mw.row("bw_restore", 4, "Class Weapon", restore,
                   'setLocalVarString ui_selected_ref "none";', **row)]
    focus = 'setFocus "bw_restore"; '
    children = []
    families = special.category_list(CATEGORIES, labels)
    for i, (key, title) in enumerate(match_families(field, levels).items(), 1):
        keys = sorted(families[key][1].split(), key=levels.get)
        if not keys or any(is_secondary(k) != (field == "s") for k in keys):
            raise ValueError(f"Incorrect class slot for {key}")
        target = "bw_list_" + key
        # Show the selected weapon in its category on return. Other categories
        # use the first entry in rank order, including its locked state.
        keys = [choice for gun in keys for choice in special.choices(gun, labels)]
        preview_script = variant_focus(keys[0], labels, levels)
        for gun in keys[1:]:
            preview_script += branch(f'{KEYS[field]} == "{gun}"', variant_focus(gun, labels, levels))
        body.append(mw.row("bw_family_" + key, 4 + 20*i, title, f'open "{target}";', preview_script, **row))
        focus += branch(member(KEYS[field], keys), f'setFocus "bw_family_{key}";')
        children.append(match_list(target, field, [k for k in keys if k not in special.FORMS], labels, levels))
    body += variant_card(secondary=(special.MENU if field == "s" else special.SHIELD_MENU) in families)
    body += [
        mw.words(-52, 4, 192, "CLASS WEAPON", anchor=2, font=9, show='localvarstring("ui_selected_ref") == "none"'),
        mw.words(-52, 29, 192, "Keep this class's original weapon and attachments.", anchor=2, wrap=True,
                 color=mw.DIM, h=80, show='localvarstring("ui_selected_ref") == "none"'),
    ]
    lists = ["bw_list_" + k for k in match_families(field, levels)]
    fits = sorted({category_fit(k) for k in levels if k not in special.ITEMS and is_secondary(k) == (field == "s")})
    hidden = " && ".join(f'!menuisopen("{m}")' for m in [*lists, "bw_paint", *fits])
    return mw.panel(name, body, 9, top=92, focus=focus, hidden=hidden) + "".join(children)


def match_list(name, field, keys, labels, levels):
    """Each family has its own scroll range and saved focus."""
    targets, opening = weapon_scroll(keys, (), field, labels=labels)
    body = []
    focus = f'setFocus "bw_pick_{keys[0]}"; '
    for n, key in enumerate(keys):
        body += variant_row(key, n, labels, levels, False)
        focus += branch(selected_design(KEYS[field], key, labels), f'setFocus "bw_pick_{key}";')
    body += variant_card(secondary=bool(special.ITEMS.keys() & set(keys)))
    fits = ["bw_paint", *sorted({category_fit(k) for k in keys if k not in special.ITEMS})]
    bar = list_controls(targets, body, "bwGunTop", arsenal_preview.WINDOW, 4)
    return mw.panel(name, body, max(9, min(len(keys), arsenal_preview.WINDOW)), opening, top=92, focus=focus, extra=bar,
                    hidden=" && ".join(f'!menuisopen("{fit}")' for fit in fits))


def transfer(gun, mount1, mount2):
    # Keep both attachments tentative until the last step. All weapons
    # sharing a profile layout have the same primary/secondary type.
    if gun in arsenal_profiles.PROFILES and gun not in SECONDARY:
        first = copy_field("bwe_nextA", "bwe_first") if mount1 is None else put("nextA", mount1)
        return first + put("nextB", mount2) + 'open "bw_paint";'
    # A secondary has no camouflage page, so this is its last step.
    f, a, b = "scd" if gun in SECONDARY else "pab"
    apply = (copy_field("bwe_" + f, "bwe_gun") +
             (copy_field("bwe_" + a, "bwe_first") if mount1 is None else put(a, mount1)) +
             put(b, mount2))
    if f == "p":
        apply += put("v", "none")
    return apply + 'close "self"; ' + branch('dvarint("bwe_inline")', f'open "bw_commit_{f}";',
                                              finish_slot(f))


def transfers(labels):
    # The native editor re-reads both base weapons when it opens. Apply the
    # same preview as the class list only after that read has completed.
    out = child("bw_editor_preview", match_preview(labels, lobby=True))
    out += child("bw_stage", stage(False))
    out += child("bw_write", stage(True) + branch(MATCHED, 'open "bw_sync";'))
    for f, fields, slot in (("p", "pabv", "primary"), ("s", "scd", "secondary")):
        reset = "".join(put(k, "none") for k in fields)
        save = accept_class()
        out += child("bw_reset_" + f, reset + save)
        close = "".join(f'close "popup_cac_{key}"; ' for key in special.category_list(CATEGORIES, labels) if key.endswith(slot))
        close += f'close "popup_cac_weapon_{slot}"; '
        out += child("bw_commit_" + f, save + close + match_preview(labels, lobby=True))
    return out


def mount_groups():
    """Layouts reflect the mounted IW4x platforms. The server independently
    checks statstable, the combination matrix and progression on each kit."""
    rows = {
        "riotshield rpg stinger javelin peacekeeper m40a3 dragunov": "",
        "beretta usp": "fmj silencer akimbo tactical xmags",
        "deserteagle coltanaconda deserteaglegold": "fmj akimbo tactical",
        "glock tmp beretta393": "reflex silencer fmj akimbo eotech xmags",
        "mp5k uzi p90 kriss ump45": "rof reflex silencer acog fmj akimbo eotech thermal xmags",
        "ak47 m16 m4 masada famas fal scar tavor": "gl reflex silencer acog fmj shotgun eotech heartbeat thermal xmags",
        "barrett wa2000 m21": "silencer acog fmj heartbeat thermal xmags",
        "model1887": "akimbo fmj",
        "striker aa12 m1014 spas12": "reflex silencer grip fmj eotech xmags",
        "rpd sa80 aug": "grip reflex silencer acog fmj eotech heartbeat thermal xmags",
        "ak74u": "xmags acog",
        "ak47classic": "gl reflex silencer acog fmj xmags",
    }
    for kind, (names, options) in enumerate(rows.items()):
        group = [k for k in names.split() if not CLASSIC or k in CLASSIC.RANKS and k not in CLASSIC.TIERS]
        if group:
            yield f"bw_fit_{kind}", group, options.split()
    # Keep the existing IDs for the scoped rifle, assault rifles and MP9.
    layouts = {}
    for key in ("m14ebr", "famasauto", "mp932", *arsenal_profiles.PROFILES):
        if CLASSIC and key not in arsenal_profiles.PROFILES:
            continue
        info = arsenal_profiles.PROFILES[key]
        options = (tuple(CLASSIC.MOUNTS[key].split()) if CLASSIC and key in CLASSIC.TIERS
                   else arsenal_profiles.profile_options(info))
        # Identical options can have different challenge tiers on another platform.
        tasks = tuple(mount_task(key, option) for option in options)
        group = layouts.setdefault((key in SECONDARY, options, tasks, key if CLASSIC and key in CLASSIC.TIERS else ""), [])
        if key not in group:
            group.append(key)
    for i, ((_, options, _, _), keys) in enumerate(layouts.items()):
        yield f"bw_profile_fit_{i}", keys, list(options)


def gun_level(gun, levels):
    if parent(gun) == "riotshield":
        return str(levels.get(gun, 1))
    required = f'1 + int(tablelookup("mp/unlocktable.csv", 0, "{parent(gun)}", 2))'
    return f'int(max({levels[gun]}, {required}))' if gun in levels else "( " + required + " )"


MARKSMAN = (
    ("beretta usp", "fmj silencer akimbo tactical xmags"),
    ("deserteagle coltanaconda", "fmj akimbo tactical"),
    ("glock tmp beretta393", "reflex silencer fmj akimbo eotech xmags"),
    ("mp5k uzi p90 kriss ump45", "rof reflex silencer acog fmj"),
    ("ak47 m16 m4 masada famas fal scar tavor", "gl reflex silencer acog fmj"),
    ("barrett wa2000 m21 cheytac", "silencer acog fmj"),
    ("model1887 ranger", "akimbo fmj"),
    ("striker aa12 m1014 spas12", "reflex silencer grip fmj eotech xmags"),
    ("rpd sa80 aug m240", "grip reflex silencer acog fmj"),
)
TASKS = {
    "eotech": ("reflex", "Aimed Red Dot kills"),
    "heartbeat": ("silencer", "Silenced kills"),
    "thermal": ("acog", "Aimed ACOG kills"),
    "xmags": ("fmj", "Penetration kills with FMJ"),
    "akimbo": ("rof", "Rapid Fire kills"),
    "shotgun": ("gl", "Grenade Launcher kills"),
}
MOUNT_NOTES = {
    "reflex": "A clear close-range sight", "acog": "Magnified aiming", "eotech": "A holographic reticle",
    "thermal": "Highlights heat signatures", "silencer": "Suppresses muzzle noise",
    "xmags": "More rounds per magazine", "grip": "Reduces recoil", "fmj": "Better bullet penetration",
    "heartbeat": "Scans for nearby enemies", "rof": "Faster automatic fire",
    "gl": "Underbarrel grenade launcher", "shotgun": "Underbarrel shotgun",
    "akimbo": "Two weapons, hip fire only", "tactical": "Faster knife attacks",
}


def mount_task(gun, att):
    """Match the tier on the platform, including tier one without a suffix."""
    platform = CLASSIC.TIERS.get(gun, parent(gun)) if CLASSIC else parent(gun)
    for row, steps in MARKSMAN:
        if platform in row.split():
            order = steps.split()
            if att in order:
                return "marksman", order.index(att) + 1, "Kills with this weapon"
            if gun == "m14ebr" and att == "thermal":
                return "acog", 1, "Aimed kills with the standard scope"
            if att in TASKS:
                requirement, description = TASKS[att]
                return requirement, 1, description
            raise ValueError(f"No challenge for {gun} {att}")
    return None


def mount_unlocked(gun, att):
    stock = f'isitemunlocked(dvarstring("bwe_base") + " {att}")'
    if CLASSIC and gun in CLASSIC.TIERS and att not in CLASSIC.LEGACY.get(gun, ()):
        stock = '0'
    if gun not in arsenal_profiles.PROFILES:
        return stock
    bit = 1 << weapon_awards.PARTS.index("grip" if att == "gl" else att)
    # A legacy client preview has no ledger. The first server snapshot
    # captures only parts already available at the time of migration.
    return (f'( ( dvarstring("bwd_prestige") == "" && {stock} ) || '
            f'( dvarint("bwd_prestige") == {PRESTIGE} && '
            f'( dvarint("bwd_" + dvarstring("bwe_gun")) & {bit} ) != 0 ) )')


def mount_count(gun, challenge, trigger):
    if gun not in arsenal_profiles.PROFILES:
        return f'int(getplayerdata("challengeProgress", {challenge}))'
    if trigger == "marksman":
        value = 'int(dvarint("bwd_" + dvarstring("bwe_gun")) / 1024)'
    else:
        divisor = 1 << (6 * weapon_awards.TASKS.index(trigger))
        value = f'( int(dvarint("bwq_" + dvarstring("bwe_gun")) / {divisor}) & 63 )'
    return f'( ( dvarint("bwd_prestige") == {PRESTIGE} ) * {value} )'


def mount_focus(gun, att, caption, compatible):
    base = 'dvarstring("bwe_base")'
    if CLASSIC and gun in CLASSIC.TIERS:
        base = f'"{CLASSIC.TIERS[gun]}"'
    item = f'{base} + " {att}"'
    reset = ('setLocalVarInt bwFit 0; setLocalVarInt bwGoal 0; setLocalVarInt bwDone 0; '
             f'setLocalVarString bwMount ( "{caption}" ); setLocalVarString bwPart ( "{att}" ); '
             f'setLocalVarString bwEffect ( "{MOUNT_NOTES[att]}" ); ')
    active = branch(compatible, 'setLocalVarInt bwFit 1;', 'setLocalVarInt bwFit 2;')
    task = mount_task(gun, att)
    read = ""
    if task:
        trigger, tier, title = task
        challenge = f'"ch_marksman_" + {base}' if trigger == "marksman" else f'"ch_" + {base} + "_{trigger}"'
        suffix = f' + "_{tier}"' if tier > 1 else ""
        required = f'tablelookup("mp/unlocktable.csv", 0, {item}, 3)'
        limit = f'tablelookup("mp/allChallengesTable.csv", 0, {challenge}, {6 + (tier - 1) * 2})'
        read = branch(f'{required} == ( {challenge}{suffix} ) && int({limit}) > 0',
                      f'setLocalVarInt bwGoal ( int({limit}) ); '
                      f'setLocalVarInt bwDone ( {mount_count(gun, challenge, trigger)} ); '
                      f'setLocalVarString bwTask ( "{title}" );')
    return reset + branch(mount_unlocked(gun, att), active, read)


def mount_details():
    state = 'localvarint("bwFit")'
    target = 'localvarint("bwGoal")'
    count = 'localvarint("bwDone")'
    progress = f'{state} == 0 && {target} > 0'
    active = f'{state} < 3'
    return [
        mw.art(-100, 8, 64, 64, 'tablelookup("mp/attachmentTable.csv", 4, localvarstring("bwPart"), 6)',
               anchor=3, expr=True, show=active),
        mw.words(-130, 73, 128, 'localvarstring("bwMount")', anchor=3, align=5, expr=True, show=active),
        mw.words(-130, 96, 128, 'localvarstring("bwEffect")', anchor=3, wrap=True,
                 h=62, expr=True, show=active, color=mw.DIM),
        mw.words(-52, 127, 192, "Ready to equip", anchor=2, color=mw.DIM, show=f'{state} == 1'),
        mw.words(-52, 127, 192, "Incompatible attachments", anchor=2, show=f'{state} == 2', color=mw.GOLD),
        mw.words(-52, 127, 192, "Locked on this weapon", anchor=2,
                 show=f'{state} == 0 && {target} == 0', color=mw.DIM),
        mw.words(-52, 127, 192, 'localvarstring("bwTask")', anchor=2, show=progress, expr=True),
        mw.words(-52, 150, 87, f'string(int(min({count}, {target}))) + " / " + string({target})',
                 anchor=2, show=progress, expr=True, color=mw.GOLD),
        mw.art(30, 157, 105, 5, "white", anchor=2, tint=".07 .07 .07 1", show=progress),
        mw.art(30, 157, 105, 4, "white", anchor=2, tint=".75 1 .7 .85", show=progress,
               extra=f'exp rect w ( min(105, 105.0 * {count} / max(1, {target})) )'),
    ]


def push_title(caption):
    # The category owns its tab. Name only the next tab, so closing the
    # attachment or camouflage popup reveals the unchanged parent title.
    titles = "".join(branch(f'{DEPTH} == {i}', f'setLocalVarString ui_tab{i}Name ( {caption} );')
                     for i in range(1, 6))
    return branch('dvarint("bwe_inline")', f'setLocalVarInt ui_tabDepth ( {DEPTH} + 1 ); ' + titles)


def mounts(name, gun, options, attachments):
    first = 'dvarstring("bwe_first")'
    bling = PERK + ' == "specialty_bling"'
    if gun in SECONDARY:
        bling += ' && isitemunlocked("specialty_secondarybling")'
    idle = "setLocalVarInt bwFit 3; "
    row = dict(width=336, align=4, inset=68, bar="popup_button_selection_bar_short")
    rows = max(9, len(options) + 1)
    body = [
        mw.row("bw_none", 4, "No Attachment", transfer(gun, "none", "none"), idle, show=first + ' == "none"', **row),
        mw.row("bw_keep", 4, "Keep First Attachment", transfer(gun, None, "none"), idle, show=first + ' != "none"', **row),
        mw.art(-56, 0, 200, 4 + rows*20, "small_box_lightfx", anchor=2, tint="1 1 1 .5"),
        mw.words(-52, 0, 194, 'dvarstring("bwe_caption")', anchor=2, font=9, expr=True),
        mw.art(-46, 16, 180, 90, 'tablelookup("mp/statstable.csv", 4, dvarstring("bwe_image"), 6)',
               anchor=2, expr=True),
        mw.words(-52, 104, 194, "Select an attachment.", anchor=2, show=first + ' == "none"', color=mw.DIM),
        *mount_details(),
    ]
    for i, att in enumerate(options):
        compatible = (f'{first} != "{att}" && tablelookup("mp/attachmentCombos.csv", 0, "{att}", '
                      f'tablegetrownum("mp/attachmentCombos.csv", 0, {first})) != "no"')
        if gun in arsenal_profiles.PROFILES:
            compatible += (f' && tablelookup("{arsenal_profiles.PAIR_TABLE}", 0, '
                           f'dvarstring("bwe_gun") + "_" + {first} + "_{att}", 1) == "1"')
        pair = f'{first} == "none" || ( {compatible} )'
        unlocked = mount_unlocked(gun, att)
        fits = f'{unlocked} && ( {pair} )'
        choose = branch(first + ' != "none"', transfer(gun, None, att),
                        branch(bling, put("first", att) + 'setFocus "bw_keep";', transfer(gun, att, "none")))
        y = 24 + 20*i
        body += [
            mw.row("bw_fit_" + att, y, attachments[att], branch(fits, choose),
                   mount_focus(gun, att, attachments[att], pair), **row),
            mw.art(162, y, 40, 20, "specialty_locked", show=f"!{unlocked}"),
            mw.art(172, y, 18, 18, "ks_button_check_fg", show=f'{first} == "{att}"'),
            mw.words(129, y, 62, "Conflict", align=6, scale=".32", color=mw.DIM,
                     show=f'{unlocked} && {first} != "{att}" && !( {pair} )'),
            mw.words(-52, 104, 194, "Bling  /  " + attachments[att], anchor=2, show=first + f' == "{att}"'),
        ]
    inline = 'dvarint("bwe_inline")'
    opening = idle + push_title('dvarstring("bwe_caption")')
    return mw.panel(name, body, rows, opening, top=0, closing=branch(inline, STEP_OUT),
                    hidden='!menuisopen("bw_paint")' if gun not in SECONDARY else "",
                    position=f'min( {400 - 20*rows}, 92 + {DEPTH} * 20 )', focus='setFocus "bw_none";')


def paint_picker():
    """The last primary-weapon step. Leave the prior attachment menu alive
    so Back can resume Bling without committing either tentative choice.
    """
    category = 'dvarstring("bwe_gun")'
    inline = 'dvarint("bwe_inline")'
    hits = 'localvarint("bwHeadshots")'
    goal = 'localvarint("bwGoal")'
    selected = 'localvarstring("bwPattern")'
    unlocked = f'{hits} >= {goal}'
    table = '"mp/camoTable.csv"'
    thumb = f'tablelookup({table}, 1, {selected}, 4)'
    caption = f'"@" + tablelookup({table}, 1, {selected}, 2)'
    detail = f'"@" + tablelookup({table}, 1, {selected}, 3)'
    opening = push_title('"@MENU_CAMO_CAPS"')
    opening += 'setLocalVarInt bwHeadshots 0; '
    opening += branch(f'dvarint("bwc_prestige") == {PRESTIGE}',
                      f'setLocalVarInt bwHeadshots ( dvarint("bwc_" + {category}) );')
    opening += branch(f'{KEYS["p"]} == {category}', copy_field("bwe_pattern", "bwe_v"),
                      put("pattern", "none"))
    check = 'dvarstring("bwe_pattern")'
    focus = 'setFocus "bw_camo_none"; '
    close = "".join(f'close "{name}"; ' for name, guns, _ in mount_groups()
                    if guns[0] in arsenal_profiles.PROFILES and guns[0] not in SECONDARY)
    finish = (copy_field("bwe_p", "bwe_gun") + copy_field("bwe_a", "bwe_nextA")
              + copy_field("bwe_b", "bwe_nextB") + 'close "self"; ' + close
              + branch(inline, 'open "bw_commit_p";', finish_slot("p")))
    body = []
    for row, i in enumerate(arsenal_finishes.ORDER):
        key = ("none", *arsenal_finishes.SLOTS)[i]
        value = str(i) if i else "none"
        label = f'"@" + tablelookup({table}, 1, "{key}", 2)'
        target = arsenal_finishes.TARGETS[i]
        on_focus = f'setLocalVarString bwPattern "{key}"; setLocalVarInt bwGoal {target}; '
        unlock = f'{hits} >= {target}'
        y = 4 + 20*row
        action = put("v", value) + finish
        body.append(mw.row("bw_camo_" + key, y, label, branch(unlock, action), on_focus, expr=True,
                           width=336, align=4, inset=68, bar="popup_button_selection_bar_short"))
        if i:
            focus += branch(f'{check} == "{value}" && {unlock}', f'setFocus "bw_camo_{key}";')
        if target:
            body.append(mw.art(162, y, 40, 20, "specialty_locked", show=f"{hits} < {target}"))
        body.append(mw.art(172, y, 18, 18, "ks_button_check_fg", show=f'{check} == "{value}" && {unlock}'))
    body += [
        mw.art(0, 0, 200, 184, "small_box_lightfx", anchor=2, tint="1 1 1 .5"),
        mw.words(20, 0, 280, caption, anchor=2, font=9, expr=True),
        mw.art(16, 24, -300, 100, thumb, anchor=2, expr=True, show=f'{selected} != "none"'),
        mw.art(16, 24, -300, 100, 'tablelookup("mp/camoTable.csv", 1, "woodland", 4)', anchor=2, expr=True, tint="1 1 1 .18",
               show=f'{selected} == "none"'),
        mw.words(20, 124, 290, detail, anchor=2, expr=True, show=unlocked),
        mw.words(20, 124, 290, "@MPUI_UNLOCKED_BY_CHALLENGE_PRE", anchor=2, show=f"!({unlocked})"),
        mw.words(20, 144, 290, 'dvarstring("bwe_caption") + "   " + locstring("@MPUI_HEADSHOTS_PRE")'
                 f' + " " + string({hits})', anchor=2, expr=True, show=unlocked),
        mw.words(20, 144, 290, 'dvarstring("bwe_caption") + "   " + locstring("@MPUI_HEADSHOTS_PRE")'
                 f' + " " + string({hits}) + " / " + string({goal})', anchor=2, expr=True, show=f"!({unlocked})"),
        mw.art(20, 167, 274, 5, "white", anchor=2, tint="0 0 0 .58", show=f"{goal} > 0"),
        mw.art(20, 167, 274, 5, "white", anchor=2, tint=".69 .8 .28 1", show=f"{goal} > 0",
               extra=f"exp rect w ( 274 * min(1, float({hits}) / max(1, {goal})) )"),
    ]
    return mw.panel("bw_paint", body, 9, opening, top=0, closing=branch(inline, STEP_OUT),
                    position=f'min( 220, 92 + {DEPTH} * 20 )', focus=focus)


def eligible(key, reward):
    if key in PAID:
        stock = f'getplayerdata("killstreakUnlocked", "{STOCK[key]}") || ' if key in STOCK else ""
        return (f'( {stock}( dvarint("bwk_prestige") == {PRESTIGE} && dvarint("bwk_{key}") ) || '
                f'( dvarint("bwu_prestige") == {PRESTIGE} && dvarint("bwu_{key}") ) )')
    return f"{RANK} + 1 >= {reward.unlock}"


POINTS = 'localvarint("bwPoints")'
SELECTED = [f'dvarstring("bwe_r{i}")' for i in range(3)]
COUNT = 'localvarint("bwCount")'


def owned(key):
    return f'localvarbool("bwOwn_{key}")'


def balance(choices):
    # Recalculate instead of incrementing a client balance. A pending
    # purchase already acknowledged by the server still counts only once.
    drop = "".join(f'setDvar "bwu_{key}" 0; ' for key in PAID)
    for n in range(11):
        drop += branch(f'{PRESTIGE} == {n}', f'setDvar "bwu_prestige" {n}; ')
    action = branch(f'dvarint("bwu_prestige") != {PRESTIGE}', drop)
    action += 'setLocalVarInt bwPoints 0; '
    for level in career.POINTS:
        action += branch(f"{RANK} + 1 >= {level}", f"setLocalVarInt bwPoints ( {POINTS} + 1 ); ")
    for key, reward in choices.items():
        action += f'setLocalVarBool bwOwn_{key} ( {eligible(key, reward)} ); '
        if key in PAID:
            action += branch(owned(key), f"setLocalVarInt bwPoints ( {POINTS} - 1 ); ")
    action += branch(f'{POINTS} < 0 || dvarint("bwk_invalid")', "setLocalVarInt bwPoints 0; ")
    return child("bw_balance", action)


def refresh(choices):
    action = 'open "bw_balance"; setLocalVarInt bwCount 0; '
    for i, selected in enumerate(SELECTED):
        action += branch(f'{selected} != "none" && {selected} != ""',
                         f'setLocalVarInt bwCount ( {COUNT} + 1 ); ')
        for key, reward in choices.items():
            caption = f"{reward.cost} Pts" if reward.cost else f"{2*(i+1)} Pts"
            action += branch(f'{selected} == "{key}"', f'setLocalVarString bwAward{i} ( {reward.art} ); '
                             f'setLocalVarString bwPrice{i} "{caption}";')
    action += f'setLocalVarBool bwCanUse ( {purchased_slots(SELECTED)} ); '
    return child("bw_refresh", action)


def confirm_purchase(choices):
    buy = ""
    for key in PAID:
        r = choices[key]
        send = branch(package_draft(), put("global", 1) + 'open "bw_sync"; ',
                      put("live", "buy_" + key) + 'open "bw_live"; ')
        action = f'setDvar "bwu_{key}" 1; ' + branch(MATCHED, send)
        buy += branch(f'dvarstring("bwe_buy") == "{key}" && !( {eligible(key, r)} )', action)
    accept = ('open "bw_refresh"; ' + branch(f"{POINTS} > 0", buy) +
              'open "bw_refresh"; close "self";')
    # Match the confirmation focus convention in Barracks. Cancel is
    # always the initial choice, including after navigating with a keyboard.
    body = [
        mw.art(0, 0, 640, 164, "white", anchor=4, tint=".20 .20 .20 .45"),
        mw.words(-145, 3, 290, "UNLOCK KILLSTREAK", anchor=2, font=9, align=5),
        mw.words(-145, 28, 290, 'localvarstring("bwPayName")', anchor=2, font=9, color=mw.GOLD, expr=True),
        mw.words(-145, 53, 290, "Use 1 killstreak unlock point?", anchor=2),
        mw.words(-145, 75, 290, 'string(' + POINTS + ' - 1) + " unlock points left"',
                 anchor=2, expr=True, color=mw.DIM, show=f"{POINTS} > 0"),
        mw.row("bw_confirm", 116, "Unlock", accept, x=-173, width=326, anchor=2, align=4, inset=32,
               disabled=f"{POINTS} < 1", bar="ks_button_selection_bar"),
        mw.row("bw_cancel", 136, "Cancel", 'close "self";', x=-173, width=326, anchor=2, align=4,
               inset=32, bar="ks_button_selection_bar"),
    ]
    return mw.panel("bw_unlock", body, 8, 'open "bw_refresh";', top=122, focus='setFocus "bw_cancel";')


def store_trio():
    return "".join(copy_field("bwe_" + f, "bwe_r" + str(i)) for i, f in enumerate("xyz")) + 'open "bw_store_package";'


def accept_trio():
    changed = " || ".join(f'{SELECTED[i]} != {KEYS[f]}' for i, f in enumerate("xyz"))
    return branch(f'{COUNT} == 3 && localvarbool("bwCanUse") && ( {changed} )', store_trio())


def chosen_trio():
    # The countdown may close the room before Back. Only a deliberate
    # selection can change the pending trio. Opening a page, hovering,
    # cancelling an unlock and receiving a refresh must remain read-only.
    return 'open "bw_refresh"; ' + branch(match_menu.EDITING, 'open "bw_room_trio";')


def choose_reward(key, choices):
    reward = choices[key]
    # The same entry toggles off. A different reward at the same cost
    # replaces that cost. Compact the slots to preserve Specialist order.
    result = ""
    for j in reversed(range(3)):
        result = branch(f'{SELECTED[j]} == "none"', put(f"r{j}", key), result)
    if reward.cost:
        siblings = [name for name, peer in choices.items()
                    if peer.kind == reward.kind and peer.cost == reward.cost and name != key]
        if siblings:
            for j in reversed(range(3)):
                result = branch(member(SELECTED[j], siblings), put(f"r{j}", key), result)
    for j in reversed(range(3)):
        result = branch(f'{SELECTED[j]} == "{key}"', remove_reward(j), result)
    return result + chosen_trio()


def remove_reward(j):
    return "".join(copy_field(f"bwe_r{i}", f"bwe_r{i+1}") for i in range(j, 2)) + put("r2", "none")


VISIBLE_ROWS = 15
TOP = 'localvarint("bwTop")'


def viewport(var, stop, delta):
    """Move the track while preserving the arrow currently under the cursor."""
    top = f'localvarint("{var}")'
    amount = abs(delta)
    if amount >= stop:
        return f'setLocalVarInt {var} {stop if delta > 0 else 0};'
    if delta > 0:
        clamp, edge, op = f"{top} + {amount} >= {stop}", stop, "+"
    else:
        clamp, edge, op = f"{top} <= {amount}", 0, "-"
    return branch(clamp, f'setLocalVarInt {var} {edge};', f'setLocalVarInt {var} ( {top} {op} {amount} );')


def move_focus(targets, var, rows, delta):
    """Wheel motion keeps the hovered row. Keyboard paging focuses the edge."""
    stop = len(targets) - rows
    if stop <= 0 or not delta:
        return ""
    top = f'localvarint("{var}")'
    offset = rows-1 if delta > 0 else 0
    adjust = viewport(var, stop, delta)
    within = 'localvarint("bwRowOffset")'
    selected = 'localvarint("bwListNext")'
    pointer = arsenal_scroll.HOVER
    source = arsenal_scroll.ROW
    # Remember the row under a stationary mouse independently of keyboard
    # focus. Page keys can change both which button is visible and its ID.
    take = branch(f'{pointer} >= 0', f'setLocalVarInt bwRowOffset ( {pointer} - {top} );',
                  f'setLocalVarInt bwRowOffset ( {source} - {top} );')
    action = take + adjust + f'setLocalVarInt bwListNext ( {within} + {top} ); '
    action += branch(f'{pointer} >= 0', f'setLocalVarInt bwListTarget ( {selected} );')
    aim = "".join(branch(f'{selected} == {n}', f'setFocus "{key}";') for n, key in enumerate(targets))
    if abs(delta) == 1:
        return branch(f'{source} < -1', adjust, action + aim)
    if abs(delta) >= stop:
        index = stop if delta > 0 else 0
        edge = f' setFocus "{targets[index+offset]}";'
    else:
        edge = "".join(branch(f"{top} == {n}", f'setFocus "{targets[n+offset]}";') for n in range(stop+1))
    if abs(delta) == rows:
        return action + branch(f'{pointer} >= 0', aim, edge)
    return action + edge


def list_controls(targets, body, var, rows, start):
    """Share the mounted IW4 track, thumb, arrows and key bindings."""
    stop = len(targets) - rows
    if stop <= 0:
        return ""
    arsenal_scroll.route(body, targets, var, rows)
    by = {v: viewport(var, stop, v) for v in (-1, 1, -rows, rows)}
    top = f'localvarint("{var}")'
    track, height = start+16, rows*20-32
    end = track + height
    y = f"{track} + ( {height-20} * {top} / {stop} )"
    body.extend([
        mw.art(203, track, 16, height, "ui_scrollbar"),
        mw.row("bw_page_up", track, "", by[-rows], x=203, width=16, height=1, bar="white",
               show=f"{top} > 0", extra=f'exp rect h ( {y} - {track} )'),
        mw.row("bw_page_down", track+20, "", by[rows], x=203, width=16, height=1, bar="white",
               show=f"{top} < {stop}", extra=f'exp rect y ( {y} + 20 ) exp rect h ( {end-20} - ( {y} ) )'),
        mw.row("bw_thumb", track, "", "", x=203, width=16, height=20, bar="white",
               extra=f'exp rect y ( {y} )'),
        mw.art(203, track, 16, 20, "ui_scrollbar_thumb", extra=f'exp rect y ( {y} )'),
    ])
    # The arrow remains a wheel target at the end of the range.
    for key, pos, amount, icon in (("up", start, -1, "up"), ("down", end, 1, "dwn")):
        body.append(mw.row("bw_scroll_" + key, pos, "", by[amount], x=203, width=16, height=16,
                           bar="white"))
        body.append(mw.art(203, pos, 16, 16, f"ui_scrollbar_arrow_{icon}_a"))
    arsenal_scroll.track(body)
    keys = [(205, 1), (206, -1), (163, rows), (164, -rows), (165, -100), (166, 100)]
    return "".join(f' execKeyInt {key} {{ {move_focus(targets, var, rows, amount)} }}' for key, amount in keys)


def scrollbar(options, body):
    if len(options) > VISIBLE_ROWS:
        body.append(mw.words(0, 2, 69, f'string({TOP} + 1) + "-" + string({TOP} + {VISIBLE_ROWS}) + " / {len(options)}"',
                             expr=True, color=mw.DIM, scale=".33"))
    return list_controls(["bw_offer_" + key for key, _ in options], body, "bwTop", VISIBLE_ROWS, 30)


def weapon_scroll(order, native, slot, rows=arsenal_preview.WINDOW, *, labels=()):
    """Open on the saved weapon, including native choices beyond the first page."""
    offset = max(len(order)-rows, 0)
    active = KEYS[slot]
    pos = 1 if slot == "s" else 0
    stock = f'getplayerdata("customClasses", localvarint("classIndex"), "weaponSetups", {pos}, "weapon")'
    opening = arsenal_scroll.RESET + 'setLocalVarInt bwGunTop 0; '
    targets = []
    for i, key in enumerate(order):
        if key in native:
            targets.append("cac_weapon_" + key)
        elif key is None:
            targets.append("bw_restore")
        else:
            targets.append("bw_pick_" + key)
        if i >= rows:
            test = selected_design(active, key, labels)
            if key in native:
                test = f'( {active} == "none" || {active} == "" ) && {stock} == "{key}"'
            opening += branch(test, f'setLocalVarInt bwGunTop {min(offset, i-rows//2)};')
    return targets, opening


def package(kind, choices, defaults):
    options = sorted(((k, v) for k, v in choices.items() if v.kind == kind), key=lambda row: row[1].cost)
    current = member(KEYS["x"], [k for k, _ in options])
    load = "".join(copy_field("bwe_r" + str(i), "bwe_" + f) for i, f in enumerate("xyz"))
    starter = "".join(put("r" + str(i), key) for i, key in enumerate(starter_lists()[kind]))
    preferred = "".join(put("r" + str(i), key) for i, key in enumerate(defaults))
    initial = branch(" && ".join(owned(k) for k in defaults), preferred, starter)
    # Retain a same-prestige draft even when a pending purchase needs
    # fresh confirmation after reboot. Never purchase a highlighted row.
    sanitize = ""
    for expr in SELECTED:
        for key, reward in options:
            if key in PAID or reward.unlock > 4:
                sanitize += branch(f'{expr} == "{key}" && !{owned(key)}', starter)
    load += branch(f"!( {package_draft()} )", sanitize)
    clear = "".join(put(f"r{i}", "none") for i in range(3)) + 'open "bw_refresh"; '
    opening = arsenal_scroll.RESET + 'setLocalVarInt bwTop 0; open "bw_balance"; ' + branch(current, load + 'open "bw_refresh"; ', clear)
    if CLASSIC:
        opening = 'open "bw_read_package"; ' + opening
    help_text = {
        "assault": "Death resets your pointstreak.",
        "support": "Your points carry over after death.",
        "specialist": "Perks at 2, 4 and 6. Specialist Bonus at 8.",
    }
    specialist = kind == "specialist"
    body = [
        mw.art(0, 0, 640, 344, "white", anchor=4, tint=".15 .15 .15 .43"),
        mw.words(0, -31, 373, "KILLSTREAK REWARDS", font=9, scale=".45", h=27),
        mw.words(-302, -31, 300, kind.upper(), anchor=3, align=6, font=9, scale=".45", h=27),
        mw.row("bw_clear", 2, "^3F1 ^7- Clear " + ("Perks" if specialist else "Killstreaks"),
               clear, inset=-2, width=260),
        mw.art(-319, 0, 400, 344, "white", anchor=3, tint=".185 .185 .185 .97"),
        mw.art(-319, 0, -140, 344, "gradient_fadein", anchor=3, tint=".18 .18 .18 .95"),
        mw.words(-303, 8, 226, 'localvarstring("bwAwardName")', anchor=3, font=9, expr=True,
                 scale=".46", color=mw.GOLD, h=25),
        mw.art(-68, 8, 64, 64, 'localvarstring("bwAwardIcon")', anchor=3, expr=True),
        mw.words(-303, 33, 225, 'localvarstring("bwAwardCost")', anchor=3, expr=True, color=mw.DIM),
        mw.words(-303, 58, 223, 'localvarstring("bwAwardInfo")', anchor=3, expr=True, wrap=True, h=72),
        mw.words(-303, 131, 295, help_text[kind], anchor=3, color=mw.DIM),
    ]
    if not specialist:
        body.append(mw.words(-303, 106, 291, 'string(' + POINTS + ') + " unlock points"',
                             anchor=3, expr=True, color=mw.GOLD))
    # The check wells stay in the same position while the list moves.
    for i in range(min(VISIBLE_ROWS, len(options))):
        body.append(mw.art(0, 30 + 20*i, 18, 18, "ks_button_check_bg", tint="0 0 0 .84"))
    for i, (k, r) in enumerate(options):
        allowed = owned(k)
        active = " || ".join(f'{v} == "{k}"' for v in SELECTED)
        y = 30 + 20*(i % VISIBLE_ROWS)
        scroll = len(options) > VISIBLE_ROWS
        view = f'( {TOP} <= {i} && {TOP} + {VISIBLE_ROWS} > {i} )' if scroll else "1"
        move = f'exp rect y ( {30 + 20*i} - {TOP} * 20 ) ' if scroll else ""
        cost = f"{r.cost} Points" if r.cost else "Specialist Perk"
        focus = (f'setLocalVarString bwAwardName "{r.name}"; setLocalVarString bwAwardIcon ( {r.art} ); '
                 f'setLocalVarString bwAwardCost "{cost}"; setLocalVarString bwAwardInfo "{r.description}"; ')
        locked = ""
        if k in PAID:
            locked = branch(f"{POINTS} > 0", put("buy", k) +
                            f'setLocalVarString bwPayName "{r.name}"; open "bw_unlock";')
            tip = branch(f"{POINTS} > 0", 'setLocalVarString bwAwardCost "Unlock for 1 point"; ',
                         'setLocalVarString bwAwardCost "Requires 1 unlock point"; ')
        else:
            tip = f'setLocalVarString bwAwardCost "Unlocked at level {r.unlock}"; '
        focus += branch(f"!( {allowed} )", tip)
        action = branch(eligible(k, r), choose_reward(k, choices), locked)
        body += [
            mw.row("bw_offer_" + k, y, r.name, action, focus, x=-64, width=270, inset=-18,
                   bar="ks_button_selection_bar", show=view, extra=(move +
                       f'exp forecolor r ( .62 + .38 * ( {allowed} ) ) '
                       f'exp forecolor g ( .56 + .44 * ( {allowed} ) ) '
                       f'exp forecolor b ( .56 + .44 * ( {allowed} ) )')),
            mw.art(0, y, 18, 18, "ks_button_check_locked", show=f"{view} && !( {allowed} )", extra=move),
            mw.art(0, y, 18, 18, "ks_button_check_fg", show=f"{view} && ( {active} )", extra=move),
        ]
        if r.cost:
            body.append(mw.words(24, y, 52, f"{r.cost} Pts", color=mw.DIM, show=view, extra=move))
    scrolling = scrollbar(options, body)
    for i in range(3):
        x = -282 + 84*i
        active = f'{SELECTED[i]} != "none"'
        body += [
            mw.art(x, 168, 74, 74, "gradient_inset_rect", anchor=3, tint="0 0 0 .89"),
            mw.art(x+13, 173, 48, 48, f'localvarstring("bwAward{i}")', anchor=3, show=active, expr=True),
            mw.words(x, 220, 74, f'localvarstring("bwPrice{i}")', anchor=3, align=5,
                     color=mw.DIM, expr=True, show=active),
            mw.row(f"bw_slot_{i}", 168, "", remove_reward(i) + 'open "bw_refresh";',
                   x=x, width=74, height=74, anchor=3, bar="gradient_inset_rect", show=active),
        ]
    save = store_trio()
    ready = 'localvarbool("bwCanUse")'
    leave = accept_trio() + 'close "self";'
    body += [
        mw.words(-314, 244, 306, f'string({COUNT}) + "/3 SELECTED"', anchor=3,
                 font=9, align=5, scale=".49", h=30, color=".88 .88 .88", expr=True,
                 show=f"{COUNT} != 3 || {ready}"),
        mw.words(-314, 244, 306, "Unlock selected rewards", anchor=3, align=5, color=mw.GOLD,
                 h=30, show=f"{COUNT} == 3 && !{ready}"),
        mw.row("bw_use", 282, "Apply Package", save + 'close "self";', x=-286, width=250, anchor=3,
               align=5, bar="popup_button_selection_bar", disabled=f'{COUNT} != 3 || !{ready}'),
        mw.row("bw_defaults", 305, "Suggested Rewards", initial + chosen_trio(),
               x=-286, width=250, anchor=3, align=5, bar="popup_button_selection_bar", color=mw.DIM),
        mw.back(348, action=leave),
    ]
    return mw.panel("bw_loadouts" if CLASSIC else "bw_" + kind, body, 17, opening, focus=f'setFocus "bw_offer_{options[0][0]}";',
                    top=46, escape=leave, extra=f'fullscreen 0 execKeyInt 167 {{ {clear} }}' + scrolling,
                    closing=branch(match_menu.EDITING, match_menu.LEAVE) if CLASSIC else "",
                    bounds=False, wallpaper=True)


def child(name, actions):
    return (f'{{ menuDef {{ name "{name}" rect 0 0 640 480 0 0 popup '
            f'onOpen {{ {actions} close "self"; }} }} }}\n')


def sync(labels, attachments, choices):
    # The IW4 parser takes literal responses only. Even a modified value can
    # only yield a known token or an incomplete frame.
    actions = ""
    for n in range(len(CLASSES)):
        select = branch('dvarint("bwe_select")', f'scriptMenuResponse "select_{n}";',
                        f'scriptMenuResponse "start_{n}";')
        actions += branch(f"{SLOT} == {n}", select)
    # A package-only pull may use slot zero without navigating to that class.
    start = branch('dvarint("bwe_global")', 'scriptMenuResponse "start_0";', actions)
    return child("bw_sync", start + put("select", "0") + put("global", "0"))


def packet(labels, attachments, choices):
    # An automatic transfer must never retarget an open class editor.
    slot = 'localvarint("bwPacketSlot")'
    actions = ""
    for f in CLASS_FIELDS:
        if f in "ps":
            options = [k for k in labels if (f == "s") == is_secondary(k)]
        elif f == "v":
            options = [str(n) for n in range(1, 9)]
        else:
            options = [k for k in attachments if k != "none"]
        field = saved(f, slot)
        empty = field + ' == "none"'
        if f == "v":
            empty += f' || {field} == ""'
        if restricted := blocked(f, slot):
            empty = f"( {restricted} ) || {empty}"
        offered = "".join(branch(field + f' == "{key}"', f'scriptMenuResponse "{f}_{key}";')
                          for key in options)
        actions += branch(empty, f'scriptMenuResponse "{f}_none";', offered)
    check = 'dvarint("bwa_dirty" + string(' + slot + ')) && ' + saved("p", slot) + ' != ""'
    address = "".join(branch(f"{slot} == {n}", f'scriptMenuResponse "slot_{n}";') for n in range(len(CLASSES)))
    pending = "".join(
        branch(f'{slot} != {n} && dvarint("bwa_dirty{n}") && dvarstring("bwa_p{n}") != ""',
               f'scriptMenuResponse "pending_{n}";')
        for n in range(len(CLASSES))
    )
    # Only the confirmation dialog can queue a purchase. Class choices
    # never imply consent to use a point.
    buys = "".join(branch(f'dvarint("bwu_{key}")', f'scriptMenuResponse "buy_{key}";') for key in PAID)
    series = 'scriptMenuResponse "package"; '
    for f in "xyz":
        series += "".join(branch(f'dvarstring("bwg_{f}") == "{key}"', f'scriptMenuResponse "{f}_{key}";')
                          for key in choices)
    pending_package = branch(package_draft(), 'open "bw_balance"; ' + branch(ready_package(), series))
    pending_buy = branch(f'dvarint("bwu_prestige") == {PRESTIGE}', buys)
    return child("bw_packet", 'setLocalVarInt bwPacketSlot ( dvarint("bwa_pull") ); ' + address +
                 branch('dvarint("bwa_scan")', pending) + pending_buy + pending_package +
                 branch(check, actions + 'scriptMenuResponse "apply";', 'scriptMenuResponse "empty";'))


def live():
    return child("bw_live", "".join(branch(f'dvarstring("bwe_live") == "{k}"', f'scriptMenuResponse "{k}";')
                                    for k in ("weapons", "packages", "rewards", *("buy_" + key for key in PAID))))


def pause_visible(labels=()):
    if CLASSIC:
        return " && ".join(f'!menuisopen("{name}")' for name in (
            "cac_popup", "menu_cac_assault", "bw_loadouts", "bw_unlock", "bw_arsenal"))
    return above_weapons("bw_class_editor", "bw_editor", "bw_loadouts", "bw_assault",
                         "bw_support", "bw_specialist", "bw_unlock", "bw_arsenal", labels=labels)


def pause_buttons():
    """Add ordinary loadout commands after Leave Game in the match menu."""
    live = 'dvarint("bwa_connected") && isitemunlocked("cac")'
    body = [
        mw.row("bw_edit", 178, "Edit Class", 'open "bw_class_editor";', width=336,
               inset=-60, show=live),
        mw.row("bw_choose", 198, "Strike Packages", 'open "bw_loadouts";', width=336,
               inset=-60, show=live),
        mw.row("bw_quick_rewards", 218, "Ready Rewards", put("live", "rewards") + 'open "bw_live";',
               width=336, inset=-60, show='dvarint("bwa_connected") && dvarint("bwa_playing")'),
    ]
    return "\n".join(body)


def category_fit(key):
    return next(name for name, guns, _ in mount_groups() if key in guns)


def variant_ready(key, levels):
    return f'isitemunlocked("{parent(key)}") && {RANK} + 1 >= {gun_level(key, levels)}'


def variant_focus(gun, labels, levels):
    focus = ('setItemColor "mw2_popup_button" backcolor 0 0 0 0; setItemColor self backcolor 0 0 0 1; '
             f'setLocalVarBool ui_popupAButton 1; setLocalVarString ui_selected_ref "{gun}"; ')
    # Keep one shared preview per popup. This also keeps long categories
    # inside the native item and expression limits.
    focus += (f'setLocalVarString bwViewKey "{gun}"; setLocalVarString bwViewBase "{parent(gun)}"; '
              f'setLocalVarInt bwViewLevel ( {gun_level(gun, levels)} ); '
              f'setLocalVarString bwViewNote "{variant_note(gun, labels)}"; ')
    if gun in special.ITEMS:
        focus += f'setLocalVarString bwViewProgress "{special.FORMS.get(gun, gun)}"; '
    return focus


def selected_design(value, gun, labels):
    choices = special.choices(gun, labels)
    if len(choices) > 1:
        return member(value, choices)
    return f'{value} == "{gun}"'


def variant_row(gun, index, labels, levels, inline, rows=arsenal_preview.WINDOW):
    y = 4 + 20 * index
    show, move = arsenal_preview.row_window(index, rows)
    ready = variant_ready(gun, levels)
    focus = variant_focus(gun, labels, levels)
    challenge = (f'tablelookup("mp/challengeTable.csv", 6, "{parent(gun)}", 4)')
    shortcut = branch(f'{ready} && {challenge} != ""',
                      f'setLocalVarString ui_challengeTierTable ( {challenge} ); open "menu_challenge_details";')
    data = (put("gun", gun) + put("base", parent(gun)) + put("first", "none") +
            put("caption", labels[gun]) + put("image", arsenal_preview.preview_key(gun)) +
            put("inline", int(inline)))
    clear = f'setDvar "bwn_{gun}" "0"; '
    if gun in special.ITEMS:
        # Commit unmounted equipment directly in its own slot. A shield
        # must never receive the last rifle's paint or attachments.
        slot, rest = ("s", "cd") if is_secondary(gun) else ("p", "abv")
        # Treat both shapes as a single weapon. Preserve the actual saved
        # model when reselecting it. Use the same ID for focus and equip.
        default = special.preferred(gun, labels)
        focus = variant_focus(default, labels, levels)
        choose = put(slot, default)
        for key in special.choices(gun, labels):
            if key != default:
                selected = f'{KEYS[slot]} == "{key}"'
                choose = branch(selected, put(slot, key), choose)
                focus = branch(selected, variant_focus(key, labels, levels), focus)
        data = clear + choose + "".join(put(f, "none") for f in rest)
        data += f'open "bw_commit_{slot}";' if inline else finish_slot(slot, levels)
        shortcut = ""
    else:
        data += clear + f'open "{category_fit(gun)}";'
        shortcut = f" execKeyInt 168 {{ {shortcut} }}"
    if CLASSIC:
        # The challenge shortcut in Create a Class must open the same
        # ledger as the Barracks, not the underlying MW2 weapon.
        drill = special.FORMS.get(gun, gun)
        shortcut = (f' execKeyInt 168 {{ if ( {ready} ) {{ setLocalVarString bwDrill "{drill}"; '
                    f'setLocalVarString bwDrillName "{labels[drill]}"; open "bw_weapon_challenges"; }} }}')
    # Lock and New cannot be shown together. Select the corresponding
    # column of the preview row so the full match list fits in one popup.
    badge = f'tablelookup("mp/statstable.csv", 4, "{arsenal_preview.preview_key(gun)}", 7 + int( {ready} ))'
    seen = f'dvarint("bwn_{gun}") == {PRESTIGE} + 1'
    return [
        mw.row("bw_pick_" + gun, y, labels[gun], branch(ready, data), focus,
               width=336, align=4, inset=68, bar="popup_button_selection_bar_short",
               leave="setLocalVarBool ui_popupAButton 0; " + clear, disabled=f"!( {ready} )",
               show=show, extra=f'{move} group "mw2_popup_button"{shortcut}'),
        mw.art(162, y, 40, 20, badge, expr=True,
               show=f'{show} && ( !( {ready} ) || {seen} )', extra=move),
    ]


DESCRIPTIONS = {
    "falauto": "High damage with a short barrel.",
    "acr68": "High damage. Low recoil at range.",
    "m4commando": "Fast handling at close range.",
    "m4classic": "Good accuracy and mobility.",
    "m16classic": "Effective at long range.",
    "famasauto": "High rate of fire. Raised sight rail.",
    "augrifle": "High damage. Compact design.",
    "tavorcqb": "Compact rifle. Fast handling.",
    "vectorfast": "High rate of fire. Low recoil.",
    "fulluzi": "Steady fire. Folding stock.",
    "mp5compact": "Full-length submachine gun. High mobility.",
    "mp932": "Machine pistol with a folding stock.",
    "scar556": "Light rifle. 30-round magazine.",
    "scar30": "Heavy rifle. 30-round magazine.",
    "service": "High damage at close range.",
    "m1216": "Rotating four-tube magazine.",
    "ksg": "Fires a single slug.",
    "hs10": "Compact. Fast follow-up shots.",
    "olympia": "Two shots. High stopping power.",
    "s12": "Detachable box magazine.",
    "ksg12": "Twin tubes of buckshot.",
    "usas12": "6-round magazine.",
    "hamr": "Low initial recoil. Drum feed.",
    "stoner63": "Fast fire. Small magazine.",
    "lsat": "Stable. Moderate fire rate.",
    "mk46": "Fast fire. Long reload.",
    "pkp": "Heavy. Consistent at range.",
    "m60": "High damage. Bulky.",
    "mg36": "Twin drum. Quick reload.",
    "qbb": "High fire rate. Bullpup.",
    "mk48": "Very low recoil. Slow fire.",
    "rpk": "Heavy recoil. Good mobility.",
    "hk21": "Accurate. Fast magazine change.",
    "xpr50": "High power. Heavy recoil.",
    "dsr50": "Heavy. High damage.",
    "rsass": "Large magazine. Low recoil.",
    "msr": "Accurate. High power.",
    "svuas": "Low recoil. Quick follow-up shots.",
    "as50": "Heavy recoil. Long range.",
    "ballista": "Quick to shoulder. Fixed scope.",
    "psg1": "Precise. Small magazine.",
    "g11": "Fast cycling. 48-round magazine.",
    "an94": "Controlled opening shots.",
    "m8a1": "Rapid fire. Good control.",
    "smr": "High damage at range.",
    "cm901": "Heavy rounds. Moderate fire rate.",
    "galil": "High damage. Large magazine.",
    "type95": "High damage. Sharp recoil.",
    "fad": "High rate of fire. Large magazine.",
    "swat556": "Low recoil. Short delay.",
    "type25": "Fast firing. Light bullpup.",
    "enfield": "Fast handling. Short barrel.",
    "m27": "Low recoil. Steady at range.",
    "fmg9": "High fire rate. Wide spread.",
    "kap40": "Fast fire. Small magazine.",
    "b23r": "Fast draw. Good control.",
    "executioner": "Fires buckshot. Very short range.",
    "mp412": "Strong impact. Fast handling.",
    "python": "Heavy recoil. Good range.",
    "tac45": "High damage up close.",
    "fiveseven": "High capacity. Light kick.",
    "p99": "Quick draw. Low recoil.",
    "cz75": "Balanced range and fire rate.",
    "makarov": "Low recoil. Short range.",
    "asp": "Fast trigger. Small magazine.",
    "chicom": "Rapid cycling. Short delay.",
    "pdw57": "High capacity. Low recoil.",
    "evo": "Very high rate of fire.",
    "pp90m1": "Fast fire. Helical magazine.",
    "spectre": "Forward grip. Low recoil.",
    "kiparis": "Fast aim. Short magazine.",
    "mpl": "Open ring sight. 32-round magazine.",
    "msmc": "High damage at close range.",
    "pm63": "Low recoil. Small magazine.",
    "mac11": "Quick draw. Short range.",
    "pm9": "Very high rate of fire.",
    "mp7": "Large magazine. Low recoil.",
    "l96a1": "High power. Fixed scope.",
    "r870": "Tight spread. Long tube.",
    "stakeout": "Fast handling. Short tube.",
    "l118a": "Steady aim. Fixed scope.",
    "r700": "High damage. Fixed scope.",
    "w1200": "Powerful at close range.",
    "m249saw": "Rapid fire. Long reload.",
    "m60e4": "High damage. Low rate of fire.",
    "skorpion": "Powerful at very close range.",
    "mp44": "High damage. Slow rate of fire.",
    "g36c": "Good control at medium range.",
    "g3": "Accurate and powerful at long range.",
    "m14classic": "Powerful rifle with iron sights.",
    "m21classic": "Long barrel. Low recoil.",
    "m14ebr": "Compact optic. High damage.",
}


def variant_note(key, labels):
    if CLASSIC and key in CLASSIC.NOTES:
        return CLASSIC.NOTES[key]
    if key in special.ITEMS:
        return special.ITEMS[key].note
    info = arsenal_profiles.PROFILES[key]
    action = {"cheytac": "Bolt action", "spas12": "Pump action"}.get(
        info.platform, "Semi-automatic" if info.single else "Fully automatic")
    if info.burst:
        action = f"{info.burst}-round burst"
    if key == "olympia":
        action = "Over-under"
    elif key in ("executioner", "mp412", "python"):
        action = "Revolver"
    note = DESCRIPTIONS[key] if info.authored else labels[info.platform].partition(" (")[0] + " variant."
    return f"{action}. {note}"


def card_caption(*args, **kw):
    # The moving native fog passes behind the smaller label and lock copy.
    # Keep the game's 3 (shadowed) text style on both stock and custom cards.
    return mw.words(*args, **kw, extra="textstyle 3", color=".86 .86 .86")


def variant_card(*, secondary=False):
    # A native row changes ui_selected_ref. Keep its description, badge
    # and stats separate even if focus moves when a list scrolls.
    ref = 'localvarstring("ui_selected_ref")'
    active = f'{ref} != "" && {ref} == localvarstring("bwViewKey")'
    stat = 'tablelookup("mp/statstable.csv", 4, "bw_view_" + ' + ref + ', '
    base = 'localvarstring("bwViewBase")'
    level = 'localvarint("bwViewLevel")'
    ready = f'isitemunlocked({base}) && {RANK} + 1 >= {level}'
    goal = f'tablelookup("mp/challengeTable.csv", 6, {base}, 4)'
    extra = f'tablelookup("mp/bw_bling.csv", 0, "side_" + {ref}, 5) == "1"'
    hint = f'{active} && {ready} && {goal} != ""'
    if secondary:
        hint += f" && !( {extra} )"
    items = [
        card_caption(-52, 144, 190, "@PLATFORM_VIEW_CHALLENGES", anchor=2, show=hint),
        card_caption(-52, 104, 190, 'localvarstring("bwViewNote")', anchor=2, wrap=True,
                     h=55, expr=True, show=f"{active} && {ready}"),
        card_caption(-52, 104, 190, f'"@" + tablelookup("mp/rankTable.csv", 0, {level} - 1, 17)',
                     anchor=2, wrap=True, h=65, expr=True, show=f"{active} && !( {ready} )"),
        mw.words(-52, 0, 194, '"@" + ' + stat + '3)', anchor=2, font=9, expr=True, show=active),
        mw.art(-56, 10, 200, 100, stat + '6)', anchor=2, expr=True, show=active),
    ]
    if secondary:
        # Never route a new weapon to the base weapon's challenge page.
        count = 'int( dvarint("bwd_" + localvarstring("bwViewProgress")) / 1024 )'
        for condition, caption in (("==", "BW_SEC_PLANES"), ("!=", "BW_SEC_KILLS")):
            show = f'{active} && {ready} && {extra} && {base} {condition} "stinger"'
            show += f' && dvarint("bwd_prestige") == {PRESTIGE}'
            items.append(card_caption(-52, 144, 190, f'locstring("@{caption}") + " " + string({count})',
                                      anchor=2, expr=True, show=show))
    return items + weapon_bars(active, stat)


def weapon_card(guns):
    ref = 'localvarstring("ui_selected_ref")'
    native = member(ref, guns)
    active = f"isitemunlocked({ref})"
    goal = f'tablelookup("mp/unlocktable.csv", 0, {ref}, 2)'
    stat = f'tablelookup("mp/statstable.csv", 4, {ref}, '
    items = [
        mw.words(-52, 0, 194, '"@" + ' + stat + '3)', anchor=2, font=9, expr=True, show=native),
        mw.art(-56, 10, 200, 100, stat + '6)', anchor=2, expr=True, show=native),
        card_caption(-52, 104, 190, '"@" + ' + stat + '7)', anchor=2, wrap=True, h=55, expr=True,
                     show=f"{native} && {active}"),
        card_caption(-52, 104, 190, f'"@" + tablelookup("mp/rankTable.csv", 0, {goal}, 17)',
                     anchor=2, wrap=True, h=65, expr=True, show=f"{native} && !{active}"),
    ]
    return items + weapon_bars(native, stat)


def weapon_bars(active, stat):
    items = []
    for n, title in enumerate(("ACCURACY", "DAMAGE", "RANGE", "FIRE_RATE", "MOBILITY")):
        y = 22 + n*26
        value = stat + str(22 + n) + ")"
        show = f"{active} && int({value}) > 0"
        items += [
            card_caption(-128, y-20, 120, "@MPUI_" + title, anchor=3, align=6, show=show),
            mw.art(-128, y, 120, 4, "gradient_fadein", anchor=3, tint="0 0 0 1", show=show),
            mw.art(-128, y, 120, 2, "white", anchor=3, tint=".75 1 .7 .85", show=show,
                   extra=f"exp rect w ( 1.2 * {value} )"),
        ]
    return items


DEPTH = 'localvarint("ui_tabDepth")'
STEP_OUT = f'setLocalVarInt ui_tabDepth ( {DEPTH} - 1 ); '


def stacked(key, body, rows, opening, focus, controls):
    # Only visible rows determine the height of the title-safe popup.
    level = "ui_" + key + "_tabDepth"
    push = f'setLocalVarInt ui_tabDepth ( {DEPTH} + 1 ); setLocalVarInt {level} ( {DEPTH} ); '
    return mw.panel(key, body, rows, push + opening, top=0, focus=focus, closing=STEP_OUT, extra=controls,
                    position=f'min( {400 - 20*rows}, localvarfloat("ui_popupYPos") + {DEPTH} * 20 )',
                    hidden=f'{DEPTH} == localvarint("{level}")')


def categories(labels, levels):
    variants = [k for _, batch in CATEGORIES.values() for k in batch.split()]
    if sorted(variants) != sorted(arsenal_profiles.PROFILES):
        raise ValueError("Missing or repeated variant in native categories")
    result = '#include "ui_mp/emz_macros.inc"\n'
    groups = special.category_list(CATEGORIES, labels)
    for key, (original, extras) in groups.items():
        native, guns = original.split(), extras.split()
        secondary = key.endswith("_secondary")
        f = "s" if secondary else "p"
        group = "CAC_SECONDARY_WEAPON" if secondary else "CAC_PRIMARY_WEAPON"
        select = "CLASS_FOCUS_SECONDARY" if secondary else "CLASS_FOCUS"
        special_list = key in (special.MENU, special.SHIELD_MENU)
        order = sorted(native + guns, key=lambda k: levels[k] if k in special.ITEMS else
                       (1 if k == "riotshield" else career.LEVELS[k]))
        window = 9 if special_list else arsenal_preview.WINDOW
        body, rows = [], max(9, min(len(order), window))
        targets, scroll = weapon_scroll(order, native, f, window, labels=labels)
        if special.MENU in groups or special.SHIELD_MENU in groups:
            scroll = f"setLocalVarInt bwGunRows {window}; " + scroll
        # Classic binds the reset to the actual weapon assignment in its
        # mounted macros. Hover state can end before a footer click.
        if not CLASSIC:
            reset = branch(f'localvarbool("ui_popupAButton") && {KEYS[f]} != "none" && {KEYS[f]} != ""',
                           f'open "bw_reset_{f}";')
            body.append(f'#define setPlayerData {reset} setplayerdata')
        for n, gun in enumerate(order):
            if gun == "riotshield":
                # The stock shield has its own class action with no
                # attachment or camo dialog. The local menu adapter moves
                # that action behind this row and keeps the original logic.
                focus = ('setLocalVarString ui_selected_ref "riotshield"; '
                         'setLocalVarBool ui_popupAButton 1; ')
                challenge = 'tablelookup("mp/challengeTable.csv", 6, "riotshield", 4)'
                shortcut = branch(f'{challenge} != ""', f'setLocalVarString ui_challengeTierTable ( {challenge} ); '
                                  'open "menu_challenge_details";')
                body.append(mw.row("cac_weapon_riotshield", 4, "@WEAPON_RIOTSHIELD",
                                   'open "bw_reset_p"; open "bw_native_shield";', focus,
                                   leave="setLocalVarBool ui_popupAButton 0;",
                                   width=336, align=4, inset=68, bar="popup_button_selection_bar_short",
                                   extra=f'group "mw2_popup_button" execKeyInt 168 {{ {shortcut} }}'))
            elif gun in native:
                macro = group + "_W_GOLD" if gun == "deserteaglegold" else group
                body.append(f'{macro}({n},"{gun}")')
            else:
                body += variant_row(gun, n, labels, levels, True, window)
        if not CLASSIC:
            body.append('#undef setPlayerData')
        body.append(mw.art(-56, 0, 200, 4+rows*20, "small_box_lightfx", anchor=2, tint="1 1 1 .5"))
        body += weapon_card(native) + variant_card(secondary=special_list)
        hint = 'tablelookup("mp/challengeTable.csv", 6, localvarstring("ui_selected_ref"), 4)'
        body.append(mw.words(-52, 144, 190, "@PLATFORM_VIEW_CHALLENGES", anchor=2, color=mw.DIM,
                             show=f'isitemunlocked(localvarstring("ui_selected_ref")) && {hint} != ""'))
        opening = 'setLocalVarInt bwSlot ( localvarint("classIndex") ); open "bw_stage"; '
        focus = f'setFocus "cac_weapon_{native[0]}";\n' + "".join(f'{select}("{k}")\n' for k in native)
        focus += "".join(branch(selected_design(KEYS[f], k, labels), f'setFocus "bw_pick_{k}";') for k in guns)
        controls = list_controls(targets, body, "bwGunTop", window, 4)
        result += stacked("popup_cac_" + key, body, rows, opening + scroll, focus, controls)
    for macro in ("CAC_PRIMARY_WEAPON", "CAC_SECONDARY_WEAPON", "CAC_SECONDARY_WEAPON_W_GOLD",
                  "CLASS_FOCUS", "CLASS_FOCUS_SECONDARY"):
        result += f"#undef {macro}\n"
        if macro.startswith("CAC_"):
            result += f"#undef BW_HIT_{macro}\n#undef BW_KEY_{macro}\n"
    return result


def card_icons():
    actions = ""
    for f in "xyz":
        actions += (f'setLocalVarString bwCard_{f} ( localvarstring("bwIcon_{f}") ); '
                    f'setLocalVarInt bwCost_{f} ( localvarint("bwPrice_{f}") ); ')
    return actions


def callsign():
    # Keep one Killstreak Rewards entry and the existing Title, Emblem and
    # player card. Its three badges follow the player across all classes.
    title = 'getplayerdataanybooltrue("titleNew") || getplayerdata("featureNew", "playercard_title")'
    icon = 'getplayerdataanybooltrue("iconNew") || getplayerdata("featureNew", "playercard_icon")'
    entries = [
        ("title", "TITLE", "menu_playercard_title_popup", title),
        ("icon", "EMBLEM", "menu_playercard_icon_popup", icon),
        ("cas", "KILLSTREAK REWARDS", "menu_cas_popup", f"{POINTS} > 0"),
    ]
    body = mw.section("SELECT YOUR...", 0)
    for n, (key, text, dest, mark) in enumerate(entries):
        y = 24 + n*20
        body.append(mw.row("settings_change_" + key, y, text, f'open "{dest}";',
                           width=336, inset=-60, disabled='!isitemunlocked("cac")'))
        body.append(mw.art(4, y, 40, 20, "specialty_new", show=mark))
    body += [
        mw.art(-276, 0, 340, 184, "white", anchor=3, tint=".16 .16 .16 .92"),
        mw.art(-276, 0, -104, 184, "gradient_fadein", anchor=3, tint=".16 .16 .16 .92"),
        mw.words(-246, 115, 214, 'localvarstring("bwCardKind")',
                 anchor=3, expr=True, align=5, color=mw.DIM, show='isitemunlocked("cac")'),
    ]
    for n, f in enumerate("xyz"):
        x = -246 + 72*n
        present = 'isitemunlocked("cac")'
        body += [
            mw.art(x, 136, 68, 42, "gradient_inset_rect", anchor=3, tint="0 0 0 .76", show=present),
            mw.art(x+3, 140, 34, 34, f'localvarstring("bwCard_{f}")', anchor=3, expr=True, show=present),
            mw.words(x+36, 147, 26, f'string(localvarint("bwCost_{f}"))', anchor=3, align=5, expr=True, show=present),
        ]
    opening = 'setLocalVarInt ui_leftPopup 1; open "bw_read_package"; open "callsign_popup_preview";'
    closing = 'close "callsign_popup_preview"; close "main_background";'
    return mw.panel("popup_callsign", body, 9, opening, top=0, closing=closing,
                    focus='setFocus "settings_change_title";')


def lobby_buttons(labels):
    # The stock popup has a perk check and two attachment checks after
    # assigning classIndex. Update both weapon previews at the last one.
    return ('#define setLocalVarInt setlocalvarint bwReadStep 3; setlocalvarint\n'
            '#define if if ( localvarint("bwReadStep") > 0 ) { '
            'setlocalvarint bwReadStep ( localvarint("bwReadStep") - 1 ); '
            'if ( localvarint("bwReadStep") == 0 ) { ' + match_preview(labels, lobby=True) + ' } } if\n'
            '#include "ui_mp/cac_popup.menu"\n#undef if\n#undef setLocalVarInt\n'
            '#undef CAC_CLASS\n#undef NUM_CUSTOM_CLASSES\n#undef CALCULATED_HEIGHT\n')


def match_preview(labels, *, lobby=False):
    """Update only the platform and attachments used by the stock preview.

    Both menus read the slot's weapon data on focus. Each slot ends with
    a check for an empty second attachment. Run after the second slot is
    populated, before the stock perk and camo display. No saved data,
    equipment commands or editor scratch fields participate in this view.
    """
    slot = 'localvarint("classIndex")'
    pending = f'dvarint("bwa_dirty" + string({slot}))'
    source = f'dvarstring("bwh_p" + string({slot}))'
    read = branch(f'!{pending} && {source} != ""',
                  'setLocalVarString bwReadSource "bwh_";', 'setLocalVarString bwReadSource "bwa_";')

    def field(key):
        return f'dvarstring(localvarstring("bwReadSource") + "{key}" + string({slot}))'

    for title, (gun, first, second) in (("Primary", "pab"), ("Secondary", "scd")):
        name = "loadout" + title
        allowed = [key for key in labels if is_secondary(key) == (gun == "s")]
        read += f'setLocalVarString bwReadGun ( {field(gun)} ); '
        key = 'localvarstring("bwReadGun")'
        active = f'{key} != "" && {key} != "none"'
        if gun == "s":
            active = f'!( {blocked(gun, slot)} ) && ( {active} )'
        apply = f'setLocalVarString "{name}" ( {key} ); '
        for entry in allowed:
            if parent(entry) != entry:
                image = arsenal_preview.preview_key(entry)
                apply += branch(f'{key} == "{entry}"', f'setLocalVarString "{name}" "{image}";')
        if gun == "p":
            camo = f'tablelookup("mp/camoTable.csv", 0, {field("v")}, 1)'
            apply += branch(f'{field("v")} == "none" || {field("v")} == ""',
                            'setLocalVarString "loadoutPrimaryCamo" "none";',
                            f'setLocalVarString "loadoutPrimaryCamo" ( {camo} );')
        apply += f'setLocalVarString "{name}Attachment" ( {field(first)} ); '
        apply += branch(blocked(second, slot), f'setLocalVarString "{name}Attachment2" "none";',
                        f'setLocalVarString "{name}Attachment2" ( {field(second)} );')
        read += branch(active, apply)
    return read if lobby else branch('dvarint("bwa_connected")', read)


def extra_rows():
    """Expose saved overlays for slots the stock editor has never opened."""
    rows = []
    for n, prestige in enumerate(CLASSES):
        def changed(prefix):
            return "( " + " || ".join(
                f'( dvarstring("{prefix}_{f}{n}") != "" && dvarstring("{prefix}_{f}{n}") != "none" )'
                for f in "ps") + " )"

        dirty = f'dvarint("bwa_dirty{n}")'
        active = (f'dvarint("bwa_connected") && isitemunlocked("cac") && getplayerdata("prestige") >= {prestige}'
                  f' && !getplayerdata("customClasses", {n}, "inUse") && '
                  f'( ( {dirty} && {changed("bwa")} ) || ( !{dirty} && {changed("bwh")} ) )')
        rows.append(
            f'itemDef {{ name "bw_unused_{n}" group "mw2_button" rect -64 {128 + n*20} 336 20 1 1 '
            f'type 1 textfont 3 textalign 6 textalignx -60 textscale .375 style 1 '
            f'background "menu_button_selection_bar" backcolor 0 0 0 0 forecolor 1 1 1 1 {visible(active)} '
            f'exp text ( {arsenal_preview.class_name(n)} ) '
            f'onFocus {{ play "mouse_over"; setItemColor self backcolor 0 0 0 1; '
            f'setlocalvarbool bwCustomSlot 1; setlocalvarint bwReadStep 2; setlocalvarint classIndex {n}; '
            f'{extra_preview()} }} leaveFocus {{ setItemColor self backcolor 0 0 0 0; }} '
            f'action {{ play "mouse_click"; scriptMenuResponse "custom{n+1}"; close "self"; }} }}')
    return rows


def extra_preview():
    # The hidden stock row cannot fill in the preview. Read its ordinary
    # class fields first so switching focus also restores unchanged slots.
    base = 'getplayerdata("customClasses", localvarint("classIndex"), '
    fields = {"Equipment": '"perks", 0', "OffhandSecondary": '"specialGrenade"',
              "DeathStreak": '"perks", 4'}
    for n in range(1, 4):
        fields["Perk" + str(n)] = f'"perks", {n}'
    for n, title in enumerate(("Primary", "Secondary")):
        for field, read in (("", '"weapon"'), ("Attachment", '"attachment", 0'),
                            ("Attachment2", '"attachment", 1'), ("Camo", '"camo"')):
            fields[title + field] = f'"weaponSetups", {n}, {read}'
    data = 'setLocalVarString "loadoutClassName" ( ' + arsenal_preview.class_name('localvarint("classIndex")') + ' ); '
    data += "".join(f'setLocalVarString "loadout{k}" ( {base}{v}) ); ' for k, v in fields.items())
    data += "".join(branch(f'localvarstring("loadout{title}Attachment2") == ""',
                           f'setLocalVarString "loadout{title}Attachment2" "none";')
                    for title in ("Primary", "Secondary"))
    return data


def match_buttons(labels, choices):
    # Leave all original class actions intact. The server requests the
    # preset before forwarding the class response to the original handler.
    # The stock default rows set the focus position. Only custom rows
    # then set classIndex. Track that distinction without changing any
    # playerdata, menu responses or button actions. Each native custom row
    # has two attachment checks. The counter resets on every new focus.
    extras = extra_rows()
    parts = {f"BW_SUMMARY_{i}": item for i, item in enumerate(extras)}
    macros = "".join(f"#define {key} {item}\n" for key, item in parts.items())
    cleanup = "".join(f"#undef {key}\n" for key in parts)
    return (macros + f'#define onEsc {" ".join(parts)} onESC\n'
            '#define setLocalVarFloat setLocalVarBool bwCustomSlot 0; setlocalvarint bwReadStep 0; setlocalvarfloat\n'
            '#define setLocalVarInt setLocalVarBool bwCustomSlot 1; setlocalvarint bwReadStep 2; setlocalvarint\n'
            '#define if if ( localvarint("bwReadStep") > 0 ) { '
            'setlocalvarint bwReadStep ( localvarint("bwReadStep") - 1 ); '
            'if ( localvarint("bwReadStep") == 0 ) { ' + match_preview(labels) + ' } } if\n'
            '#define focusfirst setFocus "class_choose_1"\n'
            '#include "ui_mp/scriptmenus/changeclass.menu"\n'
            '#undef onEsc\n#undef focusfirst\n'
            # The One Man Army switcher shares the same class rows.
            f'#define onEsc {" ".join(parts)} onESC\n'
            '#include "ui_mp/scriptmenus/onemanarmy.menu"\n'
            '#undef onEsc\n#undef if\n#undef setLocalVarFloat\n#undef setLocalVarInt\n' + cleanup)


def files(*, secondaries=()):
    _, names, att, levels, choices, defaults = catalog(secondaries=secondaries)
    front = transfers(names) + inherited(choices) + child("bw_badges", preview_badges(choices))
    front += child("menu_cas_popup", 'open "bw_loadouts";')
    front += package_actions() + child("bw_room_trio", accept_trio())
    if not CLASSIC:
        front += package_picker(choices)
    if CLASSIC:
        # The ballot, pause and quick menus all enter the same built-in
        # class picker. The old picker only knew about overlay weapons.
        for alias in ("bw_class_editor", "bw_editor"):
            front += child(alias, branch('isitemunlocked("cac")', 'open "cac_popup";',
                                         match_menu.LEAVE))
    else:
        front += class_picker(names, choices) + editor(names, choices)
        front += variants("p", names, levels) + variants("s", names, levels)
    for name, keys, options in mount_groups():
        if keys[0] in levels:
            front += mounts(name, keys[0], options, att)
    front += paint_picker() + balance(choices) + refresh(choices) + confirm_purchase(choices)
    for kind, selection in defaults.items():
        front += package(kind, choices, selection)
    front += callsign() + lobby_buttons(names) + categories(names, levels)
    ingame = match_buttons(names, choices) + "\n" + weapon_awards.menu()
    if names.keys() & special.ITEMS.keys():
        ingame += special.promotion_menu()
    return {path: (HEADER + data).encode("ascii") for path, data in (
        (FRONT, front), (MATCH, ingame), (match_menu.PATH, match_menu.build()),
        (SYNC, sync(names, att, choices)), (PACKET, packet(names, att, choices)), (LIVE, live()),
    )}
