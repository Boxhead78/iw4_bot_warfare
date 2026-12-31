"""Classic intermission using the PC lobby and the installed player data."""

import re

import arsenal_style as mw
import match_menu as lobby

BOARD = lobby.BOARD
# When the vote ends, IW4 refocuses the list. Keep the team headers and
# the first two names unobstructed. Clicking still opens the full card.
SELECTED = BOARD + ' && !dvarint("bwl_locked") && dvarint("bwl_card") >= 0'
LABEL = 'localvarstring("ui_hint_text")'
REPORT = 'setLocalVarInt ui_autoopened 0; open "popup_summary";'
RANK = 'tablelookup("mp/rankIconTable.csv", 0, dvarint("bwl_crank"), dvarint("bwl_cprestige") + 1)'
TITLE = 'tablelookupbyrow("mp/cardTitleTable.csv", dvarint("bwl_ctitle"), {})'
ICON = 'tablelookupbyrow("mp/cardIconTable.csv", dvarint("bwl_cicon"), 1)'


def bottom(name, y, label, action, *, visible=BOARD, anchor=1, x=-64, width=336, inset=-60):
    row = mw.row(name, y, label, action, x=x, width=width, anchor=anchor, inset=inset, show=visible)
    return row.replace(f'{width} 20 {anchor} 1 style', f'{width} 20 {anchor} 3 style')


def navigation(source):
    # Keep the player's existing "new" bits and eligibility, including
    # the native checks for equipment and the whole challenge ledger.
    lines = re.findall(r'(?m)^\s*MENU_CHOICE_NEWICON_VIS\([123],\s*when\((.*)\)\s*\)\s*$', source)
    if len(lines) != 3:
        raise ValueError("Unexpected lobby unlock indicators")
    items = [
        mw.words(0, -2, 265, 'dvarstring("bwl_heading")', font=9, scale=".55",
                 expr=True, show=BOARD, h=30),
        mw.art(0, 29, 216, 1, "white", tint="1 1 1 .25", show=BOARD),
    ]
    for i, (name, label, desc, target) in enumerate((
        ("bwl_class", "@MENU_CREATE_A_CLASS_CAPS", "@MPUI_DESC_CREATE_A_CLASS", "bw_class_editor"),
        ("bwl_streaks", "@MENU_PLAYERCARD_CAPS", "@MPUI_DESC_PLAYERCARD", "popup_callsign"),
        ("bwl_barracks", "@MENU_BARRACKS_CAPS", "@PATCH_DESC_BARRACKS", "bw_barracks"),
    )):
        y = 30 + 20*i
        disabled = '!isitemunlocked("cac")' if i < 2 else ""
        hint = f'setLocalVarString ui_hint_text ( "{desc}" );'
        items += [
            mw.row(name, y, label, lobby.ENTER + f'open "{target}";', hint,
                   width=336, inset=-60, disabled=disabled, show=BOARD,
                   leave='setLocalVarString ui_hint_text "";'),
            mw.art(218, y, 34, 18, "specialty_new", show=f"{BOARD} && ( {lines[i]} )"),
        ]
    items += [
        mw.art(0, 90, 216, 1, "white", tint="1 1 1 .25", show=BOARD),
        mw.words(-12, 92, 228, LABEL, show=BOARD, expr=True, color=mw.DIM, h=28,
                 align=6, scale=".29", wrap=True),
        bottom("button_summary", -24, "@PLATFORM_GAME_SUMMARY_CAPS", REPORT),
        bottom("back", -4, "@PLATFORM_BACK_CAPS", 'open "popup_leavegame";'),
    ]
    return items


