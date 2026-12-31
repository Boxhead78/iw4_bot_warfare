"""Generate the regular class and reward pages from the selected roster."""

from contextlib import contextmanager
from dataclasses import replace
import hashlib
import re
from zipfile import ZipFile

import arsenal_menu as menu
import arsenal_preview as preview
import arsenal_profiles as profiles
import arsenal_secondaries as special
import career
import classic_barracks
import classic_room
import classic_rules as rules
import match_menu

HOME = "ui_mp/main_text.menu"
PRIMARY = "ui_mp/popup_cac_weapon_primary.menu"
BARRACKS = "ui_mp/menu_online_barracks.menu"
ROOM_BARRACKS = "ui_mp/scriptmenus/bw_barracks.menu"
ROOM_PLAYER = "ui_mp/scriptmenus/bw_player.menu"
ROOM_TEMPLATE = "ui_mp/menu_xboxlive_lobby.menu"
SOURCES = {
    HOME: "b6d6276258e914c8aafc503eb17d82549b151a8d07e8c9bbaa9cf892cf1272c8",
    PRIMARY: special.SHIELD_SHA,
    "ui_mp/menu_online_barracks.menu": "1b533ab3b14ae013369e7ab6eb42aa5a0d4922c9941fb32f513363b6d8f3e35b",
    "ui_mp/createserver.menu": "8e6253e2769d8559b2df597a95ac0056651b2d88528c00bcf8580b2fff7ca857",
    "ui_mp/menu_xboxlive_lobby.menu": "1240721c0eb3f4eb2a64e178de846f5568944aba35272dbc75f060cfffc9fdbc",
}


def mounted_pages(root):
    """Derive overrides from the local IW4x menus. Leave the base IWD alone."""
    pages = {}
    for path in (root / name for name in preview.MOUNTS):
        if not path.is_file():
            continue
        with ZipFile(path) as source:
            for name, expected in SOURCES.items():
                if source.namelist().count(name) != 1 or source.getinfo(name).file_size > 250_000:
                    raise ValueError(f"Invalid local menu {name}")
                pages[name] = source.read(name)
                if hashlib.sha256(pages[name]).hexdigest() != expected:
                    raise ValueError(f"Check local IW4x menu before adapting {name}")
    if not pages:
        raise ValueError("Missing local IW4x menus")
    # The same ticker is declared separately on each main menu page.
    for key in pages.keys() - {PRIMARY}:
        pages[key] = b"".join(line for line in pages[key].splitlines(keepends=True)
                              if b"ITEM_NEWSTICKER_VIS(" not in line)
    # Keep the native Quit action, key order and separator together.
    home = b"".join(line for line in pages[HOME].splitlines(keepends=True) if b"visitWebsite" not in line)
    home = home.replace(b'#include "ui_mp/bg.inc"', b'#define HIDE_MOD\n#include "ui_mp/bg.inc"')
    pages[HOME] = home.replace(b"LINE_VIS(12,", b"LINE_VIS(11,").replace(
        b"BUTTON_VIS(12, button_12,", b"BUTTON_VIS(11, button_11,")

    # The full roster used a second shield picker. In Classic the category
    # itself is the equip button. Read this slot before clearing its primary
    # overlay, preserving the secondary and the complete stock shield action.
    shield = pages[PRIMARY]
    start = shield.index(b'play "mouse_click";', shield.index(b'"@MENU_RIOT_SHIELD_CAPS"'))
    after = start + len(b'play "mouse_click";')
    reset = (b' setLocalVarInt bwSlot ( localvarint("classIndex") ); open "bw_stage"; '
             b'if ( dvarstring("bwe_p") != "none" && dvarstring("bwe_p") != "" ) '
             b'{ open "bw_reset_p"; }')
    pages[PRIMARY] = shield[:after] + reset + shield[after:]
    return pages


