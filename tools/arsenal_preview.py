"""Local class-preview rows for IW4x. These never enter the numeric weapon list."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import NamedTuple
import re
import zipfile

import arsenal_scroll

from arsenal_profiles import PROFILES, profile_options
from career import MOUNTS

TABLE = "mp/statstable.csv"
TEXT = "localizedstrings/bw_arms.str"
FILES = {TABLE, TEXT}
SUPPORTED = "d27d9b698d0e34ab31f723512527f49712767a025f562e329fb7dc7a27319d13"
POPUP = "ui_mp/emz_macros.inc"
POPUP_SHA = "5fab46de1bf52f1d1ee3cbcdb6575773447cf7ab9326271ddb0eb3e8b75e322d"


BACKGROUND = "ui_mp/popup_cac_background.inc"
BACKGROUND_SHA = "8f09b5c7ec77dc3c0c86e36f11d8d3a05fbf0fa35ef3b8accee1162f588d492a"


def background(data):
    """Anchor complete popup layers to the screen, keeping button geometry."""
    if hashlib.sha256(data).hexdigest() != BACKGROUND_SHA:
        raise ValueError("Unrecognized IW4x popup background. Check local changes before updating.")
    # IW4 horizontal placement 4 uses a 640-unit screen regardless of aspect.
    # Retain the source heights, tint, stencil, mirror and animation phase.
    targets = {
        (-918, 1708): (-640, 1280),
        (-64, 854): (0, 640),
        (-64, 1708): (0, 1280),
        (-64, -1708): (0, -1280),
        (-96, 32): (-32, 32),
        (790, 32): (640, 32),
    }

    def resize(m):
        src = int(m[1]), int(m[3])
        if src not in targets:
            return m[0]
        x, width = targets[src]
        return f"rect {x} {m[2]} {width} {m[4]} 4 1"

    text = data.decode("ascii")
    text = re.sub(r"rect (-?\d+) (-?\d+) (-?\d+) (-?\d+) 1 1", resize, text)
    text = text.replace(" 854 )", " 640 )")
    if text.count(" 4 1") != 17 or "854" in text:
        raise ValueError("Unexpected popup layer geometry")
    return text.rstrip().encode("ascii")


TEAM_MENU = "ui_mp/scriptmenus/team_marinesopfor.menu"
TEAM_SHA = "e34076f3345353c52dcf8e72a4f824b10665d40d59c3b1dcd4a751283a788713"
CLASS_MENU = "ui_mp/scriptmenus/changeclass.menu"
CLASS_SHA = "4c45226ba75ed4c07cfb345f5b8a614b77a4a520532290f8b5a407a076b8c80b"
ONE_MENU = "ui_mp/scriptmenus/onemanarmy.menu"
ONE_SHA = "ecce66c59504a730496377f6d3acc3215ffb8b9a58a35996806ca7536acbaf6b"


LOBBY = "ui_mp/cac_popup.menu"
LOBBY_SHA = "e1f029b3ca4020df19d9ac2cbf639550d90c71f763f426a41757e484c361e3ca"


def class_defaults():
    # IW4 has ten localized slot names. The five further IW4x slots can
    # start without a name. Reuse the localized prefix and first digit.
    data = ['setlocalvarstring bwSlotTitle0 "";']
    for number in range(1, 16):
        base = number if number <= 10 else 1
        tail = f' + "{number % 10}"' if number > 10 else ""
        data.append(f'setlocalvarstring bwSlotTitle{number} ( locstring("@CLASS_SLOT{base}"){tail} );')
    return " ".join(data)


def class_name(slot):
    # Evaluate the real name on every draw so a rename is visible at once.
    saved = f'getplayerdata("customClasses", {slot}, "name")'
    key = f'( {slot} + 1 ) * int( {saved} == "" )'
    return f'{saved} + localvarstring("bwSlotTitle" + string( {key} ))'


def name_rows(raw, filename):
    # Expand only pinned local sources. Class selection is read-only.
    pattern = rb'getplayerdata\( "customClasses" , (itemNum|index|\d+|localvarint\( "classIndex" \)) , "name" \)'
    data, count = re.subn(pattern, lambda m: class_name(m[1].decode("ascii").replace(" ", "")).encode("ascii"), raw)
    if count != {LOBBY: 2, CLASS_MENU: 2, ONE_MENU: 30}[filename]:
        raise ValueError(f"Unexpected class names in {filename}")
    opening = class_defaults().encode("ascii")
    if filename == LOBBY:
        # The native editor reads the title straight from the profile.
        # Initialize a missing title only when its owner opens that exact
        # slot for editing. No name changes on hover, Back or class choice.
        launch = b'open "menu_cac_assault";'
        if data.count(launch) != 1:
            raise ValueError("Missing native Create a Class action")
        fill = (b'if ( getplayerdata( "customClasses", itemNum, "name" ) == "" ) { '
                b'setlocalvarstring bwEmptySlot ( localvarstring("bwSlotTitle" + string( itemNum + 1 )) ); '
                b'setPlayerData( "customClasses", itemNum, "name", "localVarString" ( "bwEmptySlot" ) ); } ')
        data = data.replace(launch, fill + launch + b' open "bw_editor_preview";')
    if filename == ONE_MENU:
        return data.replace(b"onRequestClose", b"onOpen { " + opening + b" }\n\t\tonRequestClose", 1)
    return re.sub(rb"onOpen\s*\{", lambda m: m[0] + b" " + opening, data, count=1)


def match_focus(raw):
    """Focus the owner's accepted slot, including between lives in Search."""
    # The stock macro assigns the same item name to all fifteen rows.
    # Its second parameter already contains the unique stock response.
    if raw.count(b'name "class_custom"') != 1 or raw.count(b"focusfirst;") != 1:
        raise ValueError("Unexpected change-class focus or names")
    raw = raw.replace(b'name "class_custom"', b'name classname')
    choice = 'dvarstring("bwa_focus")'
    focus = ['setlocalvarbool bwFocused 0;']
    for i, gate in enumerate((None, None, None, "sniper", "demolitions")):
        condition = f'{choice} == "class{i}"'
        if gate:
            condition += f' && isitemunlocked("{gate}")'
        focus.append(f'if ( {condition} ) {{ setFocus "class_choose_{i + 1}"; setlocalvarbool bwFocused 1; }}')
    for slot in range(15):
        name = f"custom{slot + 1}"
        focus.append(f'if ( {choice} == "{name}" ) {{ '
                     f'if ( getplayerdata("customClasses", {slot}, "inUse") ) {{ setFocus "{name}"; }} '
                     f'else {{ setFocus "bw_unused_{slot}"; }} setlocalvarbool bwFocused 1; }}')
    focus.append('if ( !localvarbool("bwFocused") ) { focusfirst; }')
    return raw.replace(b"focusfirst;", b"\n\t\t\t".join(line.encode("ascii") for line in focus))


