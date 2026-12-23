"""Original IW4 menu builders using the game's mounted fonts and materials.

Horizontal anchors are the left, center and right of the title-safe area.
Ordinary labels use the game font. Section headings use the native title font.
"""
from __future__ import annotations

WHITE = "1 1 1"
DIM = ".74 .74 .74"
GOLD = "1 .79 .25"
LOCKED = ".62 .56 .56"
FOCUS = 'play "mouse_over"; setItemColor self backcolor 0 0 0 1; '
LEAVE = 'setItemColor self backcolor 1 1 1 0; '


def visible(test):
    return f"visible when ( {test} )" if test else "visible 1"


def text(value, expr):
    return f"exp text ( {value} )" if expr else f'text "{value}"'


def words(x, y, w, title, *, anchor=1, align=4, font=3, scale=".375", color=WHITE,
          show="", expr=False, h=20, wrap=False, extra=""):
    auto = "autowrapped" if wrap else ""
    return (f'itemDef {{ rect {x} {y} {w} {h} {anchor} 1 decoration {visible(show)} '
            f'forecolor {color} 1 textfont {font} textscale {scale} textalign {align} '
            f'{auto} {text(title, expr)} {extra} }}')


def art(x, y, w, h, material, *, anchor=1, show="", expr=False, tint="1 1 1 1", extra=""):
    item = f"exp material ( {material} )" if expr else f'background "{material}"'
    return (f'itemDef {{ rect {x} {y} {w} {h} {anchor} 1 style 3 decoration {visible(show)} '
            f'forecolor {tint} {item} {extra} }}')


def row(key, y, label, action, focus="", *, x=-64, width=280, height=20, inset=0, anchor=1,
        align=6, font=3, scale=".375", color=WHITE, show="", expr=False, disabled="",
        bar="menu_button_selection_bar", leave="", extra=""):
    gate = f"disabled when ( {disabled} )" if disabled else ""
    return (f'itemDef {{ name "{key}" rect {x} {y} {width} {height} {anchor} 1 style 1 type 1 '
            f'background "{bar}" backcolor 1 1 1 0 forecolor {color} 1 disablecolor {LOCKED} 1 '
            f'{visible(show)} {gate} textfont {font} textscale {scale} textalign {align} textalignx {inset} '
            f'{text(label, expr)} onFocus {{ {FOCUS}{focus} }} leaveFocus {{ {LEAVE}{leave} }} '
            f'action {{ play "mouse_click"; {action} }} {extra} }}')


def panel(key, body, rows, opening="", *, top=80, escape='close "self";', closing="",
          focus="focusFirst;", extra="", position="", hidden="", background=True, bounds=True):
    height = 4 + 20 * rows
    parts = ""
    if "fullscreen 1" in extra:
        # A full-screen reward selector covers the whole previous menu,
        # including its wordmark, while keeping the game's animated background.
        parts = "\n".join([
            art(-427, -82, 854, 480, "mw2_main_background", anchor=2),
            art(-427, -82, 1708, 480, "mw2_main_cloud_overlay", anchor=2, tint="1 1 1 .6",
                extra="exp rect x ( -427 - float(milliseconds() % 60000) * .014233 )"),
            art(-427, -82, 854, 480, "mockup_bg_glow", anchor=2, tint="1 1 1 .7"),
        ]) + "\n"
    if background:
        # The same stencil, scrolling fog, tab stack, shadow and left gradient
        # that the client already renders for its own Create-a-Class popups.
        parts += (f'#undef ITEMNUM\n#define ITEMNUM {rows}\n'
                 '#include "ui_mp/popup_cac_background.inc"\n#undef ITEMNUM\n')
    if len(body) > 203:
        raise ValueError(f"{key} exceeds the IW4 item budget")
    close = f"onClose {{ {closing} }}" if closing else ""
    move = f"exp rect y ( {position} )" if position else ""
    show = f"visible when ( {hidden} )" if hidden else ""
    click = "outOfBoundsClick" if bounds else ""
    content = "\n".join(body)
    return (f'{{ menuDef {{ name "{key}" rect 0 {top} 854 {height} 1 1 popup {click} '
            f'style 1 background "white" forecolor 1 1 1 0 backcolor 1 1 1 0 focuscolor 1 1 1 1 '
            f'fadeCycle 1 fadeClamp 1 fadeAmount .1 {move} {show} {extra} '
            f'onOpen {{ {opening} {focus} }} {close} onEsc {{ {escape} }}\n'
            f'{parts}{content}\n}} }}\n')


def section(title, y):
    return [art(-64, y, 280, 22, "gradient_fadein", tint="1 1 1 .35"),
            words(-60, y, 272, title, font=9, align=6, h=22)]


def back(y, action='close "self";', label="BACK"):
    return row("bw_back", y, label + " - ^3ESC", action, inset=-4)