@contextmanager
def configuration():
    # Keep the lab catalog intact, including its consistency checks. Scope
    # the projection to one build pass, even if a local IW4x macro changed.
    guns, names, att, levels, offers, _ = menu.catalog(secondaries=(*rules.SIDES, "knife2"))
    names = {k: v for k, v in names.items() if k in rules.RANKS or k == "knife2"}
    guns = {k: [g for g in row if g in names] for k, row in guns.items()}
    active = {k: row for k, row in profiles.PROFILES.items() if k in names}
    for key in rules.TIERS:
        # Metadata only. The weapon definitions come from the mounted gun.
        active[key] = replace(profiles.PROFILES["famasauto"], platform=key, view="",
                              label=names[key], single=key == "dragunov")
    levels = {k: rules.RANKS[k] for k in (*active, *rules.SIDES)}
    levels["knife2"] = rules.RANKS["ballistic"]
    choices = {k: replace(offers[k], kind="assault", cost=price, unlock=4)
               for k, price in rules.KILLS.items()}
    defaults = {"assault": list(rules.FREE)}
    categories = {}
    for family, (base, extra) in menu.CATEGORIES.items():
        native = [k for k in base.split() if k in rules.RANKS and k not in active]
        added = [k for k in (base + " " + extra).split() if k in active]
        categories[family] = (" ".join(native), " ".join(added))
    original = []

    def set_value(module, key, value):
        original.append((module, key, getattr(module, key)))
        setattr(module, key, value)

    try:
        set_value(menu, "CLASSIC", rules)
        set_value(menu, "CATEGORIES", categories)
        set_value(menu, "PAID", list(rules.PAID))
        set_value(career, "POINTS", rules.TOKENS)
        set_value(career, "LEVELS", rules.RANKS)
        set_value(profiles, "PROFILES", active)
        set_value(menu, "catalog", lambda **kw: (guns, names, att, levels, choices, defaults))
        yield names
    finally:
        for module, key, value in reversed(original):
            setattr(module, key, value)


def captions(data):
    for old, new in (
        (b"Strike Packages", b"Killstreak Rewards"), (b"STRIKE PACKAGES", b"KILLSTREAK REWARDS"),
        (b"Apply Package", b"Apply"), (b'"ASSAULT"', b'""'), (b'"Assault"', b'"Killstreaks"'),
        (b"Death resets your pointstreak.", b"Your killstreak resets on death."),
        (b" Pts", b" Kills"),
    ):
        data = data.replace(old, new)
    return re.sub(rb'(\d+) Points"', rb'\1 Kills"', data)


def stock_actions(front):
    """Drop only the replaced slot's variant when MW2 commits a weapon."""
    # The visible stock macro and both actions of its scroll proxy contain
    # the same assignment. The gold pistol uses a second secondary macro.
    # Leave focus, the New badge, locks and the other slot alone.
    for slot, key, expected in ((0, "p", 3), (1, "s", 6)):
        commit = (f'setPlayerData( "customClasses" , localVarInt ( "classIndex" ) , '
                  f'"weaponSetups" , {slot} , "weapon" , weaponArg );').encode("ascii")
        if front.count(commit) != expected or b"#define setPlayerData" in front:
            raise ValueError(f"Unexpected native weapon actions in slot {slot}")
        field = menu.KEYS[key]
        reset = menu.branch(f'{field} != "none" && {field} != ""', f'open "bw_reset_{key}";')
        front = front.replace(commit, reset.encode("ascii") + commit)
    return front


def match_barracks(source):
    """Use the installed PC Barracks layout, without administrative stat edits in a match."""
    page = source.decode("latin1").replace("\r\n", "\n")
    first = page.index("MENU_CHOICE_HORIZONTAL_LINE(4)")
    end = page.index("MENU_ITEM_PLAYERCARD", first)
    if not all(page[first:end].count(f'open "{name}";') == 1
               for name in ("stats_reset", "stats_unlock", "prestige_reset1")):
        raise ValueError("Check the installed Barracks actions")
    page = (page[:first] + "MENU_CHOICE_HORIZONTAL_LINE(4)\n" +
            classic_room.prestige_progress() + "\n" + page[end:])
    page = page.replace('"menu_online_barracks"', '"bw_barracks"')
    page = re.sub(r'\bfullscreen[ \t]+1', 'fullscreen 0 popup', page)
    page = page.replace("MENU_PARTY_STATUS_STRING", "")
    return page.encode("latin1")


def files(root, awards):
    source = preview.local(root)
    if not source or not source.pause:
        raise ValueError("Install the IW4x menu assets before building")
    with configuration() as names:
        data = menu.files(secondaries=rules.SIDES)
        front = stock_actions(preview.menu(data[menu.FRONT], source))
        # Back from a weapon, attachment or perk must keep the ballot
        # suspended. Only leaving the outer picker hands focus back.
        close = b'close "cac_popup_preview";'
        if front.count(close) != 1:
            raise ValueError("Missing or ambiguous class picker close handler")
        data[menu.FRONT] = front.replace(close, close + b' ' + match_menu.LEAVE.encode("ascii"))
        data[menu.MATCH] = preview.match(data[menu.MATCH], source, menu.pause_buttons(),
                                        menu.pause_visible(labels=names))
        result = {k: captions(v) for k, v in data.items()}
        result.update(mounted_pages(root))
        result[ROOM_BARRACKS] = match_barracks(result[BARRACKS])
        result[ROOM_PLAYER] = classic_room.player()
        result[match_menu.PATH] = classic_room.menu(result[ROOM_TEMPLATE])
        result.update(classic_barracks.files(names, awards))
        page = classic_barracks.PAGE
        result[page] = preview.layers(result[page], source)
        return result
