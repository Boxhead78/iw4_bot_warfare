"""Apply the Classic changes to the regular paired IW4x sources."""

from pathlib import Path
from textwrap import indent

import iw4x_frontend

MENUS = "Components/Modules/Menus.cpp"
WEAPON = "Components/Modules/Weapon.cpp"
ZONES = "Components/Modules/FastFiles.cpp"
KEYS = "Components/Modules/Console.cpp"
SOURCES = (MENUS, WEAPON, ZONES, KEYS)


def insert_before(source, anchor, file, *, prefix="    "):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected IW4x class menu integration point in {file}")
    extra = Path(__file__).with_name(file).read_text(encoding="ascii")
    return source.replace(anchor, indent(extra.rstrip(), prefix) + "\n\n" + anchor)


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


def class_preview(text):
    """Keep the mixed weapon preview in sync without replacing native controls."""
    text = insert_before(text, "// Read the actual server roster", "classic_class_preview.inc", prefix="")
    # The roster is polled less often outside the ballot. The front end
    # needs to notice even a very short visit to a perk or attachment list.
    frame = "    void frame()\n    {\n      static bool wasOpen = false;"
    sound = "      roomSound(live);"
    if text.count(frame) != 1 or text.count(sound) != 1:
        raise ValueError("Unexpected IW4x lobby update")
    text = text.replace(frame, frame + "\n      MatchClasses::refreshPreview();")
    return text.replace(sound, sound + "\n      MatchClasses::resumeBallot(live ? ui : nullptr);")


def match_lobby(text):
    """Keep the original IW4x input, map art, channel mixing and ballot retry loop."""
    frame = "    void frame()\n    {\n      static bool wasOpen = false;"
    sound = "      roomSound(live);"
    text = insert_before(text, frame, "classic_room.inc", prefix="    ")
    start = text.index("      // A port releases its bot transports before the loading screen")
    stop = text.index('\n    }\n  }\n\n  void init()', start)
    if text.count(sound) != 1 or text[start:stop].count('publish("bwl_count",') != 1:
        raise ValueError("Check match room lifetime before adding player cards")
    text = text[:start] + "      PartyList::update(live, admitted, ui, board);" + text[stop:]
    return text.replace(sound, sound + "\n      PartyList::input(live, wasOpen, ui, board);")


def render(name, data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    if name == MENUS:
        text = match_lobby(class_preview(challenge_input(text)))
        text = insert_before(text, "    ReloadedWithModZone = FastFiles::ModZoneIndex() >= 0 && FastFiles::Ready();",
                             "classic_class_pages.inc")
        old = iw4x_frontend.preview_schema()
        new = challenge_cache(iw4x_frontend.preview_schema(classic=True))
    elif name == ZONES:
        text = insert_before(text, "  std::vector<std::string> FastFiles::ZonePaths;",
                             "classic_map_effects.inc", prefix="  ")
        lookup = "    const std::string fsGame = (*Game::fs_gameDirVar)->current.string;"
        if text.count(lookup) != 1:
            raise ValueError("Unexpected IW4x zone path lookup")
        text = text.replace(lookup, lookup + "\n    if (const auto fx = "
                            "ClassicMapEffects::Location(file, fsGame.c_str())) return fx;")
        anchor = '    Game::DB_LoadXAssets(data.data(), static_cast<unsigned int>(data.size()), sync);\n\n    Scheduler::OnGameInitialized'
        return insert_before(text, anchor, "classic_class_zones.inc").encode("utf-8")
    elif name == KEYS:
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