def class_rows(data, raw, filename, digest):
    if raw is None:
        return data
    include = f'#include "{filename}"'.encode("ascii")
    if hashlib.sha256(raw).hexdigest() != digest or data.count(include) != 1:
        raise ValueError(f"Unrecognized local class menu {filename}")
    if filename == CLASS_MENU:
        # The attachment hook is meaningful only on focus, after the
        # opening script has chosen a row. Do not expand it in onOpen.
        hooks = re.findall(rb"(?m)^#define if [^\n]+\n", data)
        if len(hooks) != 1 or b"bwReadStep" not in hooks[0]:
            raise ValueError("Missing or repeated attachment hook")
        data = data.replace(hooks[0], b"")
        if raw.count(b"onEsc") != 1:
            raise ValueError("Missing or repeated change-class escape handler")
        raw = match_focus(raw)
        raw = raw.replace(b"onEsc", b"\n" + hooks[0] + b"onEsc", 1)
    return data.replace(include, name_rows(screen_bounds(raw), filename))


def screen_bounds(data):
    """Align the top-level hit rectangle with the entire display."""
    before = b"rect 0 0 640 480 0 0"
    if before not in data:
        raise ValueError("Missing full screen bounds")
    return data.replace(before, b"rect 0 0 640 480 4 4", 1)


PAUSE = "ui_mp/scriptmenus/class.menu"
PAUSE_SHA = "cf82455f858891993649a2333ff48c032c18ef57a188bed3119c24b6f740815e"


class Source(NamedTuple):
    table: bytes
    popup: bytes
    backdrop: bytes | None = None
    pause: bytes | None = None
    classes: bytes | None = None
    switcher: bytes | None = None
    team: bytes | None = None
    lobby: bytes | None = None


WINDOW = 15
START = 'localvarint("bwGunTop")'


def row_window(index, rows=WINDOW):
    visible = f"{index} >= {START} && {index} < {START} + {rows}"
    position = f"exp rect y ( 4 + 20 * ( {index} - {START} ) )"
    return visible, position


def layers(data, source):
    if source is None or source.backdrop is None:
        return data
    layer = f'#include "{BACKGROUND}"'.encode("ascii")
    return data.replace(layer, background(source.backdrop))


