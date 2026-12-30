"""Apply the Classic changes to the regular paired IW4x sources."""

from pathlib import Path
from textwrap import indent

import iw4x_frontend

MENUS = "Components/Modules/Menus.cpp"
WEAPON = "Components/Modules/Weapon.cpp"
ZONES = "Components/Modules/FastFiles.cpp"
KEYS = "Components/Modules/Console.cpp"
SOURCES = (MENUS, WEAPON, ZONES, KEYS)


def insert_before(source, anchor, file):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected IW4x class menu integration point in {file}")
    extra = Path(__file__).with_name(file).read_text(encoding="ascii")
    return source.replace(anchor, indent(extra.rstrip(), "    ") + "\n\n" + anchor)


def challenge_cache(source):
    """Keep the original preview readable. Never accept half of a new ledger."""
    for anchor, replacement in (
        ('keys["bwd_prestige"] = Value::Tier;',
         'keys["bwd_prestige"] = keys["bwj_prestige"] = Value::Tier;'),
        ('keys["bwq_" + gun] = Value::Progress;',
         'keys["bwq_" + gun] = Value::Progress;\n'
         '          keys["bwj_" + gun] = keys["bwz_" + gun] = Value::Progress;'),
        ('if (latest && !extended) return false;',
         'if (latest && !extended) return false;\n'
         '        const bool details = data.contains("bwj_prestige");\n'
         '        if (details && (!latest || !data.contains("bwd_prestige"))) return false;'),
        ('const bool progress = key.starts_with("bwd_") || key.starts_with("bwq_");',
         'const bool detail = key.starts_with("bwj_") || key.starts_with("bwz_");\n'
         '          if (detail && !details) continue;\n'
         '          const bool progress = detail || key.starts_with("bwd_") || key.starts_with("bwq_");'),
        ('key.starts_with("bwq_")) collect(data, key);',
         'key.starts_with("bwq_") ||\n'
         '              key.starts_with("bwj_") || key.starts_with("bwz_")) collect(data, key);'),
    ):
        if source.count(anchor) != 1:
            raise ValueError(f"Unexpected lobby preview source at {anchor}")
        source = source.replace(anchor, replacement)
    return source


def challenge_input(source):
    """Include Barracks rows in the existing wheel and pointer guards."""
    for old, new in (
        ('if (!name.starts_with("bw_") && !name.starts_with("popup_cac_")) return;',
         'if (!name.starts_with("bw_") && !name.starts_with("popup_cac_") && '
         '!name.starts_with("popup_challenge_")) return;'),
        ('if (!name.starts_with("bw_")) return;',
         'if (!name.starts_with("bw_") && !name.starts_with("popup_challenge_")) return;'),
        ('!std::string_view(item->window.name).starts_with("bw_")) continue;',
         '(!std::string_view(item->window.name).starts_with("bw_") && '
         '!std::string_view(item->window.name).starts_with("weaponChallenge_"))) continue;'),
        ('!std::string_view(menu->window.name).starts_with("bw_")) return;',
         '(!std::string_view(menu->window.name).starts_with("bw_") && '
         '!std::string_view(menu->window.name).starts_with("popup_challenge_"))) return;'),
    ):
        if source.count(old) != 1:
            raise ValueError(f"Unexpected IW4x input guard at {old}")
        source = source.replace(old, new)
    return source


def class_controls(text, *, keys=False):
    """Keep the editor footer and its input path tied to the same lobby."""
    if keys:
        changes = (
            ("// An active intermission scoreboard",
             "namespace Components::ClassFooter { bool handle(Game::UiContext*, int); }\n\n"
             "// An active intermission scoreboard"),
            ("    case Game::K_MWHEELDOWN: case Game::K_MWHEELUP:",
             "    case Game::K_MOUSE1: case Game::K_ENTER: case Game::K_KP_ENTER:\n"
             "    case Game::K_MWHEELDOWN: case Game::K_MWHEELUP:"),
            ("    const auto* menu = Game::Menu_GetFocused(ui);",
             "    if (key == Game::K_MOUSE1 || key == Game::K_ENTER || key == Game::K_KP_ENTER)\n"
             "      return Components::ClassFooter::handle(ui, key);\n"
             "    const auto* menu = Game::Menu_GetFocused(ui);"),
        )
    else:
        footer = Path(__file__).with_name("classic_class_footer.inc").read_text(encoding="ascii")
        changes = (
            ("// Read the actual server roster", footer.rstrip() + "\n\n// Read the actual server roster"),
            ("      roomSound(live);", "      roomSound(live);\n      ClassFooter::update(live ? ui : nullptr);"),
        )
    for anchor, replacement in changes:
        if text.count(anchor) != 1:
            raise ValueError(f"Unexpected IW4x lobby controls at {anchor}")
        text = text.replace(anchor, replacement)
    return text


def render(name, data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    if name == MENUS:
        text = class_controls(challenge_input(text))
        text = insert_before(text, "    ReloadedWithModZone = FastFiles::ModZoneIndex() >= 0 && FastFiles::Ready();",
                             "classic_class_pages.inc")
        old = iw4x_frontend.preview_schema()
        new = challenge_cache(iw4x_frontend.preview_schema(classic=True))
    elif name == ZONES:
        anchor = '    Game::DB_LoadXAssets(data.data(), static_cast<unsigned int>(data.size()), sync);\n\n    Scheduler::OnGameInitialized'
        return insert_before(text, anchor, "classic_class_zones.inc").encode("utf-8")
    elif name == KEYS:
        text = class_controls(text, keys=True)
        # During intermission the scoreboard receives wheel events before
        # a popup does. Keep the existing board, focus and key checks.
        old = '!std::string_view(menu->window.name).starts_with("bw_") || !menu->items'
        new = ('(!std::string_view(menu->window.name).starts_with("bw_") &&\n'
               '         !std::string_view(menu->window.name).starts_with("popup_cac_")) || !menu->items')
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