def prestige_progress():
    # LiveStorage refuses Prestige writes while connected. Read the same
    # thresholds as the front end and leave the actual change there.
    xp = 'getplayerdata("experience")'
    goal = 'int(tablelookup("mp/rankTable.csv",0,int(tablelookup("mp/rankTable.csv",0,"maxrank",1)),7))'
    eligible = 'getplayerdata("prestige") < int(tablelookup("mp/rankIconTable.csv",0,"maxprestige",1))'
    return "\n".join((
        mw.words(0, 151, 216, "@MPUI_PRESTIGE_MODE_CAPS", show=eligible, align=6, font=9, scale=".37"),
        mw.words(0, 172, 216, f'string({xp}) + " / " + string({goal}) + " XP"',
                 align=6, expr=True, show=eligible, scale=".35"),
        mw.art(1, 195, 214, 6, "summary_xpbar_shadow", show=eligible),
        mw.art(1, 195, 214, 6, "xpbar_xpfill", show=f"{eligible} && {goal} > 0",
               extra=f"exp rect w ( 214.0 * {xp} / {goal} )"),
        mw.art(1, 195, 214, 6, "summary_xpbar", show=eligible),
        mw.words(0, 206, 216, 'dvarstring("bwl_prestige_hint")', expr=True,
                 align=6, show=eligible, color=mw.DIM, scale=".32"),
    ))


def roster_row(index):
    present = f'{BOARD} && dvarint("bwl_count") > {index}'
    rank = f'dvarint("bwl_rank{index}")'
    icon = f'tablelookup("mp/rankIconTable.csv", 0, {rank}, dvarint("bwl_prestige{index}") + 1)'
    y = 33 + 18*index
    # The server builds a single consecutive list with a gap for the
    # second faction and, on smaller destination maps, the waiting list.
    top = (f'exp rect y ( dvarint("bwl_y{index}") ) '
           'exp rect h ( 18 - 2 * dvarint("bwl_compact") )')
    mark = f'dvarint("bwl_me") == {index}'
    return [
        mw.art(-262, y, 268, 18, "playercard_short_bg", anchor=3, show=present,
               tint=".38 .38 .38 .8", extra=top),
        mw.art(-262, y, 268, 18, "gradient_fadein", anchor=3,
               tint=".71 .55 .28 .48", show=f"{present} && {mark}", extra=top),
        mw.row(f"bwl_person_{index}", y, "", 'open "bw_player";', x=-262, width=268, height=18,
               anchor=3, show=present, extra=top),
        mw.words(-259, y, 23, f'string({rank} + 1)', align=6, scale=".33", anchor=3,
                 expr=True, show=present, extra=top, h=18),
        mw.art(-233, y, 18, 18, icon, anchor=3, expr=True, show=present,
               extra=top + ' exp rect w ( 18 - 2 * dvarint("bwl_compact") )'),
        mw.words(-212, y, 164, f'dvarstring("bwl_name{index}")', scale=".345", anchor=3,
                 expr=True, show=present, extra=top, h=18),
        mw.words(-51, y, 50, f'dvarstring("bwl_score{index}")', align=6, scale=".33", anchor=3,
                 expr=True, show=present, extra=top, h=18),
        mw.art(-265, y, 3, 18, "white", anchor=3, extra=top, tint=".61 .83 .32 1",
               show=f'{present} && dvarint("bwl_group{index}")'),
    ]