def menu(front, source):
    """Keep local weapon macros, scroll their three layers as one row.

    A profile can have weaponNew, camoNew or attachmentNew set on a weapon
    whose new career requirement is higher. Do not clear any of those bits.
    Defer the New badge until the lock goes away. Apply this to this menu's
    private include only. Other users of the macros are untouched.
    """
    if source is None:
        # Without the local IW4x macros only the stock names exist.
        return re.sub(rb"BW_KEY_CAC_\w+\([^)]*\)", b"", front).replace(b"BW_HIT_CAC_", b"CAC_")
    front = layers(front, source)
    if source.lobby is not None:
        lobby = f'#include "{LOBBY}"'.encode("ascii")
        if hashlib.sha256(source.lobby).hexdigest() != LOBBY_SHA or front.count(lobby) != 1:
            raise ValueError("Unrecognized IW4x class chooser")
        front = front.replace(lobby, name_rows(source.lobby, LOBBY))
    include = f'#include "{POPUP}"'.encode("ascii")
    if front.count(include) != 1 or hashlib.sha256(source.popup).hexdigest() != POPUP_SHA:
        raise ValueError("Unrecognized IW4x weapon buttons. Check local changes before updating.")
    # The optional launcher category keeps the stock nine-row popup. The
    # local native button macros use the same height as their own menu.
    rows = 'localvarint("bwGunRows")' if b'name "popup_cac_rocket_secondary"' in front else WINDOW
    visible, position = (s.encode("ascii") for s in row_window("itemNum", rows))
    frame = rb"rect (?:-64|162) \(4 \+ \(itemNum\*20\)\) (?:336|40) 20 1 1"
    data, rects = re.subn(frame, lambda m: m[0] + b" " + position, source.popup)
    data, marks = re.subn(rb'visible when \( ', b'visible when ( ' + visible + b' && ', data)
    data, buttons = re.subn(rb'(group "mw2_popup_button"[^{}]*?)visible 1',
                             lambda m: m[1]+b'visible when ( '+visible+b' )', data)
    pattern = rb'(?=\( getplayerdata\( "weaponNew")'
    data, badges = re.subn(pattern, rb'isitemunlocked( weaponArg ) && ', data)
    if (rects, marks, buttons, badges) != (9, 6, 3, 3):
        raise ValueError("Unexpected weapon button or badge count")
    return front.replace(include, arsenal_scroll.macros(data, visible.decode("ascii")))


def match(data, source, buttons, visible):
    """Expand pinned local match menus, preserving all stock actions."""
    if source is None or source.pause is None:
        return data
    data = class_rows(data, source.classes, CLASS_MENU, CLASS_SHA)
    data = class_rows(data, source.switcher, ONE_MENU, ONE_SHA)
    if source.team is not None:
        if hashlib.sha256(source.team).hexdigest() != TEAM_SHA:
            raise ValueError("Unrecognized IW4x team menu")
        data += b"\n" + screen_bounds(source.team)
    raw = source.pause
    if hashlib.sha256(raw).hexdigest() != PAUSE_SHA:
        raise ValueError("Unrecognized IW4x match menu. Check local changes before updating.")
    # Insert after the last interactive native row, before the two Back
    # variants. This preserves first focus, item order and escape handling.
    marker = b"\t\titemDef\n\t\t{\n\t\t\trect -64 -20 336 20 1 3"
    if raw.count(marker) != 2:
        raise ValueError("Missing native pause menu footer")
    head = b'name "class"'
    if raw.count(head) != 1:
        raise ValueError("Missing native pause menu name")
    updated = screen_bounds(raw).replace(head, head + f" visible when ( {visible} )".encode("ascii"), 1)
    return data + b"\n" + updated.replace(marker, buttons.encode("ascii") + b"\n" + marker, 1)


def matching(sources):
    if not sources or len(set(sources)) != 1:
        raise ValueError("Missing or inconsistent client/server preview table")
    return sources[0]


def read(paths):
    sources = []
    for path in paths:
        if not path.is_file():
            continue
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if TABLE not in names and POPUP not in names:
                sources.append(None)
                continue
            if any(names.count(ref) != 1 or archive.getinfo(ref).file_size > 250_000 for ref in (TABLE, POPUP)):
                raise ValueError("Invalid IW4x preview table or class buttons")
            canvas = None
            if BACKGROUND in names:
                if names.count(BACKGROUND) != 1 or archive.getinfo(BACKGROUND).file_size > 32_000:
                    raise ValueError("Invalid IW4x background")
                canvas = archive.read(BACKGROUND)
            pause = None
            if PAUSE in names:
                if names.count(PAUSE) != 1 or archive.getinfo(PAUSE).file_size > 32_000:
                    raise ValueError("Invalid IW4x pause menu")
                pause = archive.read(PAUSE)
            match_menus = []
            for name in (CLASS_MENU, ONE_MENU, TEAM_MENU, LOBBY):
                if names.count(name) > 1 or name in names and archive.getinfo(name).file_size > 120_000:
                    raise ValueError("Invalid IW4x class menus")
                match_menus.append(archive.read(name) if name in names else None)
            sources.append(Source(archive.read(TABLE), archive.read(POPUP), canvas, pause, *match_menus))
    return matching(sources)


