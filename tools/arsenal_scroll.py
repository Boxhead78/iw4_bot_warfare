"""Use native IW4 list input without changing the player's key bindings.

IW4 discards wheel events over ordinary buttons. A listbox under the pointer
handles page/home/end before the menu and runs the same action as a click.
Keep the stock button as the hit target and route focus to a small listbox
outside the viewport. The menu then receives all six navigation keys. A
pointer click requires a matching hover. Return uses the focused row.
"""

import re

ROW = 'localvarint("bwListRow")'
HOVER = 'localvarint("bwListTarget")'
RESET = "setLocalVarInt bwListRow -1; setLocalVarInt bwListTarget -1; "
SHORT_RESET = ('setLocalVarInt bwShortPointer 0; setLocalVarInt bwShortRow -1; '
               'setLocalVarInt bwShortSoundAt 0; ')


def event(source, kind):
    head = re.search(r"\b" + kind + r"\s*\{", source)
    if not head:
        raise ValueError(f"Missing IW4 button handler {kind}")
    depth = 1
    for part in re.finditer(r'"[^"]*"|[{}]', source[head.end() :]):
        if part[0] == "{":
            depth += 1
        elif part[0] == "}":
            depth -= 1
        if not depth:
            start = head.end()
            return source[start : start + part.start()].strip(), source[: head.start()] + source[
                start + part.end() :
            ]
    raise ValueError(f"Unclosed IW4 handler {kind}")


def split(row, name, key, index, enabled, show, *, compact=False):
    """Move the original handlers together. The visible item keeps its style."""
    action, rest = event(row, "action")
    focus, rest = event(rest, "onFocus")
    leave, rest = event(rest, "leaveFocus")
    shortcuts = ""
    if "execKeyInt 168" in rest:
        detail, rest = event(rest, "execKeyInt 168")
        shortcuts = f"execKeyInt 168 {{ {detail} }} "
    if not rest.rstrip().endswith("}"):
        raise ValueError("Invalid IW4 button")
    rest = rest.rstrip()[:-1].rstrip()
    if compact:
        # A previous button may receive mouseExit after the new button
        # received mouseEnter. Do not clear the new pointer owner.
        over = 'localvarint("bwShortPointer")'
        enter = f"setLocalVarInt bwShortPointer {index + 1};"
        exit_row = f"if ( {over} == {index + 1} ) {{ setLocalVarInt bwShortPointer 0; }}"
        pointer = f"{over} > 0"
    else:
        # Wider native selection textures extend into the scroll column.
        # Keep text aligned, ending the hit zone one unit before that column.
        rest = rest.replace(" 336 20 1 1 ", " 266 20 1 1 ")
        rest = rest.replace(" 270 20 1 1 ", " 266 20 1 1 ").replace("textalignx -18 ", "textalignx -14 ")
        enter = f"setLocalVarInt bwListTarget {index};"
        pointer = f"{HOVER} == {index}"
        exit_row = f"if ( {pointer} ) {{ setLocalVarInt bwListTarget -1; }}"
    # The next wheel tick needs the new row even if moving artwork left a
    # stale hover bit. Keep page/arrow ownership and keyboard focus separate.
    refresh_hover = ""
    if not compact and (index == "itemNum" or index >= 0):
        refresh_hover = f"if ( {HOVER} >= 0 ) {{ {enter} }} "
    visual = (
        f"{rest} mouseEnter {{ {enter} }} "
        f"mouseExit {{ {exit_row} }} "
        f"onFocus {{ {refresh_hover}setFocus {key}; }} }}"
    )
    sound = 'play "mouse_over";'
    # Moving inside one visible button can transfer focus back to its
    # listbox on every mouse event. Refresh the preview every time, but
    # play the cue only for a new row. Keep the viewport of a longer
    # list underneath a compact popup intact.
    field = "bwShortRow" if compact else "bwListRow"
    remember = f" setLocalVarInt {field} {index};"
    if compact:
        cue = ('if ( milliseconds() >= localvarint("bwShortSoundAt") ) { '
               'setLocalVarInt bwShortSoundAt ( milliseconds() + 80 ); ' + sound + ' }')
    else:
        cue = sound
    focus = focus.replace(sound, f'if ( localvarint("{field}") != {index} ) {{ {cue} }}')
    focus = focus.replace("setItemColor self ", f"setItemColor {name} ")
    leave = leave.replace("setItemColor self ", f"setItemColor {name} ")
    click = f"if ( {enabled} ) {{ {action} }}" if enabled else action
    refresh = 'execNow "bwCheckRowHit"; ' if compact else 'execNow "bwCheckRowHit list"; '
    proxy = (
        f"itemDef {{ name {key} rect -512 -512 16 16 0 0 type 6 feeder 0 "
        f"elementWidth 16 elementHeight 16 notSelectable noScrollBars {show} "
        f"onFocus {{ {focus}{remember} }} "
        f"leaveFocus {{ {leave} }} {shortcuts}"
        f"execKeyInt 200 {{ {refresh}if ( {pointer} ) {{ {click} }} }} "
        f"action {{ {click} }} }}"
    )
    return visual, proxy