def banner(x, y, *, anchor=3, show="", relative=False):
    """Same compact player card as the PC party list. Only the data source changes."""
    def pos(dy=0):
        return f'exp rect y ( dvarint("bwl_card_y") + {dy} )' if relative else ''

    # A local edit reaches the native player card before the next network
    # snapshot. Other players still use the selected admission's snapshot.
    local = '(dvarint("bwl_cself") && getplayercardinfo(0,1,0) != 0)'
    prefix = f"({show}) && " if show else ""

    def identity(own):
        condition = prefix + (local if own else "!" + local)
        title = TITLE.replace('dvarint("bwl_ctitle")', 'getplayercardinfo(1,1,0)') if own else TITLE
        icon = ICON.replace('dvarint("bwl_cicon")', 'getplayercardinfo(2,1,0)') if own else ICON
        color = " ".join(f'exp forecolor {c} ( {title.format(i)} )' for i, c in enumerate("rgb", 3))
        return [
            mw.words(x+14, y-4, 160, '"@" + ' + title.format(1), anchor=anchor, expr=True, align=9,
                     show=condition, font=3, h=32, scale=".375",
                     extra=f"style 1 backcolor 1 1 1 1 {pos(-4)} {color} exp material ( {title.format(2)} )"),
            mw.art(x+175, y, 40, 40, icon, anchor=anchor, expr=True, show=condition, extra=pos()),
        ]

    return [
        mw.art(x, y, 265, 40, "playercard_bg", anchor=anchor, show=show,
               tint=".29 .29 .29 1", extra=pos()),
        *identity(False), *identity(True),
        mw.words(x+14, y+20, 160, 'dvarstring("bwl_cname")', anchor=anchor, expr=True,
                 show=show, h=17, font=10, scale=".3333", extra=pos(20) + " textalignx 10 textaligny 4"),
        mw.art(x+218, y, 20, 20, RANK, anchor=anchor, expr=True, show=show, extra=pos()),
        mw.words(x+237, y, 26, 'string(dvarint("bwl_crank") + 1)', anchor=anchor, expr=True,
                 show=show, align=5, h=19, scale=".34", extra=pos()),
        mw.words(x+214, y+20, 50, 'dvarstring("bwl_cscore")', anchor=anchor, expr=True,
                 show=show, align=5, h=18, scale=".34", extra=pos(20)),
    ]


def player():
    # Bind this popup to an admission, not just a slot. No profile writes.
    body = [
        mw.art(0, 0, 640, 480, "white", anchor=4, vertical=4, tint="0 0 0 .72"),
        mw.art(-164, 100, 328, 212, "white", anchor=2, tint=".045 .045 .045 .965"),
        mw.art(-164, 100, 328, 212, "gradient_inset_rect", anchor=2, tint=".15 .15 .15 .96"),
        mw.art(-164, 100, 328, 28, "white", anchor=2, tint="1 1 1 .15"),
        mw.words(-164, 100, 328, 'dvarstring("bwl_profile")', expr=True,
                 align=5, h=28, font=9, scale=".44", anchor=2),
        *banner(-132, 140, anchor=2),
    ]
    for i, key in enumerate(("score", "kills", "assists", "deaths")):
        body.append(mw.words(-142, 189+i*20, 188, f'dvarstring("bwl_label_{key}")',
                             expr=True, anchor=2, color=mw.DIM))
        body.append(mw.words(48, 189+i*20, 94, f'dvarstring("bwl_c{key}")', expr=True,
                             anchor=2, align=6))
    body += [
        mw.art(-142, 272, 284, 1, "white", anchor=2, tint="1 1 1 .28"),
        mw.words(-142, 275, 284, 'dvarstring("bwl_cprogress")',
                 expr=True, color=mw.GOLD, anchor=2, align=5, h=25),
        mw.row("bw_close_card", 312, "@PLATFORM_BACK_CAPS", 'close "self";',
               x=-164, width=328, inset=12, align=4, anchor=2),
    ]
    return mw.panel("bw_player", body, 21, top=0, bounds=False, background=False).encode("ascii")


