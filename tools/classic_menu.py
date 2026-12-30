"""Generate the regular class and reward pages from the selected roster."""

from contextlib import contextmanager
from dataclasses import replace
import re

import arsenal_menu as menu
import arsenal_preview as preview
import arsenal_profiles as profiles
import career
import classic_rules as rules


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


def files(root):
    source = preview.local(root)
    if not source or not source.pause:
        raise ValueError("Install the IW4x menu assets before building")
    with configuration() as names:
        data = menu.files(secondaries=rules.SIDES)
        data[menu.FRONT] = preview.menu(data[menu.FRONT], source)
        data[menu.MATCH] = preview.match(data[menu.MATCH], source, menu.pause_buttons(),
                                        menu.pause_visible(labels=names))
        return {k: captions(v) for k, v in data.items()}
