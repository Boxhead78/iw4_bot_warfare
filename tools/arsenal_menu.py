"""Build the native IW4 class editor and a bounded menu-response protocol.

The stock menu files are included by the game at load time. No game files or
extracted UI assets are needed at build time. Keep choices symbolic so that
adding or reordering a weapon never changes an existing preset.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

import arsenal_profiles
import arsenal_style as mw
import career

ROOT = Path(__file__).resolve().parents[1]
FRONT = "ui_mp/bw_loadouts.txt"
MATCH = "ui_mp/bw_ingame.txt"
SYNC = "ui_mp/scriptmenus/bw_sync.menu"
PACKET = "ui_mp/scriptmenus/bw_packet.menu"
LIVE = "ui_mp/scriptmenus/bw_live.menu"
HEADER = "// Bot Warfare | class editor v1\n"
ORDER = "pabscdxyz"
PAID = "ims strafe overwatch reaper assaultdrone jugger osprey vest trap sam recon advanced remote escort reconarmor moab".split()
PRESTIGE = 'getplayerdata("prestige")'
CLASSES = (0, 0, 0, 0, 0, 1, 3, 5, 7, 9, 10, 10, 10, 10, 10)
TITLES = {"mw1": "Modern Warfare", "bo1": "Black Ops", "bo2": "Black Ops II", "mw3": "Modern Warfare 3"}
# IW4x ships these four category menus as includable source. Add the
# shortcuts below the complete background panel, leaving the built-in class
# selectors, unlock challenges and customization callbacks in charge.
CATEGORY_LINKS = {
    "assault_primary": (206, "More assault rifles", ("famasauto", "m4commando", "scar30", "scar556",
                                                   "falauto", "tavorcqb", "augrifle", "acr68")),
    "smg_primary": (186, "More submachine guns", ("mp5compact", "vectorfast")),
    "sniper_primary": (186, "Marksman rifles", ("m14ebr",)),
    "handgun_secondary": (186, "Machine pistols", ("glock", "beretta393", "tmp", "mp932")),
}
SECONDARY = set("glock tmp mp932 beretta393 beretta usp deserteagle coltanaconda deserteaglegold rpg stinger javelin "
                "model1887 striker aa12 m1014 spas12".split())
BADGES = {
    "uav": "uav radar advanced recon", "carepackage": "airdrop trap",
    "predator_missile": "predator reaper", "airdrop_sentry_minigun": "sentry ims sam assaultdrone remote",
    "precision_airstrike": "precision strafe", "helicopter_support": "heli overwatch", "ac130": "ac130",
    "helicopter_flares": "pave", "counter_uav": "counter", "stealth_bomber": "bomber", "emp": "emp",
    "cobra_gunner": "osprey", "airdrop_emergency": "escort", "nuke": "moab",
}
ACCENT = "0.78 0.88 0.51"
WHITE = "0.96 0.97 0.95"
MUTED = "0.69 0.75 0.76"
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


def catalog():
    """Use exactly the offer, labels and progression offered by server scripts."""
    arsenal = (ROOT / "scripts/mp/bw_arsenal.gsc").read_text(encoding="ascii")
    profiles = (ROOT / "maps/mp/bots/_bw_profiles.gsc").read_text(encoding="ascii")
    lists = dict(re.findall(r'case "(\w+)": return strtok\( "([^"]+)", "," \);', arsenal))
    guns = {}
    for key in TITLES:
        guns[key] = lists[key].split(",")
    labels = dict(re.findall(r'case "(\w+)": return "([^"]+)";', arsenal.split("\ngunName( gun )")[1].split("\nattachmentName(")[0]))
    attachments = dict(re.findall(r'case "(\w+)": return "([^"]+)";', arsenal.split("\nattachmentName( att )")[1].split("\nicon(")[0]))
    levels = {k: int(v) for k, v in re.findall(r'case "(\w+)": return (\d+);', profiles)}
    strikes = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
    schedule = strikes.split("\npackageLevel( id )")[1].split("\nunlocked( id )")[0]
    required = {k: int(v) for k, v in re.findall(r'case "(\w+)": return (\d+);', schedule)}
    sources = strikes + "\n" + "\n".join((ROOT / f"maps/mp/bots/_bw_{n}.gsc").read_text(encoding="ascii")
                                         for n in ("air", "field", "intel", "remote"))
    icons = {k: "specialty_" + asset for asset, names in BADGES.items() for k in names.split()}
    icons.update(dict.fromkeys(("vest", "jugger", "reconarmor"), "equipment_blast_shield"))
    choices = {}
    for k, kind, cost, name, desc in re.findall(r'register\( "(\w+)", "(\w+)", (\d+), "([^"]+)", "([^"]+)"', sources):
        choices[k] = Reward(kind, int(cost), name, desc, '"' + icons[k] + '"', required[k])
    for k, name in re.findall(r'perk\( "(\w+)", "([^"]+)" \);', strikes):
        choices[k] = Reward("specialist", 0, name, "Bonus perk for this life",
                            f'tablelookup("mp/perkTable.csv", 1, "specialty_{k}", 3)', required[k])
    defaults = {k: s.split(",") for k, s in zip(("assault", "support", "specialist"),
                 re.findall(r'return strtok\( "([a-z0-9_,]+)", "," \);', strikes)[:3])}
    if set(levels) != set(arsenal_profiles.PROFILES) or set(labels) != {k for group in guns.values() for k in group}:
        raise ValueError("Arsenal profile or label mismatch")
    if not SECONDARY <= set(labels) or set(icons) - set(choices) or set(choices) != set(required):
        raise ValueError("Class slot or reward mismatch")
    return guns, labels, attachments, levels, choices, defaults


def starter_lists():
    strikes = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
    starter = strikes.split("\nstarterList( kind )")[1].split("\nsuggested( kind )")[0]
    return {k: s.split(",") for k, s in zip(("assault", "support", "specialist"),
            re.findall(r'return strtok\( "([a-z0-9_,]+)", "," \);', starter))}


def parent(gun):
    return arsenal_profiles.PROFILES[gun].platform if gun in arsenal_profiles.PROFILES else gun


def art(gun):
    return f'tablelookup("mp/statstable.csv", 4, "{parent(gun)}", 6)'


def visible(test):
    return f"visible when ( {test} )" if test else "visible 1"


def rect(x, y, w, h):
    return f"rect {x - 320} {y - 240} {w} {h} 2 2"


def rule(x, y, w, h=1, color="0.76 0.83 0.76 0.22", test=""):
    return f"itemDef {{ {rect(x,y,w,h)} decoration style 1 backcolor {color} {visible(test)} }}"


def label(x, y, w, value, scale=".34", color=WHITE, test="", *, expr=False, height=21):
    text = f"exp text ( {value} )" if expr else f'text "{value}"'
    return (f"itemDef {{ {rect(x,y,w,height)} decoration textalign 12 textfont 6 textscale {scale} "
            f"forecolor {color} 1 {visible(test)} {text} }}")


def image(x, y, w, h, value, test=""):
    return (f"itemDef {{ {rect(x,y,w,h)} decoration style 3 forecolor 1 1 1 1 "
            f"{visible(test)} exp material ( {value} ) }}")


def button(name, x, y, w, title, action, focus="", test="", *, height=22, expr=False, scale=".37", color=WHITE):
    text = f"exp text ( {title} )" if expr else f'text "{title}"'
    return (f'itemDef {{ name "{name}" {rect(x,y,w,height)} type 1 textfont 3 textalign 4 '
            f'textalignx 9 textscale {scale} style 1 background "menu_button_selection_bar" '
            f'backcolor 1 1 1 0 forecolor {color} 1 {text} {visible(test)} '
            f'onFocus {{ play "mouse_over"; setItemColor self backcolor 0 0 0 1; {focus} }} '
            f'leaveFocus {{ setItemColor self backcolor 1 1 1 0; }} '
            f'action {{ play "mouse_click"; {action} }} }}')


def screen(name, title, body, opening="", footer="Changes apply on the next class loadout.", back="Back",
           escape='close "self";', divider=True):
    header = [
        rule(17, 15, 606, 450, ".025 .037 .041 .99"), rule(17, 15, 606, 3, ".7 .82 .45 1"),
        label(34, 24, 431, title, ".64", height=38), label(479, 31, 135, "BOT WARFARE", ".34", ACCENT),
        rule(34, 65, 572), rule(34, 422, 572),
    ]
    if divider:
        header.append(rule(307, 75, 1, 336))
    end = [button("bw_back", 29, 430, 115, "<  " + back, escape, color=ACCENT),
           label(149, 430, 459, footer, ".30", MUTED)]
    lines = "\n".join(header + body + end)
    if len(header + body + end) > 230:
        raise ValueError(f"{name} has too many items")
    return (f'{{ menuDef {{ name "{name}" rect 0 0 640 480 0 0 popup focuscolor .85 1 .49 1 '
            f'blurWorld 4 onOpen {{ {opening} focusFirst; }} onEsc {{ {escape} }}\n{lines}\n}} }}\n')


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
    """Stage only the nine fields of the explicitly selected custom class."""
    # Normalize only the editor's scratch values. Cancel keeps both the
    # pending lobby draft and the last accepted snapshot intact.
    normalize = "".join(branch(blocked(f), put(f, "none")) for f in "bscd")
    result = normalize if save else ""
    if not save:
        result += "".join(put(f, "none") for f in ORDER)
    for n in range(len(CLASSES)):
        commands = ""
        for f in ORDER:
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
            result += branch(stored, "".join(copy_field("bwe_" + f, f"bwh_{f}{n}") for f in ORDER))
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


def class_picker(labels, choices):
    body = []
    pending = f'dvarint("bwa_dirty" + string({SLOT}))'
    for n, prestige in enumerate(CLASSES):
        test = f'getplayerdata("prestige") >= {prestige}'
        body.append(button(f"bw_class_{n}", 34, 76 + 22*n, 264, f'getplayerdata("customClasses", {n}, "name")',
                           open_editor(n), f'setLocalVarInt bwSlot {n};', test, expr=True))
    body += [
        label(327, 84, 267, '"CLASS  " + string(' + SLOT + ' + 1)', ".34", ACCENT, expr=True),
        label(327, 108, 267, PLAYER + ', "name")', ".49", expr=True, height=31),
        rule(327, 147, 264),
        label(327, 277, 267, "STRIKE PACKAGE", ".30", ACCENT),
        label(327, 298, 267, "Classic MW2", ".38", WHITE, preview("x", ["none"], True)),
        label(327, 392, 267, "Your MW2 class stays intact.", ".30", MUTED, "!" + pending),
        label(327, 392, 267, "Pending. Join and pick a class.", ".29", ACCENT,
              pending + f" && !( {MATCHED} )"),
        label(327, 392, 267, "Pending. Save again to retry.", ".30", ACCENT, pending + f" && ( {MATCHED} )"),
    ]
    for num, f in enumerate("ps"):
        y = 155 + 59*num
        base = PLAYER + f', "weaponSetups", {num}, "weapon")'
        fallback = preview(f, ["none"], True)
        body.append(label(327, y, 147, ("PRIMARY", "SECONDARY")[num], ".30", ACCENT))
        if f == "s":
            body.append(label(327, y+21, 148, "One Man Army", ".32", WHITE, blocked(f)))
        body.append(label(327, y+21, 148, f'"@" + tablelookup("mp/statstable.csv", 4, {base}, 3)',
                          ".32", WHITE, fallback, expr=True))
        body.append(image(476, y+4, 117, 40, f'tablelookup("mp/statstable.csv", 4, {base}, 6)', fallback))
        for key in labels:
            if (key in SECONDARY) == bool(num):
                test = preview(f, [key])
                body.append(label(327, y+21, 148, labels[key], ".32", WHITE, test))
                body.append(image(476, y+4, 117, 40, art(key), test))
    for kind in ("assault", "support", "specialist"):
        selected = preview("x", [k for k, v in choices.items() if v.kind == kind])
        body.append(label(327, 298, 267, kind.title(), ".38", WHITE, selected))
    for i, (key, title) in enumerate((("weapons", "Current weapons"), ("packages", "Current package"))):
        body.append(button("bw_quick_" + key, 324, 336 + 26*i, 270, title, put("live", key) + 'open "bw_live";',
                           test=MATCHED + ' && dvarint("bwa_playing")', color=ACCENT))
    return screen("bw_loadouts", "CHOOSE A CLASS", body, footer="Level and prestige unlock more class slots.")


def member(expr, names):
    return "( " + " || ".join(f'{expr} == "{k}"' for k in names) + " )"


def preview_badges(choices):
    actions = ""
    for f in "xyz":
        for key, choice in choices.items():
            actions += branch(f'{KEYS[f]} == "{key}"', f'setLocalVarString bwIcon_{f} ( {choice.art} );')
    return actions


def editor(labels, attachments, choices):
    save = stage(True) + put("select", "0") + branch(MATCHED, 'open "bw_sync";') + 'close "self";'
    equip = stage(True) + put("select", "1") + 'open "bw_sync"; close "self";'
    body = [
        label(34, 79, 267, "WEAPONS", ".32", ACCENT),
        label(34, 218, 267, "STRIKE PACKAGES", ".32", ACCENT),
        label(327, 78, 267, PLAYER + ', "name")', ".45", expr=True, height=28),
        rule(327, 111, 267),
    ]
    for i, (key, title) in enumerate(TITLES.items()):
        body.append(button("bw_open_" + key, 34, 104 + i*25, 260, title, f'open "bw_{key}";'))
    for i, kind in enumerate(("classic", "assault", "support", "specialist")):
        title = "Classic MW2" if i == 0 else kind.title()
        activate = "".join(put(f, "none") for f in "xyz") if not i else f'open "bw_{kind}";'
        selected = KEYS["x"] + ' == "none"' if not i else member(KEYS["x"], [k for k, v in choices.items() if v.kind == kind])
        body.append(rule(35, 241 + i*24, 3, 21, ".78 .88 .49 1", selected))
        body.append(button("bw_set_" + kind, 39, 241 + i*24, 255, title, activate))
        body.append(label(327, 371, 267, title, ".4", WHITE, selected, height=24))
    for f, name, y, num in (("p", "PRIMARY", 121, 0), ("s", "SECONDARY", 234, 1)):
        body.append(label(327, y, 267, name, ".30", ACCENT))
        free = ""
        if f == "s":
            free = f"!( {blocked(f)} ) && "
            body.append(label(327, y+38, 267, "One Man Army", ".40", WHITE, blocked(f), height=24))
            body.append(label(327, y+65, 267, "Secondary slot reserved", ".31", MUTED, blocked(f)))
        base = PLAYER + f', "weaponSetups", {num}, "weapon")'
        for key in ["none", *(k for k in labels if (k in SECONDARY) == bool(num))]:
            test = free + f'{KEYS[f]} == "{key}"'
            material = f'tablelookup("mp/statstable.csv", 4, {base}, 6)' if key == "none" else art(key)
            body.append(image(329, y+19, 186, 49, material, test))
            title = f'"@" + tablelookup("mp/statstable.csv", 4, {base}, 3)' if key == "none" else labels[key]
            body.append(label(327, y+68, 267, title, ".36", WHITE, test, expr=key == "none"))
        body.append(label(327, y+88, 267, "Saved MW2 setup", ".28", MUTED, free + KEYS[f] + ' == "none"'))
        for j, field in enumerate(("ab", "cd")[num]):
            for key, title in attachments.items():
                if key != "none":
                    body.append(label(327 + j*138, y+88, 136, title, ".28", MUTED, free + KEYS[field] + f' == "{key}"'))
    for i, f in enumerate("xyz"):
        body.append(image(453 + 47*i, 365, 40, 40, f'localvarstring("bwIcon_{f}")', KEYS[f] + ' != "none"'))
    body += [
        label(327, 348, 267, "PACKAGE", ".30", ACCENT),
        button("bw_original", 34, 352, 260, "Restore class weapons", "".join(put(f, "none") for f in "pabscd")),
        rule(34, 383, 258, 27, ".7 .83 .49 .12"),
        button("bw_save", 34, 383, 121, "Save class", save, color=ACCENT, height=27),
        button("bw_equip", 157, 383, 137, "Save & select", equip, test=MATCHED, color=ACCENT, height=27),
    ]
    return screen("bw_editor", "CLASS ARSENAL", body, stage(False) + preview_badges(choices),
                  "After a lobby edit, pick a custom class in a match.", "Cancel")


def transfer(gun, mount1, mount2):
    # The first mount can come from the prior Bling selection.
    f, a, b = "scd" if gun in SECONDARY else "pab"
    return (copy_field("bwe_" + f, "bwe_gun") +
            (copy_field("bwe_" + a, "bwe_first") if mount1 is None else put(a, mount1)) +
            put(b, mount2) + 'close "self";')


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
        yield f"bw_fit_{kind}", names.split(), options.split()
    # Keep the existing IDs for the scoped rifle, assault rifles and MP9.
    layouts = {}
    for key in ("m14ebr", "famasauto", "mp932", *arsenal_profiles.PROFILES):
        info = arsenal_profiles.PROFILES[key]
        options = arsenal_profiles.profile_options(info)
        group = layouts.setdefault((key in SECONDARY, options), [])
        if key not in group:
            group.append(key)
    for i, ((_, options), keys) in enumerate(layouts.items()):
        yield f"bw_profile_fit_{i}", keys, list(options)


def gun_level(gun, levels):
    if gun == "riotshield":
        return "1"
    required = f'1 + int(tablelookup("mp/unlocktable.csv", 0, "{parent(gun)}", 2))'
    return f'int(max({levels[gun]}, {required}))' if gun in levels else "( " + required + " )"


def weapons(title, guns, labels, levels, caption=None):
    body = []
    layouts = {gun: name for name, keys, options in mount_groups() for gun in keys if options}
    page = 'localvarint("bwPage")'
    view = 'localvarint("bwView")'
    base = 'localvarstring("bwBase")'
    profile = 'localvarint("bwCustom")'
    initial = ""
    for i, gun in enumerate(guns):
        info = arsenal_profiles.PROFILES.get(gun)
        belongs = "Secondary" if gun in SECONDARY else "Primary"
        required = gun_level(gun, levels)
        allowed = f'{RANK} + 1 >= {required} && isitemunlocked("{parent(gun)}")'
        if gun in SECONDARY:
            allowed += f' && {PERK} != "specialty_onemanarmy"'
        active = f'{page} == {i//12}'
        highlight = f'{view} == {i}'
        y = 81 + 25*(i % 12)
        focus = (f'setLocalVarInt bwView {i}; setLocalVarString bwBase ( "{parent(gun)}" ); '
                 f'setLocalVarInt bwCustom {int(bool(info))}; setLocalVarInt bwNeed ( {required} ); '
                 f'setLocalVarString bwSide ( "{belongs}" ); ')
        if info:
            firing = "Semi-auto, ACOG" if gun == "m14ebr" else "Full auto"
            focus += (f'setLocalVarString bwFire ( "{firing}" ); '
                      f'setLocalVarString bwPlatform ( "{labels[info.platform]}" ); '
                      f'setLocalVarInt bwMag {info.magazine}; setLocalVarInt bwRPM {round(60000 / info.interval)}; '
                      f'setLocalVarInt bwNear {info.near}; setLocalVarInt bwFar {info.far}; '
                      f'setLocalVarInt bwAim {info.ads}; ')
        if i == 0:
            initial = focus
        select = put("gun", gun) + put("base", parent(gun)) + put("caption", labels[gun]) + put("first", "none")
        if gun in layouts:
            select += f'close "self"; open "{layouts[gun]}";'
        else:
            select += transfer(gun, "none", "none")
        body += [
            button("bw_pick_" + gun, 34, y, 262, labels[gun], branch(allowed, select, 'play "mouse_over";'), focus, active),
            label(225, y, 63, '"LV " + string(' + required + ')', ".29", MUTED, active + f" && !( {allowed} )", expr=True),
            label(327, 78, 270, labels[gun], ".47", WHITE, highlight, height=30),
            label(327, 367, 267, "Choose attachments" if gun in layouts else "Select to equip",
                  ".34", ACCENT, highlight + f" && ( {allowed} )"),
        ]
    body += [
        image(327, 119, 263, 79, f'tablelookup("mp/statstable.csv", 4, {base}, 6)'),
        label(327, 206, 271, 'localvarstring("bwSide") + "    /    Level " + string(localvarint("bwNeed"))',
              ".34", ACCENT, expr=True),
        rule(327, 232, 262), rule(327, 357, 262),
        label(327, 367, 267, '"Locked    /    Level " + string(localvarint("bwNeed"))',
              ".34", MUTED, RANK + ' + 1 < localvarint("bwNeed")', expr=True),
        label(327, 389, 267, "One Man Army reserves this slot.", ".30", MUTED,
              f'localvarstring("bwSide") == "Secondary" && {PERK} == "specialty_onemanarmy"'),
    ]
    # Only use the native bars for the weapons they describe. A profile
    # instead exposes actual clip, fire, damage and ADS values from the IWD.
    for j, field in enumerate(("ACCURACY", "DAMAGE", "RANGE", "FIRE_RATE", "MOBILITY")):
        y = 241 + 22*j
        value = f'tablelookup("mp/statstable.csv", 4, {base}, {22+j})'
        available = f'!{profile} && {value} != ""'
        body += [
            label(327, y, 124, "@MPUI_" + field, ".30", WHITE, available),
            rule(453, y+7, 136, 6, ".28 .31 .31 .9", available),
            (f'itemDef {{ {rect(453,y+7,136,6)} decoration style 1 backcolor {ACCENT} .98 '
             f'exp rect w ( min( 136, int({value}) * 1.36 ) ) {visible(available)} }}'),
        ]
    stats = [
        ('localvarstring("bwFire") + " / " + string(localvarint("bwMag")) + " rounds"', WHITE),
        ('"Rate of fire    " + string(localvarint("bwRPM")) + " RPM"', WHITE),
        ('"Damage    " + string(localvarint("bwNear")) + "  -  " + string(localvarint("bwFar"))', WHITE),
        ('"Aim down sights    " + string(localvarint("bwAim")) + " ms"', WHITE),
        ('"IW4x platform    " + localvarstring("bwPlatform")', MUTED),
    ]
    for j, (expr, color) in enumerate(stats):
        body.append(label(327, 241 + 22*j, 273, expr, ".31", color, profile, expr=True))
    pages = (len(guns) + 11) // 12
    if pages > 1:
        for i in range(pages):
            for delta, page_label, x in [(-1, "< Previous", 34), (1, "Next >", 180)]:
                if not 0 <= i + delta < pages:
                    continue
                change = f"setLocalVarInt bwPage {i + delta}; focusFirst;"
                body.append(button(f"bw_page_{i}_{x}", x, 384, 104 if delta < 0 else 115, page_label, change,
                                   test=f"{page} == {i}", color=ACCENT))
        body.append(label(142, 384, 38, f'string({page} + 1) + " / {pages}"', ".31", MUTED, expr=True))
    return screen("bw_" + title, (caption or TITLES[title]).upper(), body, "setLocalVarInt bwPage 0; " + initial,
                  "Level up for weapons. Earn attachments in challenges.")


# Item challenges on the stock platforms. Each tier must match the
# installation's unlock table before reading anything from player data.
MARKSMAN = (
    ("beretta usp", "fmj silencer akimbo tactical xmags"),
    ("deserteagle coltanaconda", "fmj akimbo tactical"),
    ("glock tmp beretta393", "reflex silencer fmj akimbo eotech xmags"),
    ("mp5k uzi p90 kriss ump45", "rof reflex silencer acog fmj"),
    ("ak47 m16 m4 masada famas fal scar tavor", "gl reflex silencer acog fmj"),
    ("barrett wa2000 m21", "silencer acog fmj"),
    ("model1887", "akimbo fmj"),
    ("striker aa12 m1014 spas12", "reflex silencer grip fmj eotech xmags"),
    ("rpd sa80 aug", "grip reflex silencer acog fmj"),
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
    for row, steps in MARKSMAN:
        if parent(gun) in row.split():
            order = steps.split()
            if att in order:
                return "marksman", order.index(att) + 1, "Kills with this weapon"
            if att in TASKS:
                requirement, description = TASKS[att]
                return requirement, 1, description
            raise ValueError(f"No challenge for {gun} {att}")
    return None


def mount_focus(gun, att, caption, compatible):
    base = 'dvarstring("bwe_base")'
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
                      f'setLocalVarInt bwDone ( int(getplayerdata("challengeProgress", {challenge})) ); '
                      f'setLocalVarString bwTask ( "{title}" );')
    return reset + branch(f'isitemunlocked({item})', active, read)


def mount_details():
    state = 'localvarint("bwFit")'
    target = 'localvarint("bwGoal")'
    count = 'localvarint("bwDone")'
    progress = f'{state} == 0 && {target} > 0'
    active = f'{state} < 3'
    return [
        rule(327, 290, 267),
        image(327, 299, 49, 49, 'tablelookup("mp/attachmentTable.csv", 4, localvarstring("bwPart"), 6)', active),
        label(386, 299, 210, 'localvarstring("bwMount")', ".36", WHITE, active, expr=True),
        label(386, 322, 210, 'localvarstring("bwEffect")', ".29", MUTED, active, expr=True),
        label(327, 355, 267, "Complete weapon challenges", ".32", MUTED, f'{state} == 3'),
        label(327, 377, 267, "and pair compatible items.", ".32", MUTED, f'{state} == 3'),
        label(327, 363, 267, "Ready to equip", ".34", ACCENT, f'{state} == 1'),
        label(327, 363, 267, "Cannot pair with first attachment", ".32", MUTED, f'{state} == 2'),
        label(327, 363, 267, "Locked on this weapon", ".32", MUTED, f'{state} == 0 && {target} == 0'),
        label(327, 353, 267, 'localvarstring("bwTask")', ".32", WHITE, progress, expr=True),
        label(327, 377, 91, f'string(int(min({count}, {target}))) + " / " + string({target})',
              ".32", ACCENT, progress, expr=True),
        rule(423, 385, 171, 6, ".28 .31 .31 .9", progress),
        (f'itemDef {{ {rect(423,385,171,6)} decoration style 1 backcolor {ACCENT} .98 '
         f'exp rect w ( min(171, 171.0 * {count} / max(1, {target})) ) {visible(progress)} }}'),
    ]


def mounts(name, gun, options, attachments):
    first = 'dvarstring("bwe_first")'
    base = 'dvarstring("bwe_base")'
    bling = PERK + ' == "specialty_bling"'
    if gun in SECONDARY:
        bling += ' && isitemunlocked("specialty_secondarybling")'
    idle = "setLocalVarInt bwFit 3; "
    body = [
        button("bw_none", 34, 86, 260, "No attachment", transfer(gun, "none", "none"), idle),
        button("bw_keep", 34, 112, 260, "Keep first attachment", transfer(gun, None, "none"), idle,
               test=first + ' != "none"', color=ACCENT),
        label(327, 83, 267, 'dvarstring("bwe_caption")', ".47", expr=True, height=30),
        image(327, 130, 263, 82, f'tablelookup("mp/statstable.csv", 4, {base}, 6)'),
        label(327, 236, 267, "Choose an attachment", ".36", ACCENT, first + ' == "none"'),
        label(327, 236, 267, "Bling / Second attachment", ".36", ACCENT, first + ' != "none"'),
        *mount_details(),
    ]
    for i, att in enumerate(options):
        compatible = (f'{first} != "{att}" && tablelookup("mp/attachmentCombos.csv", 0, "{att}", '
                      f'tablegetrownum("mp/attachmentCombos.csv", 0, {first})) != "no"')
        pair = f'{first} == "none" || ( {compatible} )'
        unlocked = f'isitemunlocked({base} + " {att}")'
        fits = f'{unlocked} && ( {pair} )'
        choose = branch(first + ' != "none"', transfer(gun, None, att),
                        branch(bling, put("first", att) + "focusFirst;", transfer(gun, att, "none")))
        y = 143 + 26*i
        body.append(button("bw_fit_" + att, 34, y, 260, attachments[att], branch(fits, choose),
                           mount_focus(gun, att, attachments[att], pair)))
        body.append(label(225, y, 65, "Locked", ".29", MUTED, f"!{unlocked}"))
        body.append(label(225, y, 65, "Conflict", ".29", MUTED, f"{unlocked} && !( {pair} )"))
        body.append(label(327, 272, 267, "First    /    " + attachments[att], ".34", WHITE, first + f' == "{att}"'))
    return screen(name, "ATTACHMENTS", body, idle, footer="Bling allows a second compatible attachment.")


def eligible(key, reward):
    if key in PAID:
        return (f'( ( dvarint("bwk_prestige") == {PRESTIGE} && dvarint("bwk_{key}") ) || '
                f'( dvarint("bwu_prestige") == {PRESTIGE} && dvarint("bwu_{key}") ) )')
    return f"{RANK} + 1 >= {reward.unlock}"


POINTS = 'localvarint("bwPoints")'
SELECTED = [f'dvarstring("bwe_r{i}")' for i in range(3)]
COUNT = 'localvarint("bwCount")'


def refresh(choices):
    # Recalculate instead of incrementing a client balance. A pending
    # purchase already acknowledged by the server still counts only once.
    drop = "".join(f'setDvar "bwu_{key}" 0; ' for key in PAID)
    for n in range(11):
        drop += branch(f'{PRESTIGE} == {n}', f'setDvar "bwu_prestige" {n}; ')
    action = branch(f'dvarint("bwu_prestige") != {PRESTIGE}', drop)
    action += 'setLocalVarInt bwPoints 0; setLocalVarInt bwCount 0; '
    for level in career.POINTS:
        action += branch(f"{RANK} + 1 >= {level}", f"setLocalVarInt bwPoints ( {POINTS} + 1 ); ")
    for key in PAID:
        action += branch(eligible(key, choices[key]), f"setLocalVarInt bwPoints ( {POINTS} - 1 ); ")
    action += branch(f'{POINTS} < 0 || dvarint("bwk_invalid")', "setLocalVarInt bwPoints 0; ")
    for i, selected in enumerate(SELECTED):
        action += branch(f'{selected} != "none" && {selected} != ""',
                         f'setLocalVarInt bwCount ( {COUNT} + 1 ); ')
        for key, reward in choices.items():
            caption = f"{reward.cost} Pts" if reward.cost else f"{2*(i+1)} Pts"
            action += branch(f'{selected} == "{key}"', f'setLocalVarString bwAward{i} ( {reward.art} ); '
                             f'setLocalVarString bwPrice{i} "{caption}";')
    return child("bw_refresh", action)


def confirm_purchase(choices):
    buy = ""
    for key in PAID:
        r = choices[key]
        action = (f'setDvar "bwu_{key}" 1; ' +
                  branch(MATCHED, put("live", "buy_" + key) + 'open "bw_live"; '))
        buy += branch(f'dvarstring("bwe_buy") == "{key}" && !( {eligible(key, r)} )', action)
    accept = ('open "bw_refresh"; ' + branch(f"{POINTS} > 0", buy) +
              'open "bw_refresh"; close "self";')
    # Match the confirmation focus convention in Barracks. Cancel is
    # always the initial choice, including after navigating with a keyboard.
    body = [
        mw.art(-64, 0, 854, 164, "white", tint=".20 .20 .20 .45"),
        mw.words(-145, 3, 290, "UNLOCK KILLSTREAK", anchor=2, font=9, align=5),
        mw.words(-145, 28, 290, 'localvarstring("bwPayName")', anchor=2, font=9, color=mw.GOLD, expr=True),
        mw.words(-145, 53, 290, "Use 1 killstreak unlock point?", anchor=2),
        mw.words(-145, 75, 290, 'string(' + POINTS + ' - 1) + " unlock points left"',
                 anchor=2, expr=True, color=mw.DIM, show=f"{POINTS} > 0"),
        mw.row("bw_confirm", 116, "Unlock", accept, x=-145, width=298, anchor=2, align=4, inset=4,
               disabled=f"{POINTS} < 1", bar="ks_button_selection_bar"),
        mw.row("bw_cancel", 136, "Cancel", 'close "self";', x=-145, width=298, anchor=2, align=4,
               inset=4, bar="ks_button_selection_bar"),
    ]
    return mw.panel("bw_unlock", body, 8, 'open "bw_refresh";', top=122, focus='setFocus "bw_cancel";')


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
    return result + 'open "bw_refresh";'


def remove_reward(j):
    return "".join(copy_field(f"bwe_r{i}", f"bwe_r{i+1}") for i in range(j, 2)) + put("r2", "none")


def package(kind, choices, defaults):
    options = sorted(((k, v) for k, v in choices.items() if v.kind == kind), key=lambda row: row[1].cost)
    current = member(KEYS["x"], [k for k, _ in options])
    load = "".join(copy_field("bwe_r" + str(i), "bwe_" + f) for i, f in enumerate("xyz"))
    starter = "".join(put("r" + str(i), key) for i, key in enumerate(starter_lists()[kind]))
    preferred = "".join(put("r" + str(i), key) for i, key in enumerate(defaults))
    needed = max(choices[k].unlock for k in defaults)
    initial = branch(f"{RANK} + 1 >= {needed}", preferred, starter)
    for expr in SELECTED:
        for key, reward in options:
            if key in PAID or reward.unlock > 4:
                load += branch(f'{expr} == "{key}" && !( {eligible(key, reward)} )', initial)
    clear = "".join(put(f"r{i}", "none") for i in range(3)) + 'open "bw_refresh"; '
    opening = branch(current, load + 'open "bw_refresh"; ', clear)
    help_text = {
        "assault": "Death resets your pointstreak.",
        "support": "Your points carry over after death.",
        "specialist": "Perks at 2, 4 and 6. Specialist Bonus at 8.",
    }
    specialist = kind == "specialist"
    descriptions = {
        "fastreload": "Reload weapons faster.", "coldblooded": "Avoid detection by enemy support.",
        "bulletaccuracy": "Improve accuracy from the hip.", "marathon": "Sprint without tiring.",
        "lightweight": "Move faster.", "scavenger": "Resupply from fallen players.",
        "detectexplosive": "Spot enemy explosives.", "heartbreaker": "Stay off heartbeat sensors.",
        "bulletdamage": "Increase bullet damage.", "extendedmelee": "Increase melee range.",
    }
    body = [
        mw.art(-64, 0, 854, 344, "white", tint=".15 .15 .15 .43"),
        mw.words(0, -31, 373, "KILLSTREAK REWARDS", font=9, scale=".45", h=27),
        mw.words(-302, -31, 300, kind.upper(), anchor=3, align=6, font=9, scale=".45", h=27),
        mw.row("bw_clear", 2, "^3F1 ^7- Clear " + ("Perks" if specialist else "Killstreaks"),
               clear, inset=-22, width=254),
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
    for i, (k, r) in enumerate(options):
        allowed = eligible(k, r)
        active = " || ".join(f'{v} == "{k}"' for v in SELECTED)
        y = 30 + 20*i
        cost = f"{r.cost} Points" if r.cost else "Specialist Perk"
        focus = (f'setLocalVarString bwAwardName "{r.name}"; setLocalVarString bwAwardIcon ( {r.art} ); '
                 f'setLocalVarString bwAwardCost "{cost}"; setLocalVarString bwAwardInfo "{descriptions.get(k, r.description)}"; ')
        locked = ""
        if k in PAID:
            locked = branch(f"{POINTS} > 0", put("buy", k) +
                            f'setLocalVarString bwPayName "{r.name}"; open "bw_unlock";')
            tip = 'setLocalVarString bwAwardCost "Unlock for 1 point"; '
        else:
            tip = f'setLocalVarString bwAwardCost "Unlocked at level {r.unlock}"; '
        focus += branch(f"!( {allowed} )", tip)
        action = branch(allowed, choose_reward(k, choices), locked)
        body += [
            mw.art(0, y, 18, 18, "ks_button_check_bg", tint="0 0 0 .84"),
            mw.row("bw_offer_" + k, y, r.name, action, focus, x=-64, width=270, inset=-18,
                   bar="ks_button_selection_bar", extra=(
                       f'exp forecolor r ( .62 + .38 * ( {allowed} ) ) '
                       f'exp forecolor g ( .56 + .44 * ( {allowed} ) ) '
                       f'exp forecolor b ( .56 + .44 * ( {allowed} ) )')),
            mw.art(0, y, 18, 18, "ks_button_check_locked", show=f"!( {allowed} )"),
            mw.art(0, y, 18, 18, "ks_button_check_fg", show=active),
        ]
        if r.cost:
            body.append(mw.words(24, y, 52, f"{r.cost} Pts", color=mw.DIM))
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
    save = "".join(copy_field("bwe_" + f, "bwe_r" + str(i)) for i, f in enumerate("xyz")) + preview_badges(choices)
    body += [
        mw.words(-314, 244, 306, f'string({COUNT}) + "/3 SELECTED"', anchor=3,
                 font=9, align=5, scale=".49", h=30, color=".88 .88 .88", expr=True),
        mw.row("bw_use", 282, "Apply Package", save + 'close "self";', x=-286, width=250, anchor=3,
               align=5, bar="popup_button_selection_bar", disabled=f'{COUNT} != 3'),
        mw.row("bw_defaults", 305, "Suggested Rewards", initial + 'open "bw_refresh";',
               x=-286, width=250, anchor=3, align=5, bar="popup_button_selection_bar", color=mw.DIM),
        mw.back(348),
    ]
    return mw.panel("bw_" + kind, body, 17, opening, focus=f'setFocus "bw_offer_{options[0][0]}";',
                    top=46, extra=f'fullscreen 1 execKeyInt 167 {{ {clear} }}', bounds=False)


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
    return child("bw_sync", actions + put("select", "0"))


def packet(labels, attachments, choices):
    # An automatic transfer must never retarget an open class editor.
    slot = 'localvarint("bwPacketSlot")'
    actions = ""
    for f in ORDER:
        if f in "ps":
            options = [k for k in labels if (f == "s") == (k in SECONDARY)]
        elif f in "xyz":
            options = list(choices)
        else:
            options = [k for k in attachments if k != "none"]
        field = saved(f, slot)
        empty = field + ' == "none"'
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
    pending_buy = branch(f'dvarint("bwu_prestige") == {PRESTIGE}', buys)
    return child("bw_packet", 'setLocalVarInt bwPacketSlot ( dvarint("bwa_pull") ); ' + address +
                 branch('dvarint("bwa_scan")', pending) + pending_buy +
                 branch(check, actions + 'scriptMenuResponse "apply";', 'scriptMenuResponse "empty";'))


def live():
    return child("bw_live", "".join(branch(f'dvarstring("bwe_live") == "{k}"', f'scriptMenuResponse "{k}";')
                                    for k in ("weapons", "packages", "rewards", *("buy_" + key for key in PAID))))


def hook_item(key, place, title, action, test):
    return (f'itemDef {{ name "bw_{key}" {place} type 1 textfont 3 textalign 4 textalignx 9 '
            f'textscale .365 style 1 background "menu_button_selection_bar" backcolor .09 .12 .08 .96 '
            f'forecolor .88 .98 .64 1 text "{title}" visible when ( {test} ) '
            f'onFocus {{ play "mouse_over"; setItemColor self backcolor 0 0 0 1; }} '
            f'leaveFocus {{ setItemColor self backcolor .09 .12 .08 .96; }} '
            f'action {{ play "mouse_click"; {action} }} }}')


def category_links():
    # Keep one editor below the picker. Attaching a sight or backing out
    # returns to the same custom slot for the normal save/cancel decision.
    result = ""
    for key, (y, title, _) in CATEGORY_LINKS.items():
        action = open_editor('localvarint("classIndex")') + f' open "bw_extra_{key}";'
        shortcut = hook_item("more_" + key, f"rect 0 {y} 271 20 1 1", title + "    >", action,
                             'isitemunlocked("cac")')
        size = y + 24
        result += (f'#define onEsc exp rect h ( {size} ) {shortcut} onESC\n'
                   f'#include "ui_mp/popup_cac_{key}.menu"\n#undef onEsc\n#undef ITEMNUM\n')
        # emz_macros.inc has no include guard on either IW4x build.
        for macro in ("CAC_PRIMARY_WEAPON", "CAC_SECONDARY_WEAPON", "CAC_SECONDARY_WEAPON_W_GOLD",
                      "CLASS_FOCUS", "CLASS_FOCUS_SECONDARY"):
            result += f"#undef {macro}\n"
    return result


def lobby_buttons():
    picker = hook_item("lobby", "rect 64 0 216 22 1 1 exp rect y ( CALCULATED_HEIGHT + 1 )",
                       "Arsenal & Strike Packages", 'open "bw_loadouts";', 'isitemunlocked("cac")')
    direct = hook_item("primary", "rect 0 126 271 22 1 1", "Arsenal & Strike Packages",
                       open_editor('localvarint("classIndex")'), 'isitemunlocked("cac")')
    return (f'#define onESC exp rect h ( CALCULATED_HEIGHT + 24 ) {picker} onEsc\n#define focusFirst setFocus "cac_customclass1"\n'
            '#include "ui_mp/cac_popup.menu"\n#undef onESC\n#undef focusFirst\n'
            f'#define onEsc exp rect h ( 150 ) {direct} onESC\n#include "ui_mp/popup_cac_weapon_primary.menu"\n#undef onEsc\n')


def class_summary(labels, choices):
    """Show the effective kit while the original Change Class list has focus.

    The native menu has fifteen 20-unit custom rows ending at y=428. Use
    its empty lower-left margin, anchored like those rows. Individual
    conditions look up the focused slot, never the last slot edited.
    """
    slot = 'localvarint("classIndex")'
    focus = 'dvarint("bwa_connected") && localvarbool("bwCustomSlot")'
    items = []

    def selected(f, keys, fallback=False):
        return preview(f, keys, fallback).replace(SLOT, slot)

    def column(x, width, value, test, *, expr=False, heading=False):
        text = f"exp text ( {value} )" if expr else f'text "{value}"'
        y, scale, color = (434, ".275", ACCENT) if heading else (451, ".32", WHITE)
        items.append(f'itemDef {{ rect {x} {y} {width} 19 1 1 decoration textalign 4 '
                     f'textfont 3 textscale {scale} forecolor {color} 1 '
                     f'visible when ( {focus} && {test} ) {text} }}')

    items.append(f'itemDef {{ rect 3 432 349 42 1 1 decoration style 1 backcolor .03 .04 .035 .94 '
                 f'visible when ( {focus} ) }}')
    for num, (field, x, width, title) in enumerate((("p", 11, 120, "PRIMARY"), ("s", 135, 117, "SECONDARY"))):
        column(x, width, title, "1", heading=True)
        if field == "s":
            column(x, width, "One Man Army", blocked(field, slot))
        base = f'getplayerdata("customClasses", {slot}, "weaponSetups", {num}, "weapon")'
        column(x, width, f'"@" + tablelookup("mp/statstable.csv", 4, {base}, 3)',
               selected(field, ["none"], True), expr=True)
        for key, name in labels.items():
            if (key in SECONDARY) == bool(num):
                column(x, width, name, selected(field, [key]))
    column(255, 92, "PACKAGE", "1", heading=True)
    column(255, 92, "Classic MW2", selected("x", ["none"], True))
    for kind in ("assault", "support", "specialist"):
        column(255, 92, kind.title(), selected("x", [k for k, v in choices.items() if v.kind == kind]))
    return items


def match_preview(labels):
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
        allowed = [key for key in labels if (key in SECONDARY) == (gun == "s")]
        read += f'setLocalVarString bwReadGun ( {field(gun)} ); '
        key = 'localvarstring("bwReadGun")'
        active = f'{key} != "" && {key} != "none"'
        if gun == "s":
            active = f'!( {blocked(gun, slot)} ) && ( {active} )'
        apply = f'setLocalVarString "{name}" ( {key} ); '
        for entry in allowed:
            if parent(entry) != entry:
                apply += branch(f'{key} == "{entry}"', f'setLocalVarString "{name}" "{parent(entry)}";')
        apply += f'setLocalVarString "{name}Attachment" ( {field(first)} ); '
        apply += branch(blocked(second, slot), f'setLocalVarString "{name}Attachment2" "none";',
                        f'setLocalVarString "{name}Attachment2" ( {field(second)} );')
        read += branch(active, apply)
    return branch('dvarint("bwa_connected")', read)


def extra_rows():
    """Expose saved overlays for slots the stock editor has never opened."""
    rows = []
    for n, prestige in enumerate(CLASSES):
        def changed(prefix):
            return "( " + " || ".join(
                f'( dvarstring("{prefix}_{f}{n}") != "" && dvarstring("{prefix}_{f}{n}") != "none" )'
                for f in "psx") + " )"

        dirty = f'dvarint("bwa_dirty{n}")'
        active = (f'dvarint("bwa_connected") && isitemunlocked("cac") && getplayerdata("prestige") >= {prestige}'
                  f' && !getplayerdata("customClasses", {n}, "inUse") && '
                  f'( ( {dirty} && {changed("bwa")} ) || ( !{dirty} && {changed("bwh")} ) )')
        rows.append(
            f'itemDef {{ name "bw_unused_{n}" group "mw2_button" rect -64 {128 + n*20} 336 20 1 1 '
            f'type 1 textfont 3 textalign 6 textalignx -60 textscale .375 style 1 '
            f'background "menu_button_selection_bar" backcolor 0 0 0 0 forecolor 1 1 1 1 {visible(active)} '
            f'exp text ( getplayerdata("customClasses", {n}, "name") ) '
            f'onFocus {{ play "mouse_over"; setItemColor self backcolor 0 0 0 1; '
            f'setlocalvarbool bwCustomSlot 1; setlocalvarint bwReadStep 2; setlocalvarint classIndex {n}; '
            f'{extra_preview()} }} leaveFocus {{ setItemColor self backcolor 0 0 0 0; }} '
            f'action {{ play "mouse_click"; scriptMenuResponse "custom{n+1}"; close "self"; }} }}')
    return rows


def extra_preview():
    # The hidden stock row cannot fill in the preview. Read its ordinary
    # class fields first so switching focus also restores unchanged slots.
    base = 'getplayerdata("customClasses", localvarint("classIndex"), '
    fields = {"ClassName": '"name"', "Equipment": '"perks", 0', "OffhandSecondary": '"specialGrenade"',
              "DeathStreak": '"perks", 4'}
    for n in range(1, 4):
        fields["Perk" + str(n)] = f'"perks", {n}'
    for n, title in enumerate(("Primary", "Secondary")):
        for field, read in (("", '"weapon"'), ("Attachment", '"attachment", 0'),
                            ("Attachment2", '"attachment", 1'), ("Camo", '"camo"')):
            fields[title + field] = f'"weaponSetups", {n}, {read}'
    data = "".join(f'setLocalVarString "loadout{k}" ( {base}{v}) ); ' for k, v in fields.items())
    data += "".join(branch(f'localvarstring("loadout{title}Attachment2") == ""',
                           f'setLocalVarString "loadout{title}Attachment2" "none";')
                    for title in ("Primary", "Secondary"))
    return data


def match_buttons(labels, choices):
    # Leave all original class actions intact. The server requests the
    # preset before forwarding the class response to the original handler.
    # Keep both buttons below the last stock perk preview at y=412.
    edit = hook_item("choose", "rect -266 -55 248 21 3 3", "Class arsenal & packages",
                     'open "bw_loadouts";', 'dvarint("bwa_connected") && isitemunlocked("cac")')
    quick = hook_item("quick_rewards", "rect -266 -31 248 21 3 3", "Ready rewards",
                      put("live", "rewards") + 'open "bw_live";', 'dvarint("bwa_playing")')
    # The stock default rows set the focus position. Only custom rows
    # then set classIndex. Track that distinction without changing any
    # playerdata, menu responses or button actions. Each native custom row
    # has two attachment checks. The counter resets on every new focus.
    extras = class_summary(labels, choices) + extra_rows()
    parts = {f"BW_SUMMARY_{i}": item for i, item in enumerate(extras)}
    macros = "".join(f"#define {key} {item}\n" for key, item in parts.items())
    cleanup = "".join(f"#undef {key}\n" for key in parts)
    return (macros + f'#define onEsc {edit} {quick} {" ".join(parts)} onESC\n'
            '#define setLocalVarFloat setLocalVarBool bwCustomSlot 0; setlocalvarint bwReadStep 0; setlocalvarfloat\n'
            '#define setLocalVarInt setLocalVarBool bwCustomSlot 1; setlocalvarint bwReadStep 2; setlocalvarint\n'
            '#define if if ( localvarint("bwReadStep") > 0 ) { '
            'setlocalvarint bwReadStep ( localvarint("bwReadStep") - 1 ); '
            'if ( localvarint("bwReadStep") == 0 ) { ' + match_preview(labels) + ' } } if\n'
            '#define focusfirst setFocus "class_choose_1"\n'
            '#include "ui_mp/scriptmenus/changeclass.menu"\n'
            '#undef onEsc\n#undef focusfirst\n'
            # The One Man Army switcher has the same class rows, but no
            # editing or reward controls. Preserve its native item actions.
            f'#define onEsc {" ".join(parts)} onESC\n'
            '#include "ui_mp/scriptmenus/onemanarmy.menu"\n'
            '#undef onEsc\n#undef if\n#undef setLocalVarFloat\n#undef setLocalVarInt\n' + cleanup)


def files():
    guns, names, att, levels, choices, defaults = catalog()
    front = class_picker(names, choices) + editor(names, att, choices)
    for title, keys in guns.items():
        front += weapons(title, keys, names, levels)
    for key, (_, caption, group) in CATEGORY_LINKS.items():
        front += weapons("extra_" + key, group, names, levels, caption)
    for name, keys, options in mount_groups():
        if options:
            front += mounts(name, keys[0], options, att)
    front += refresh(choices) + confirm_purchase(choices)
    for kind, selection in defaults.items():
        front += package(kind, choices, selection)
    return {path: (HEADER + data).encode("ascii") for path, data in (
        (FRONT, front + lobby_buttons() + "#undef ITEMNUM\n" + category_links()), (MATCH, match_buttons(names, choices)),
        (SYNC, sync(names, att, choices)), (PACKET, packet(names, att, choices)), (LIVE, live()),
    )}