def standing():
    # IW4 ranks start at zero. Use the mounted curve also after prestige.
    rank = 'levelforexperience(getplayerdata("experience"))'
    base = f'int(tablelookup("mp/rankTable.csv",0,{rank},2))'
    need = f'int(tablelookup("mp/rankTable.csv",0,{rank},3))'
    gain = f'(getplayerdata("experience") - {base})'
    fill = f'exp rect w ( 238.0 * {gain} / {need} )'
    return [
        mw.words(-262, 1, 199, 'dvarstring("bwl_status")', anchor=3, expr=True,
                 show=BOARD, scale=".35"),
        mw.words(-63, 1, 61, 'dvarstring("bwl_timer")', font=9, scale=".4",
                 anchor=3, expr=True, align=6, color=mw.GOLD, show=BOARD),
        mw.words(-262, 17, 200, 'string(dvarint("bwl_count")) + " / " + string(dvarint("bwl_cap"))'
                 ' + " " + dvarstring("bwl_players")', anchor=3, expr=True, h=16,
                 font=9, scale=".33", show=BOARD),
        mw.words(-62, 17, 60, "@MPUI_SCORE_CAPS", anchor=3, align=6, color=mw.DIM,
                 h=16, scale=".31", show=BOARD),
        mw.art(-262, -19, 20, 20,
               f'tablelookup("mp/rankIconTable.csv",0,{rank},getplayerdata("prestige")+1)',
               expr=True, anchor=3, vertical=3, show=BOARD),
        mw.words(-239, -20, 48, f'string({rank} + 1)', expr=True, anchor=3,
                 show=BOARD, scale=".36").replace("20 3 1 decoration", "20 3 3 decoration"),
        mw.words(-191, -20, 190, f'string({gain}) + " / " + string({need}) + " XP"',
                 expr=True, anchor=3, align=6, show=BOARD, scale=".32").replace(
                     "20 3 1 decoration", "20 3 3 decoration"),
        mw.art(-239, 1, 238, 6, "summary_xpbar_shadow", anchor=3, vertical=3, show=BOARD),
        mw.art(-239, 1, 238, 6, "xpbar_xpfill", anchor=3, vertical=3, show=f'{BOARD} && {need} > 0',
               extra=fill),
        mw.art(-239, 1, 238, 6, "summary_xpbar", anchor=3, vertical=3, show=BOARD),
    ]


def menu(template):
    source = template.decode("latin1").replace("\r\n", "\n")
    body = navigation(source) + standing()
    body += [
        mw.words(0, 115, 241, 'dvarstring("bwl_prompt")', expr=True, font=9, color=mw.GOLD, show=lobby.OPEN),
        mw.words(0, 115, 241, 'dvarstring("bwl_result")', expr=True, font=9, color=mw.GOLD, show=lobby.KNOWN),
        mw.art(-5, 138, 251, 141, "gradient_fadein", show=lobby.KNOWN, extra='name "bwl_photo_next"'),
        mw.words(-5, 283, 248, 'dvarstring("bwl_locationnext")', show=lobby.KNOWN, expr=True, scale=".47", h=24),
        mw.words(-5, 306, 248, 'dvarstring("bwl_gamenext")', show=lobby.KNOWN, expr=True, color=mw.DIM),
    ]
    for i in range(3):
        body += lobby.vote(i, compact=True)
    for i in range(18):
        body += roster_row(i)
    for side, color in (("first", ".57 .81 .43"), ("second", ".91 .53 .40"), ("reserve", mw.DIM)):
        top = f'dvarint("bwl_{side}_y")'
        body.append(mw.words(-261, 33, 260, f'dvarstring("bwl_{side}")',
                             expr=True, anchor=3, font=9, scale=".32", color=color, h=15,
                             show=f"{BOARD} && {top} > 0", extra=f'exp rect y ( {top} )'))
    body += banner(-263, 31, show=SELECTED, relative=True)
    opening = ('setDvar "bwl_open" 1; setDvar "bwl_request" -1; setDvar "bwl_card" -1; '
               'setLocalVarString ui_hint_text ""; ' + lobby.LEAVE + lobby.NOTICE)
    closing = lobby.LEAVE + 'setDvar "bwl_request" -1; setDvar "bwl_open" 0; setDvar "bwl_card" -1;'
    keys = f'execKeyInt 167 {{ {REPORT} }}'
    for key in (157, 23, 31):
        keys += f' execKeyInt {key} {{ setFocus "bwl_person_0"; }}'
    for key in (156, 22, 30):
        keys += f' execKeyInt {key} {{ setFocus "bwl_barracks"; }}'
    return mw.panel("bw_intermission", body, 22, opening, top=0, bounds=False, extra=keys,
                    focus="focusFirst;", escape='open "popup_leavegame";', closing=closing,
                    background=False, wallpaper=True, menu_music=True).encode("latin1")
