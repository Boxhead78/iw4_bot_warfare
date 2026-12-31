"""Intermission menu for the server-driven MW2 map ballot."""
from __future__ import annotations

import arsenal_style as mw

PATH = "ui_mp/scriptmenus/bw_intermission.menu"
BOARD = '!dvarint("bwl_editing")'
# The server may finish voting during a draw. Keep the existing cards for
# that frame. The native main loop binds the photo and publishes the mode
# caption together. The server and checkVote still reject late clicks.
READY = '(dvarint("bwl_locked") && dvarstring("bwl_gamenext") != "")'
LOCK = BOARD + ' && ' + READY
OPEN = BOARD + ' && !' + READY
ENTER = 'setDvar "bwl_editing" 1; '
LEAVE = 'setDvar "bwl_editing" 0; '
EDITING = 'dvarint("bwl_open") && dvarint("bwl_editing")'
NEXT = 'localvarstring("bwNextMatch") + " " + dvarstring("bwl_timer")'
# IW4 language index 2 is German. Match the client's English override.
NOTICE = ('if ( dvarint("loc_language") == 2 && !dvarint("loc_forceEnglish") ) '
          '{ setLocalVarString bwNextMatch "Aktiv ab Spielstart in"; } '
          'else { setLocalVarString bwNextMatch "Next match in"; } ')
KNOWN = LOCK + ' && dvarstring("bwl_mapnext") != ""'
SECONDS = 'dvarstring("bwl_timer")'


def member(i):
    active = f'{BOARD} && dvarint("bwl_count") > {i}'
    mine = f'dvarint("bwl_me") == {i}'
    y = 62 + 19*i
    rank = f'dvarint("bwl_rank{i}")'
    prestige = f'dvarint("bwl_prestige{i}")'
    icon = f'tablelookup("mp/rankIconTable.csv", 0, {rank}, {prestige} + 1)'
    return [
        mw.art(-251, y, 276, 18, "white", anchor=3, tint=".16 .16 .16 .70", show=active),
        mw.art(-251, y, 276, 18, "gradient_fadein", anchor=3, tint=".68 .68 .68 .27", show=active),
        mw.art(-251, y, 276, 18, "menu_button_selection_bar", anchor=3, tint=".64 .54 .23 .72",
               show=f"{active} && {mine}"),
        mw.words(-246, y-1, 25, f'string({rank} + 1)', anchor=3, align=6, scale=".34", show=active, expr=True),
        mw.art(-217, y+1, 16, 16, icon, anchor=3, show=active, expr=True),
        mw.words(-194, y-1, 189, f'dvarstring("bwl_name{i}")', anchor=3, scale=".375", show=active, expr=True),
    ]


def vote(i, compact=False):
    suffix = "abc"[i]
    y = 138 + 68*i if compact else 176 + 71*i
    x = -26 if compact else -10
    active = f'{OPEN} && dvarint("bwl_options") > {i}'
    chosen = f'{active} && dvarint("bwl_mine") == {i}'
    title = f'dvarstring("bwl_location{suffix}")' if i < 2 else 'dvarstring("bwl_random")'
    pieces = [
        mw.art(x, y, 272, 66, "white", tint=".10 .10 .10 .84", show=active),
        mw.row("bwl_choice_" + suffix, y, "", f'setDvar "bwl_request" {i}; exec "cmd bwballot {i}";', x=x, height=66,
               width=272, show=active),
        mw.art(x, y+63, 272, 3, "white", tint=".91 .72 .18 .95", show=chosen),
        mw.words(x+121, y+7, 152, title, expr=True, scale=".38", show=active),
        mw.words(x+226, y+30, 35, f'dvarstring("bwl_{suffix}")', align=6, font=9, scale=".43",
                 color=mw.GOLD, expr=True, show=active),
        mw.art(x+217, y+34, 15, 15, "ks_button_check_fg", show=chosen),
    ]
    if i < 2:
        pieces += [
            mw.art(x+3, y+2, 110, 61, "gradient_fadein", show=active,
                   extra=f'name "bwl_photo_{suffix}"'),
        mw.words(x+121, y+27, 116 if compact else 119, f'dvarstring("bwl_game{suffix}")', expr=True, color=mw.DIM, scale=".28",
                     show=active, h=30, wrap=True),
        ]
    else:
        pieces += [
            mw.art(x+3, y+2, 110, 61, "gradient_fadein", show=active, tint=".45 .45 .45 .7"),
            mw.words(x+3, y+10, 110, "?", font=9, h=41, align=5, scale=".73", show=active),
        ]
    return pieces


def build():
    body = [
        mw.art(-279, 28, 311, 385, "gradient_fadein", anchor=3, tint=".11 .11 .11 .65", show=BOARD),
        mw.words(0, 7, 313, 'dvarstring("bwl_heading")', expr=True, font=9, scale=".58", h=36, show=BOARD),
        mw.words(-251, 33, 263, 'string(dvarint("bwl_count")) + " / " + string(dvarint("bwl_cap")) + " " + dvarstring("bwl_players")',
                 anchor=3, font=9, scale=".4", expr=True, show=BOARD),
        mw.row("bwl_class", 63, "@MENU_CREATE_A_CLASS_CAPS", ENTER + 'open "bw_class_editor";', width=321, show=BOARD,
               inset=-43, disabled='!isitemunlocked("cac")'),
        mw.row("bwl_streaks", 84, 'dvarstring("bwl_packages")', ENTER + 'open "bw_loadouts";',
               expr=True, width=321, show=BOARD,
               inset=-43, disabled='!isitemunlocked("cac")'),
        mw.row("bwl_leave", 105, "@MENU_LEAVE_GAME", 'open "popup_leavegame";', width=321, inset=-43, show=BOARD),
        mw.words(0, 145, 245, 'dvarstring("bwl_prompt")', expr=True, scale=".42", font=9, color=mw.GOLD, show=OPEN),
        mw.words(0, 145, 245, 'dvarstring("bwl_result")', expr=True, scale=".42", font=9, color=mw.GOLD, show=KNOWN),
        mw.art(5, 177, 251, 141, "gradient_fadein", show=KNOWN,
               extra='name "bwl_photo_next"'),
        mw.words(5, 319, 263, 'dvarstring("bwl_locationnext")', show=KNOWN, expr=True, scale=".47", h=24),
        mw.words(5, 342, 261, 'dvarstring("bwl_gamenext")', show=KNOWN, expr=True, color=mw.DIM),
        mw.words(0, 405, 380, 'dvarstring("bwl_clock") + " " + ' + SECONDS, font=9, scale=".41",
                 color=mw.GOLD, h=26, expr=True, show=BOARD),
    ]
    for i in range(3):
        body += vote(i)
    for i in range(18):
        body += member(i)
    # The orbit stays behind every nested picker. Hide the controls even
    # when the intermediate class picker itself is temporarily invisible.
    opening = 'setDvar "bwl_open" 1; setDvar "bwl_request" -1; ' + LEAVE + NOTICE
    text = mw.panel("bw_intermission", body, 22, opening, top=0, bounds=False,
                    focus='setFocus "bwl_choice_a";', escape='open "popup_leavegame";',
                    closing=LEAVE + 'setDvar "bwl_request" -1; setDvar "bwl_open" 0;', background=False,
                    wallpaper=True, menu_music=True)
    return text