def local(root: Path) -> Source:
    value = read([root / name for name in MOUNTS])
    if not value:
        raise ValueError("No IW4x weapon table")
    return value


def preview_key(key):
    return "bw_view_" + key


def ratings(info):
    """Five class-card bars on IW4's 0..100 scale. These are UI estimates.

    Use the actual recoil coefficient, damage endpoints, falloff, shot
    interval and move scale. Pistol and machine-pistol bars compare against
    their own class. Movement uses the game's narrow range of multipliers.
    """
    pistol = info.platform in {"usp", "beretta", "coltanaconda"}
    machine_pistol = info.platform in {"tmp", "glock", "beretta393"}
    stability = 130 - 60 * info.kick
    power = 1.65 * info.near + 1.5 * info.far - 39
    reach = (info.range_start + info.range_end) / 40
    cadence = 6000 / info.interval - 6
    mobility = 66 + (info.speed - .95) * 680
    if info.platform == "spas12":
        # Per pellet damage and a pump cycle give different scales.
        power = info.near * 2.26
        cadence = 29000 / (info.interval + info.cycle_ms)
        mobility -= 21
    elif info.platform == "cheytac":
        # Reticle precision before the shot and the complete bolt cycle.
        stability = 107 - 9 * info.kick
        power = info.near * 1.4
        cadence = 22000 / (info.interval + info.cycle_ms)
    elif info.platform in {"barrett", "wa2000"}:
        stability = 108 - 12 * info.kick
        power = info.near * 1.35
        reach = (info.range_start + info.range_end) / 75
        cadence = 8900 / info.interval
    elif info.view == "bw_executioner":
        power = info.near * 3.65
        reach = (info.range_start + info.range_end) / 39
        stability -= 7
    elif pistol:
        stability -= 10
        power -= 30
        reach *= 1.4
        cadence *= 1.8
    elif machine_pistol:
        power += 23
        reach *= 1.35
    if pistol or machine_pistol:
        mobility -= 50
    return tuple(str(min(100, max(1, round(n)))) for n in (stability, power, reach, cadence, mobility))


def files(source):
    if source is None:
        return {}
    base = source.table
    if hashlib.sha256(base).hexdigest() != SUPPORTED:
        raise ValueError("Unrecognized IW4x weapon table. Check local changes before updating.")
    original = base.decode("ascii").splitlines()
    parents = {line.split(",")[4]: line.split(",") for line in original[1:]}
    additions = []
    text = ['VERSION "1"']
    for key, weapon in PROFILES.items():
        name = preview_key(key)
        if name in parents or not re.fullmatch(r"[a-z0-9_]+", name):
            raise ValueError("Duplicate or invalid class preview key")
        if not re.fullmatch(r"[a-zA-Z0-9. -]+", weapon.label):
            raise ValueError("Unsafe preview label")
        # No numeric id, no challenge reference, no "weapon_" type. The
        # server and class code continue to see the original 0..149 slots.
        # The Bling preview reads columns 11 and 12 for mount visibility.
        parent = parents[weapon.platform]
        label = "BW_WEAPON_" + key.upper()
        art = "card_" + weapon.view if weapon.view.startswith("bw_") else parent[6]
        added = [""] * 27
        added[0], added[2], added[3], added[4], added[6] = name, "preview", label, name, art
        options = profile_options(weapon)
        added[11:11+len(options)] = options
        # Mutually exclusive row markers share a material expression. Only
        # our preview rows use these columns. Leave stock item rows intact.
        added[7:9] = ["specialty_locked", "specialty_new"]
        added[22:27] = ratings(weapon)
        additions.append(",".join(added))
        text.extend([f'REFERENCE "{label}"', f'LANG_ENGLISH "{weapon.label}"'])
    newline = b"\r\n" if b"\r\n" in base else b"\n"
    suffix = newline.join(row.encode("ascii") for row in additions) + newline
    return {TABLE: base + (b"" if base.endswith(b"\n") else newline) + suffix,
            TEXT: ("\n".join([*text, "ENDMARKER"]) + "\n").encode("ascii")}