def compact_navigation(items):
    """Use IW4 list navigation without changing the visible button style."""
    controls = []
    for i, item in enumerate(items):
        match = re.match(r'itemDef \{ name "(\w+)" ', item)
        if not match or "type 1 " not in item or "onFocus {" not in item:
            continue
        name = match[1]
        shown = re.search(r" (visible (?:1|when \( .*? \)))(?= +(?:disabled |textfont ))", item)
        if not shown:
            raise ValueError(f"No visibility condition for {name}")
        locked = re.search(r" disabled when \( (.*?) \) textfont ", item)
        enabled = f"!( {locked[1]} )" if locked else ""
        visible, proxy = split(
            item, f'"{name}"', f'"bw_key_{name}"', len(controls), enabled, shown[1] + (locked[0].split(" textfont")[0] if locked else ""), compact=True
        )
        items[i] = visible
        controls.append(proxy)
    position = next((i for i, s in enumerate(items) if s == "#undef setPlayerData"), len(items))
    items[position:position] = controls
    return len(controls)


def route(items, targets, var, rows):
    """Keep the original button order for keyboard and controller movement."""
    keys = {key: i for i, key in enumerate(targets)}
    proxies = []
    for i, item in enumerate(items):
        stock = re.fullmatch(r'(CAC_(?:PRIMARY|SECONDARY)_WEAPON(?:_W_GOLD)?)\((\d+),"(\w+)"\)', item)
        if stock:
            items[i] = "BW_HIT_" + item
            proxies.append("BW_KEY_" + item)
            continue
        match = re.match(r'itemDef \{ name "(\w+)" ', item)
        if match is None or match[1] not in keys:
            continue
        name = match[1]
        index = keys[name]
        visible = f'visible when ( localvarint("{var}") <= {index} && {index} < localvarint("{var}") + {rows} )'
        locked = re.search(r" disabled when \( (.*?) \) textfont ", item)
        enabled = f"!( {locked[1]} )" if locked else ""
        items[i], proxy = split(item, f'"{name}"', f'"bw_key_{name}"', index, enabled, visible)
        proxies.append(proxy)
    if len(proxies) != len(targets):
        raise ValueError("Every scrollable choice needs one input receiver")
    position = next((i for i, s in enumerate(items) if s == "#undef setPlayerData"), len(items))
    items[position:position] = proxies


def macros(data, visible):
    """Derive both parts locally from the pinned IW4x macro definitions."""
    text = data.decode("ascii")
    extra = []
    for part in text.split("#define "):
        if not part.startswith("CAC_"):
            continue
        sig, body = part.split(")", 1)
        body = re.sub(r"\\\r?\n\s*", " ", body).strip()
        head, sep, icons = body.partition("itemDef")
        if head.strip() or not sep or icons.count("itemDef") != 2:
            raise ValueError("Unexpected local button layout")
        item, icons = icons.split("itemDef", 1)
        button, proxy = split(
            "itemDef" + item,
            '"cac_weapon_" ## weaponArg',
            '"bw_key_cac_weapon_" ## weaponArg',
            "itemNum",
            "isitemunlocked( weaponArg )",
            "visible when ( " + visible + " )",
        )
        for prefix, definition in (("HIT", button + " itemDef" + icons), ("KEY", proxy)):
            # Use continued macro lines so no individual line exceeds IW4's limit.
            wrapped = definition.replace("; ", "; \\\n")
            extra.append(f"#define BW_{prefix}_{sig}) {wrapped}")
    if len(extra) != 6:
        raise ValueError("Missing local weapon macros")
    return data.rstrip(b"\r\n") + b"\n" + "\n".join(extra).encode("ascii")


def track(items):
    """The arrows, page wells and thumb are part of the scroll surface."""
    keys = ("bw_scroll_up", "bw_scroll_down", "bw_page_up", "bw_page_down", "bw_thumb")
    controls = []
    for i, item in enumerate(items):
        match = re.match(r'itemDef \{ name "(\w+)" ', item)
        if not match or match[1] not in keys:
            continue
        name = match[1]
        value = -2 - keys.index(name)
        shown = re.search(r"visible (?:1|when \( .*? \)) (?= (?:disabled |textfont )|textfont )", item)
        if not shown:
            raise ValueError(f"No visibility expression for {name}")
        items[i], proxy = split(item, f'"{name}"', f'"bw_key_{name}"', value, "", shown[0])
        controls.append(proxy)
    if len(controls) != len(keys):
        raise ValueError("Missing arrow or track")
    items.extend(controls)
