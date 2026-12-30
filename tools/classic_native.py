"""Produce the two classic edits on the regular paired IW4x sources."""

from pathlib import Path

import iw4x_frontend

MENUS = "Components/Modules/Menus.cpp"
WEAPON = "Components/Modules/Weapon.cpp"


def render(name, data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    if name == MENUS:
        old = iw4x_frontend.preview_schema()
        new = iw4x_frontend.preview_schema(classic=True)
    elif name == WEAPON:
        old = "  namespace ProfileFire"
        extra = Path(__file__).with_name("classic_finishes.inc").read_text(encoding="ascii")
        new = extra.rstrip() + "\n\n" + old
        call = "      ProfileFire::repair(name, weapon->weapon);"
        if text.count(call) != 1:
            raise ValueError("Unexpected weapon loader")
        text = text.replace(call, call + "\n      MountedFinishes::apply(name, weapon->weapon);")
    else:
        raise ValueError(name)
    if text.count(old) != 1:
        raise ValueError(f"Expected regular release source for {name}")
    return text.replace(old, new).encode("utf-8")
